"""One generation run: prompt, LLM, checks, repair loop, layout, protocol."""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

import jsonschema

from .checks import apply_layout, check_wellformed, read_back
from .generate import generate
from .ir import validate_ir
from .llm import Reply, complete
from .package import FORMAT_VERSION, LanguagePackage
from .prompt import PROMPT_PARTS, system_prompt
from .schema import ir_schema, strip_nulls

MAX_REPAIRS = 5

REPAIR = (
    "The output has the following problems:\n{problems}\n\n"
    "Return the complete corrected output. Keep everything else unchanged."
)

REPAIR_GENERATED = (
    "The file generated from your JSON has the following problems:\n{problems}\n\n"
    "Generated file:\n{text}\n\n"
    "Return the complete corrected JSON. Keep everything else unchanged."
)


@dataclass
class Round:
    number: int
    reply: str
    usage: dict
    seconds: float
    stop_reason: str | None
    problems: list[str] = field(default_factory=list)
    stage: str = "output"  # output, or generated: route B, file built from the JSON


@dataclass
class RunResult:
    status: str  # ok, failed, aborted
    reason: str = ""
    rounds: list[Round] = field(default_factory=list)
    output: str | None = None
    seconds: float = 0.0
    max_repairs: int = MAX_REPAIRS


def _strip_fences(text: str) -> str:
    m = re.match(r"^\s*```[a-zA-Z]*\n(.*)\n```\s*$", text, re.S)
    return m.group(1) if m else text.strip() + "\n"


def _problems_b(pkg: LanguagePackage, schema: dict, reply: Reply) -> tuple[list[str], dict | None]:
    try:
        ir = reply.json()
    except ValueError as exc:
        return [f"not valid JSON: {exc}"], None
    errors = [f"{'/'.join(map(str, e.path)) or '/'}: {e.message}" for e in jsonschema.Draft202012Validator(schema).iter_errors(ir)]
    if errors:
        return errors, ir
    ir = strip_nulls(ir)
    return [str(i) for i in validate_ir(ir, pkg.metamodel)], ir


def prompt_parts(**leave_out: bool) -> dict[str, bool]:
    """Which prompt parts a run uses; all by default."""
    return {part: not leave_out.get(part, False) for part in PROMPT_PARTS}


def run(pkg: LanguagePackage, model_name: str, model: dict, scenario: str, route: str,
        max_repairs: int = MAX_REPAIRS, parts: dict[str, bool] | None = None) -> tuple[RunResult, str]:
    parts = parts or prompt_parts()
    system = system_prompt(pkg, route, **{f"with_{k}": v for k, v in parts.items()})
    schema = ir_schema(pkg.metamodel) if route == "B" else None
    messages = [{"role": "user", "content": scenario}]
    result = RunResult(status="failed", max_repairs=max_repairs)
    start = time.monotonic()

    for number in range(max_repairs + 1):
        reply = complete(model, system, messages, schema)
        rnd = Round(number, reply.text, reply.usage, reply.seconds, reply.stop_reason)
        result.rounds.append(rnd)

        if route == "B":
            rnd.problems, ir = _problems_b(pkg, schema, reply)
            if not rnd.problems:
                text = generate(pkg, ir)
                # the checker sees what the schema cannot (e.g. calendar dates), so the JSON gets a repair round as in route A
                rnd.problems = check_wellformed(pkg, text)
                if rnd.problems:
                    rnd.stage = "generated"
        else:
            text = _strip_fences(reply.text)
            rnd.problems = check_wellformed(pkg, text)
            if not rnd.problems:
                # same metamodel check as route B, on the file read back
                ir, rnd.problems = read_back(pkg, text)
                if ir is not None:
                    rnd.problems = [str(i) for i in validate_ir(ir, pkg.metamodel)]

        if not rnd.problems:
            try:
                text = apply_layout(pkg, text)
            except RuntimeError as exc:
                result.status, result.reason = "aborted", str(exc)
                break
            bad = check_wellformed(pkg, text)
            if bad:
                result.status, result.reason = "aborted", "laid-out file not well-formed: " + "; ".join(bad[:5])
                break
            result.status, result.output = "ok", text
            break

        problems = "\n".join(f"- {p}" for p in rnd.problems[:30])
        repair = REPAIR_GENERATED.format(problems=problems, text=text) if rnd.stage == "generated" else REPAIR.format(problems=problems)
        messages += [
            {"role": "assistant", "content": reply.text},
            {"role": "user", "content": repair},
        ]
    else:
        result.reason = f"still invalid after {max_repairs} repair rounds"

    result.seconds = round(time.monotonic() - start, 2)
    return result, system


def package_hash(pkg: LanguagePackage) -> str:
    h = hashlib.sha256()
    for f in sorted(p for p in pkg.root.rglob("*") if p.is_file() and "node_modules" not in p.parts and "__pycache__" not in p.parts):
        h.update(str(f.relative_to(pkg.root)).replace("\\", "/").encode())
        h.update(f.read_bytes())
    return h.hexdigest()


def _git_commit() -> str | None:
    try:
        out = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=Path(__file__).parent,
                             capture_output=True, text=True)
        return out.stdout.strip() or None
    except OSError:
        return None


def write_protocol(base: Path, pkg: LanguagePackage, model_name: str, model: dict, route: str,
                   scenario: str, system: str, result: RunResult, parts: dict[str, bool] | None = None,
                   folder: Path | None = None, extra: dict | None = None) -> Path:
    if folder is None:
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        folder = base / f"{stamp}_{pkg.name}_{route}_{model_name}"
    folder.mkdir(parents=True, exist_ok=True)
    totals = {}
    for r in result.rounds:
        for k, v in r.usage.items():
            if isinstance(v, (int, float)):
                totals[k] = round(totals.get(k, 0) + v, 6)
    # providers count cached prompt tokens differently; this sum is comparable
    totals["input_all"] = sum(totals.get(k, 0) for k in ("input", "cache_write")) + (
        totals.get("cache_read", 0) if model.get("provider") == "anthropic" else 0
    )
    protocol = {
        "package": {"name": pkg.name, "version": pkg.version, "format": FORMAT_VERSION, "sha256": package_hash(pkg), "path": pkg.root.as_posix()},
        "core_commit": _git_commit(),
        "route": route,
        "prompt_parts": parts or prompt_parts(),
        "model": {"name": model_name, **model},
        "max_repairs": result.max_repairs,
        "scenario": scenario,
        "status": result.status,
        "reason": result.reason,
        "llm_calls": len(result.rounds),
        "repair_rounds": max(len(result.rounds) - 1, 0),
        "seconds": result.seconds,
        "usage_total": totals,
        "rounds": [asdict(r) for r in result.rounds],
        **(extra or {}),
    }
    (folder / "system_prompt.txt").write_text(system, encoding="utf-8")
    if result.output:
        pkg.write_target(folder / f"model{pkg.file_extension}", result.output)
    # written last: its presence marks a finished run
    (folder / "run.json").write_text(json.dumps(protocol, indent=2, ensure_ascii=False), encoding="utf-8")
    return folder
