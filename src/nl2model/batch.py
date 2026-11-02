"""Evaluation batch: cells of (language, route, model, prompt parts) over scenario folders, resumable."""

from __future__ import annotations

import csv
import itertools
import json
from dataclasses import dataclass
from pathlib import Path

import yaml

from .prompt import PROMPT_PARTS

SHORT = {"examples": "noex", "descriptions": "nodesc", "fidelity": "nofid"}
COLUMNS = ["cell", "language", "route", "model", "prompt", "scenario", "difficulty", "rep", "status", "llm_calls", "repair_rounds",
           "input_all", "output", "reasoning", "cost_usd", "seconds", "wellformed_round0", "wellformed_final",
           "recall", "precision", "precision_judged", "statements", "statements_invented", "weaknesses_kept", "run_dir"]


@dataclass(frozen=True)
class Planned:
    cell: str
    language: str
    package: Path
    route: str
    model: str
    parts: tuple[tuple[str, bool], ...]
    scenario: str
    scenario_file: Path
    rep: int
    folder: Path
    clarify: bool = False

    @property
    def done(self) -> bool:
        return (self.folder / "run.json").exists()


def _list(value) -> list:
    return value if isinstance(value, list) else [value]


def load_spec(path: Path) -> dict:
    spec = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    if not spec.get("cells"):
        raise ValueError(f"{path}: no cells")
    return spec


def plan(spec: dict) -> list[Planned]:
    """Every run of the spec in order; cells with lists for language, route or model expand to their product."""
    runs_base = Path(spec.get("runs", "runs/eval"))
    scenarios_base = Path(spec.get("scenarios", "eval/scenarios"))
    planned = []
    for cell in spec["cells"]:
        leave_out = [str(x).removeprefix("no-") for x in _list(cell.get("leave_out") or [])]
        unknown = set(leave_out) - set(PROMPT_PARTS)
        if unknown:
            raise ValueError(f"leave_out: unknown part(s) {', '.join(sorted(unknown))}; known: {', '.join(PROMPT_PARTS)}")
        parts = tuple((p, p not in leave_out) for p in PROMPT_PARTS)
        for language, route, model in itertools.product(_list(cell["language"]), _list(cell["route"]), _list(cell["model"])):
            suffix = [*(SHORT[p] for p, used in parts if not used), *(["clar"] if cell.get("clarify") else [])]
            name = cell.get("name") or "_".join([language, str(route), model, *suffix])
            package = Path(cell.get("package", Path(spec.get("languages", "languages")) / language))
            folder = scenarios_base / language
            ids = [str(s) for s in _list(cell["scenarios"])] if cell.get("scenarios") else \
                sorted(p.name for p in folder.iterdir() if (p / "scenario.md").exists()) if folder.is_dir() else []
            if not ids:
                raise ValueError(f"cell {name}: no scenarios in {folder}")
            for sid in ids:
                for rep in range(1, int(cell.get("repetitions", spec.get("repetitions", 3))) + 1):
                    planned.append(Planned(name, language, package, str(route), model, parts, sid,
                                           folder / sid / "scenario.md", rep, runs_base / name / sid / str(rep),
                                           bool(cell.get("clarify"))))
    names = [(p.cell, p.scenario, p.rep) for p in planned]
    if len(names) != len(set(names)):
        raise ValueError("two cells write to the same folder; give them distinct names")
    return planned


def execute(planned: list[Planned], models_file: Path, log=print) -> int:
    """Runs what is not done yet; returns the number of runs that raised."""
    from .clarify import clarify, with_clarification
    from .llm import load_models
    from .package import load_package
    from .run import run, write_protocol

    models = load_models(models_file)
    packages = {}
    errors = 0
    todo = [p for p in planned if not p.done]
    for i, p in enumerate(todo, 1):
        pkg = packages.get(p.package) or packages.setdefault(p.package, load_package(p.package))
        scenario = p.scenario_file.read_text(encoding="utf-8").strip()
        parts = dict(p.parts)
        extra = {"eval": {"cell": p.cell, "scenario": p.scenario, "scenario_file": p.scenario_file.as_posix(), "rep": p.rep}}
        try:
            message = scenario
            if p.clarify:
                c = clarify(pkg, models[p.model], scenario, "assume")
                message = with_clarification(scenario, c)
                extra |= {"clarification": c.protocol(), "user_message": message}
            result, system = run(pkg, p.model, models[p.model], message, p.route, parts=parts)
        except Exception as exc:  # network or provider error: leave the folder without run.json, retry on resume
            errors += 1
            log(f"[{i}/{len(todo)}] {p.folder}: error {exc}")
            continue
        write_protocol(p.folder.parent, pkg, p.model, models[p.model], p.route, scenario, system, result,
                       parts=parts, folder=p.folder, extra=extra)
        log(f"[{i}/{len(todo)}] {p.folder}: {result.status}, {len(result.rounds)} call(s), {result.seconds} s")
    return errors


def judge_all(planned: list[Planned], models_file: Path, judge_name: str = "judge", log=print) -> int:
    """Judges finished ok runs that have facts.yaml next to their scenario and no judge.json yet."""
    from .judge import judge_run
    from .llm import load_models

    cfg = load_models(models_file)[judge_name]
    errors = 0
    for p in planned:
        facts = p.scenario_file.parent / "facts.yaml"
        if not p.done or (p.folder / "judge.json").exists() or not facts.exists():
            continue
        if json.loads((p.folder / "run.json").read_text(encoding="utf-8")).get("status") != "ok":
            continue
        try:
            result = judge_run(p.folder, facts, judge_name, cfg)
        except Exception as exc:
            errors += 1
            log(f"{p.folder}: judge error {exc}")
            continue
        log(f"{p.folder}: judge {result['status']} {result.get('scores', {})}")
    return errors


def summary_row(p: Planned) -> dict:
    row = {"cell": p.cell, "language": p.language, "route": p.route, "model": p.model,
           "prompt": "+".join(k for k, v in p.parts if v), "scenario": p.scenario, "rep": p.rep,
           "run_dir": p.folder.as_posix()}
    meta = p.scenario_file.parent / "meta.yaml"
    if meta.exists():
        row["difficulty"] = (yaml.safe_load(meta.read_text(encoding="utf-8")) or {}).get("difficulty")
    if not p.done:
        return row | {"status": "missing"}
    protocol = json.loads((p.folder / "run.json").read_text(encoding="utf-8"))
    rounds = protocol.get("rounds") or []
    usage = protocol.get("usage_total") or {}
    row |= {
        "status": protocol["status"],
        "llm_calls": protocol["llm_calls"],
        "repair_rounds": protocol["repair_rounds"],
        "input_all": usage.get("input_all"),
        "output": usage.get("output"),
        "reasoning": usage.get("reasoning"),
        "cost_usd": usage.get("cost_usd"),
        "seconds": protocol["seconds"],
        # round 0 passed every check and the run ended ok (layout can still abort a clean round)
        "wellformed_round0": int(bool(rounds) and not rounds[0]["problems"] and protocol["status"] == "ok"),
        "wellformed_final": int(protocol["status"] == "ok"),
    }
    judged = p.folder / "judge.json"
    if judged.exists():
        s = json.loads(judged.read_text(encoding="utf-8")).get("scores") or {}
        row |= {k: s.get(k) for k in ("recall", "precision", "precision_judged", "statements", "statements_invented", "weaknesses_kept")}
    return row


def write_summary(planned: list[Planned], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for p in planned:
            w.writerow(summary_row(p))
    return path
