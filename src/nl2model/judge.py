"""LLM-as-judge: compares a run's model with the fact list of its scenario."""

from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path

import jsonschema
import yaml

from .checks import read_back
from .llm import complete
from .package import LanguagePackage, load_package
from .prompt import _env
from .render import render
from .schema import strip_nulls

PRESENT = {"yes": 1.0, "partial": 0.5, "no": 0.0}
LANGUAGES = Path(__file__).resolve().parents[2] / "languages"


def load_facts(path: Path) -> tuple[list[dict], list[dict], list[str]]:
    """Facts, weaknesses and plausible additions the text does not support (eval/scenarios/*/README.md)."""
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    facts = [{"id": str(f["id"]), "text": str(f["text"]).strip()} for f in raw.get("facts") or []]
    weaknesses = [{"id": str(w["id"]), "text": str(w["text"]).strip(), "facts": [str(x) for x in w.get("facts") or []]}
                  for w in raw.get("weaknesses") or []]
    ids = [x["id"] for x in facts + weaknesses]
    if not facts or len(ids) != len(set(ids)):
        raise ValueError(f"{path}: needs facts, and ids unique across facts and weaknesses")
    return facts, weaknesses, [str(x).strip() for x in raw.get("not_in_text") or []]


def run_package(protocol: dict) -> LanguagePackage:
    info = protocol["package"]
    path = Path(info.get("path") or "")
    return load_package(path if info.get("path") and path.is_dir() else LANGUAGES / info["name"])


def model_ir(run_dir: Path, protocol: dict, pkg: LanguagePackage) -> dict | None:
    """The IR the judge sees: the target file read back, for both routes alike."""
    if protocol.get("status") != "ok":
        return None
    target = Path(run_dir) / f"model{pkg.file_extension}"
    if pkg.tool.get("reader") and target.exists():
        ir, problems = read_back(pkg, target.read_text(encoding=pkg.encoding))
        if problems:
            raise RuntimeError(f"{target}: reader failed: {'; '.join(problems[:3])}")
        return ir
    if protocol.get("route") == "B":
        return strip_nulls(json.loads(protocol["rounds"][-1]["reply"]))
    raise RuntimeError(f"{run_dir}: package has no reader, route A cannot be rendered")


def verdict_schema(fact_ids: list[str], weakness_ids: list[str], n: int) -> dict:
    def ids(values):
        return {"type": "string", "enum": values} if values else {"type": "string"}

    covering = fact_ids + weakness_ids
    return {
        "type": "object",
        "required": ["facts", "statements", "weaknesses"],
        "additionalProperties": False,
        "properties": {
            "facts": {"type": "array", "items": {
                "type": "object", "required": ["id", "present", "statements"], "additionalProperties": False,
                "properties": {
                    "id": ids(fact_ids),
                    "present": {"type": "string", "enum": list(PRESENT)},
                    "statements": {"type": "array", "items": {"type": "integer", "minimum": 1, "maximum": max(n, 1)}},
                }}},
            "statements": {"type": "array", "items": {
                "type": "object", "required": ["n", "covered_by", "invented"], "additionalProperties": False,
                "properties": {
                    "n": {"type": "integer", "minimum": 1, "maximum": max(n, 1)},
                    "covered_by": {"type": "array", "items": ids(covering)},
                    "invented": {"type": "boolean"},
                }}},
            "weaknesses": {"type": "array", "maxItems": len(weakness_ids), "items": {
                "type": "object", "required": ["id", "kept"], "additionalProperties": False,
                "properties": {"id": ids(weakness_ids), "kept": {"type": "boolean"}},
            }},
        },
    }


def verdict_problems(verdict, fact_ids: list[str], weakness_ids: list[str], n: int) -> list[str]:
    schema = verdict_schema(fact_ids, weakness_ids, n)
    problems = [f"{'/'.join(map(str, e.path)) or '/'}: {e.message}"
                for e in jsonschema.Draft202012Validator(schema).iter_errors(verdict)]
    if problems:
        return problems
    for key, field, expected in (("facts", "id", fact_ids), ("statements", "n", list(range(1, n + 1))),
                                 ("weaknesses", "id", weakness_ids)):
        got = [item[field] for item in verdict[key]]
        missing = [x for x in expected if x not in got]
        twice = sorted({x for x in got if got.count(x) > 1}, key=str)
        if missing:
            problems.append(f"{key}: missing {', '.join(map(str, missing))}")
        if twice:
            problems.append(f"{key}: more than once {', '.join(map(str, twice))}")
    return problems


