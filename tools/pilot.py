"""Pilot: hand sample of (run, fact) pairs, judge variants on the same runs, agreement as Cohen's kappa."""

from __future__ import annotations

import argparse
import json
import random
from collections import Counter
from pathlib import Path

import yaml

from nl2model.judge import judge_run, load_facts, model_ir, run_package
from nl2model.llm import load_env, load_models
from nl2model.render import render

LEVELS = ("yes", "partial", "no")


def ok_runs(runs: Path) -> list[Path]:
    out = []
    for p in sorted(runs.rglob("run.json")):
        protocol = json.loads(p.read_text(encoding="utf-8"))
        facts = Path(protocol.get("eval", {}).get("scenario_file", "")).parent / "facts.yaml"
        if protocol.get("status") == "ok" and facts.exists():
            out.append(p.parent)
    return out


def facts_of(run: Path) -> Path:
    protocol = json.loads((run / "run.json").read_text(encoding="utf-8"))
    return Path(protocol["eval"]["scenario_file"]).parent / "facts.yaml"


def sample(runs: Path, n_runs: int, per_run: int, seed: int, out: Path) -> None:
    """Draws runs spread over cells, then facts per run; writes the sheet to rate and the answer file."""
    rng = random.Random(seed)
    by_cell: dict[str, list[Path]] = {}
    for run in ok_runs(runs):
        by_cell.setdefault(run.parent.parent.name, []).append(run)
    # round robin over languages, so every language is in the sample
    by_lang: dict[str, list[str]] = {}
    for c in sorted(by_cell):
        by_lang.setdefault(c.split("_")[0], []).append(c)
    for cells in by_lang.values():
        rng.shuffle(cells)
    order = [c for group in zip(*[cs + [None] * (max(map(len, by_lang.values())) - len(cs)) for cs in by_lang.values()])
             for c in group if c]
    chosen = [rng.choice(by_cell[c]) for c in order[:n_runs]]
    sheet, answers = ["# Hand sample", "",
                      "For each fact: is it in the model? yes, partial or no. Rate in `answers.yaml`.", ""], []
    for i, run in enumerate(chosen, 1):
        protocol = json.loads((run / "run.json").read_text(encoding="utf-8"))
        pkg = run_package(protocol)
        _, text = render(model_ir(run, protocol, pkg), pkg.metamodel)
        facts, _, _ = load_facts(facts_of(run))
        picked = rng.sample(facts, min(per_run, len(facts)))
        sheet += [f"## Model {i}", "", "```", text.strip(), "```", "", "Facts:", ""]
        for f in picked:
            sheet.append(f"- {f['id']}: {f['text']}")
            answers.append({"model": i, "run": run.as_posix(), "fact": f["id"], "text": f["text"], "present": ""})
        sheet.append("")
    out.mkdir(parents=True, exist_ok=True)
    (out / "sheet.md").write_text("\n".join(sheet), encoding="utf-8")
    (out / "answers.yaml").write_text(yaml.safe_dump(answers, allow_unicode=True, sort_keys=False, width=120), encoding="utf-8")
    print(f"{len(answers)} pairs from {len(chosen)} runs: {out / 'sheet.md'}")


def judges(out: Path, variants: list[str], models_file: Path, env_file: Path) -> None:
    load_env(env_file)
    models = load_models(models_file)
    runs = sorted({a["run"] for a in yaml.safe_load((out / "answers.yaml").read_text(encoding="utf-8"))})
    for run in runs:
        for v in variants:
            target = Path(run) / f"judge_{v}.json"
            if target.exists():
                continue
            result = judge_run(Path(run), facts_of(Path(run)), v, models[v], out=target.name)
            print(f"{run} {v}: {result['status']} {result.get('seconds')} s {result.get('scores', {}).get('recall')}")


def kappa(a: list[str], b: list[str]) -> float | None:
    n = len(a)
    if not n:
        return None
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    pe = sum(ca[k] * cb[k] for k in LEVELS) / n ** 2
    return round((po - pe) / (1 - pe), 4) if pe < 1 else None


def agreement(out: Path, variants: list[str]) -> None:
    answers = [a for a in yaml.safe_load((out / "answers.yaml").read_text(encoding="utf-8")) if a["present"] in LEVELS]
    print(f"{len(answers)} rated pairs")
    print("| judge | n | invalid runs | raw agreement | kappa (3 levels) | kappa (yes vs not yes) | seconds | output tokens |")
    print("|---|---|---|---|---|---|---|---|")
    for v in variants:
        hand, auto, secs, toks, invalid = [], [], 0.0, 0, 0
        for run in sorted({a["run"] for a in answers}):
            path = Path(run) / f"judge_{v}.json"
            if not path.exists():
                continue
            j = json.loads(path.read_text(encoding="utf-8"))
            secs += j.get("seconds", 0)
            toks += j.get("usage_total", {}).get("output", 0)
            if j.get("status") != "ok":
                invalid += 1
                continue
            present = {f["id"]: f["present"] for f in (j.get("verdict") or {}).get("facts", [])}
            for a in answers:
                if a["run"] == run:
                    hand.append(a["present"])
                    auto.append(present.get(a["fact"], "no"))
        raw = round(sum(x == y for x, y in zip(hand, auto)) / len(hand), 4) if hand else None
        binary = kappa(["yes" if x == "yes" else "no" for x in hand], ["yes" if x == "yes" else "no" for x in auto])
        print(f"| {v} | {len(hand)} | {invalid} | {raw} | {kappa(hand, auto)} | {binary} | {round(secs)} | {toks} |")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("runs", type=Path)
    s.add_argument("--runs-per-sample", type=int, default=8)
    s.add_argument("--facts-per-run", type=int, default=5)
    s.add_argument("--seed", type=int, default=20261102)
    s.add_argument("-o", "--out", type=Path, default=Path("eval/pilot"))
    for name in ("judges", "kappa"):
        s = sub.add_parser(name)
        s.add_argument("--variants", nargs="+", default=["judge", "judge_nothink", "judge_flash", "judge_flash_nothink"])
        s.add_argument("-o", "--out", type=Path, default=Path("eval/pilot"))
        s.add_argument("--models", type=Path, default=Path("models.yaml"))
        s.add_argument("--env-file", type=Path, default=Path(".env"))
    args = p.parse_args()
    if args.cmd == "sample":
        sample(args.runs, args.runs_per_sample, args.facts_per_run, args.seed, args.out)
    elif args.cmd == "judges":
        judges(args.out, args.variants, args.models, args.env_file)
    else:
        agreement(args.out, args.variants)


if __name__ == "__main__":
    main()