def scores(facts: list[dict], weaknesses: list[dict], n: int, verdict: dict) -> dict:
    """Recall over facts (yes 1, partial 0.5), precision over statements, share of kept weaknesses."""
    present = {f["id"]: f["present"] for f in verdict.get("facts", [])}
    recall = sum(PRESENT.get(present.get(f["id"], "no"), 0.0) for f in facts) / len(facts) if facts else None
    known = {f["id"] for f in facts} | {w["id"] for w in weaknesses}
    by_n = {s["n"]: s for s in verdict.get("statements", [])}
    is_covered = {i: bool(set(by_n.get(i, {}).get("covered_by", [])) & known) for i in range(1, n + 1)}
    covered = sum(is_covered.values())
    invented = sum(1 for i in range(1, n + 1) if by_n.get(i, {}).get("invented") and not is_covered[i])
    kept = {w["id"]: w["kept"] for w in verdict.get("weaknesses", [])}
    return {
        "recall": round(recall, 4) if recall is not None else None,
        "precision": round(covered / n, 4) if n else None,
        # implicit statements (neither covered nor invented) left out
        "precision_judged": round(covered / (covered + invented), 4) if covered + invented else None,
        "facts": len(facts),
        "facts_yes": sum(1 for f in facts if present.get(f["id"]) == "yes"),
        "facts_partial": sum(1 for f in facts if present.get(f["id"]) == "partial"),
        "statements": n,
        "statements_covered": covered,
        "statements_invented": invented,
        "statements_neutral": n - covered - invented,
        "weaknesses_kept": round(sum(1 for w in weaknesses if kept.get(w["id"])) / len(weaknesses), 4) if weaknesses else None,
    }


def judge_prompt(facts: list[dict], weaknesses: list[dict], not_in_text: list[str], model_text: str, n: int) -> str:
    return _env.get_template("judge.j2").render(facts=facts, weaknesses=weaknesses, not_in_text=not_in_text,
                                                model=model_text.strip(), n=n)


def judge_run(run_dir: Path, facts_path: Path, judge_name: str, cfg: dict, retries: int = 1, out: str = "judge.json") -> dict:
    run_dir = Path(run_dir)
    protocol = json.loads((run_dir / "run.json").read_text(encoding="utf-8"))
    facts, weaknesses, not_in_text = load_facts(facts_path)
    fact_ids, weakness_ids = [f["id"] for f in facts], [w["id"] for w in weaknesses]
    pkg = run_package(protocol)
    ir = model_ir(run_dir, protocol, pkg)
    if ir is None:
        raise ValueError(f"{run_dir}: run status {protocol.get('status')!r}, no model to judge")
    statements, text = render(ir, pkg.metamodel)
    n = len(statements)

    result = {
        "judge": {"name": judge_name, **cfg},
        "facts_file": str(facts_path),
        "facts_sha256": hashlib.sha256(Path(facts_path).read_bytes()).hexdigest(),
        "statements": statements,
        "rendering": text,
        "status": "invalid",
        "problems": [],
        "calls": [],
    }
    start = time.monotonic()
    if n == 0:
        verdict = {"facts": [{"id": i, "present": "no", "statements": []} for i in fact_ids],
                   "statements": [], "weaknesses": [{"id": i, "kept": False} for i in weakness_ids]}
        result.update(status="ok", verdict=verdict, scores=scores(facts, weaknesses, 0, verdict))
    else:
        schema = verdict_schema(fact_ids, weakness_ids, n)
        messages = [{"role": "user", "content": judge_prompt(facts, weaknesses, not_in_text, text, n)}]
        for attempt in range(retries + 1):
            reply = complete(cfg, "", messages, schema)
            message = (reply.raw.get("choices") or [{}])[0].get("message", {})
            result["calls"].append({"usage": reply.usage, "seconds": reply.seconds, "stop_reason": reply.stop_reason,
                                    "reply": reply.text, "reasoning": message.get("reasoning_content")})
            if reply.stop_reason == "length":
                result["problems"] = [f"answer cut off at max_tokens ({cfg.get('max_tokens')})"]
                break
            try:
                verdict = reply.json()
                problems = verdict_problems(verdict, fact_ids, weakness_ids, n)
            except ValueError as exc:
                verdict, problems = None, [f"not valid JSON: {exc}"]
            result["problems"] = problems
            if not problems:
                result.update(status="ok", verdict=verdict, scores=scores(facts, weaknesses, n, verdict))
                break
            messages += [{"role": "assistant", "content": reply.text},
                         {"role": "user", "content": "The JSON has these problems:\n" + "\n".join(f"- {p}" for p in problems[:30])
                          + "\n\nReturn the complete corrected JSON."}]
    result["seconds"] = round(time.monotonic() - start, 2)
    totals = {}
    for call in result["calls"]:
        for k, v in call["usage"].items():
            if isinstance(v, (int, float)):
                totals[k] = totals.get(k, 0) + v
    result["usage_total"] = totals
    (run_dir / out).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
    return result
