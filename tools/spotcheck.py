"""Spot check after the main judging: blind hand rating of facts the judge marked no or partial, mixed with some yes."""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path

import yaml

from nl2model.judge import load_facts, model_ir, run_package
from nl2model.render import render

from pilot import LEVELS, facts_of, kappa


def verdicts(run: Path) -> dict[str, str] | None:
    path = run / "judge.json"
    if not path.exists():
        return None
    j = json.loads(path.read_text(encoding="utf-8"))
    if j.get("status") != "ok":
        return None
    return {f["id"]: f["present"] for f in j["verdict"]["facts"]}


def sample(runs: Path, per_language: int, not_yes: int, yes: int, seed: int, out: Path) -> None:
    rng = random.Random(seed)
    by_lang: dict[str, list[tuple[Path, dict[str, str]]]] = {}
    for p in sorted(runs.rglob("judge.json")):
        v = verdicts(p.parent)
        if v and sum(x != "yes" for x in v.values()) >= not_yes:
            by_lang.setdefault(p.parent.parent.parent.name.split("_")[0], []).append((p.parent, v))
    chosen = []
    for lang in sorted(by_lang):
        # different cells first, so routes and models both show up
        pool = by_lang[lang][:]
        rng.shuffle(pool)
        seen: set[str] = set()
        for run, v in pool:
            cell = run.parent.parent.name
            if cell not in seen:
                seen.add(cell)
                chosen.append((run, v))
            if len(seen) == per_language:
                break
    sheet = ["# Spot check of the judge", "",
             "For each fact: is it in the model? yes, partial or no. Rate in `answers.yaml`.", ""]
    answers = []
    for i, (run, v) in enumerate(chosen, 1):
        protocol = json.loads((run / "run.json").read_text(encoding="utf-8"))
        pkg = run_package(protocol)
        _, text = render(model_ir(run, protocol, pkg), pkg.metamodel)
        facts = {f["id"]: f for f in load_facts(facts_of(run))[0]}
        ids = rng.sample(sorted(k for k, x in v.items() if x != "yes" and k in facts), not_yes)
        ids += rng.sample(sorted(k for k, x in v.items() if x == "yes" and k in facts), yes)
        rng.shuffle(ids)
        sheet += [f"## Model {i}", "", "```", text.strip(), "```", "", "Facts:", ""]
        for fid in ids:
            sheet.append(f"- {fid}: {facts[fid]['text']}")
            answers.append({"model": i, "run": run.as_posix(), "fact": fid, "text": facts[fid]["text"], "present": "", "note": ""})
        sheet.append("")
    out.mkdir(parents=True, exist_ok=True)
    (out / "sheet.md").write_text("\n".join(sheet), encoding="utf-8")
    (out / "answers.yaml").write_text(yaml.safe_dump(answers, allow_unicode=True, sort_keys=False, width=120), encoding="utf-8")
    print(f"{len(answers)} facts from {len(chosen)} runs: {out / 'sheet.md'}")


def compare(out: Path) -> None:
    answers = [a for a in yaml.safe_load((out / "answers.yaml").read_text(encoding="utf-8")) if a["present"] in LEVELS]
    hand, auto = [], []
    for a in answers:
        judge = verdicts(Path(a["run"]))[a["fact"]]
        hand.append(a["present"])
        auto.append(judge)
        if judge != a["present"]:
            print(f"model {a['model']} {a['fact']}: hand {a['present']}, judge {judge}  {a['text']}")
    if not hand:
        print("no rated facts")
        return
    raw = round(sum(x == y for x, y in zip(hand, auto)) / len(hand), 4)
    binary = kappa(["yes" if x == "yes" else "no" for x in hand], ["yes" if x == "yes" else "no" for x in auto])
    print(f"{len(hand)} rated, raw agreement {raw}, kappa (3 levels) {kappa(hand, auto)}, kappa (yes vs not yes) {binary}")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sample")
    s.add_argument("runs", type=Path)
    s.add_argument("--runs-per-language", type=int, default=2)
    s.add_argument("--not-yes", type=int, default=2, help="facts per run the judge marked no or partial")
    s.add_argument("--yes", type=int, default=1, help="facts per run the judge marked yes, so the rating stays blind")
    s.add_argument("--seed", type=int, default=20261121)
    s.add_argument("-o", "--out", type=Path, default=Path("eval/spotcheck"))
    s = sub.add_parser("compare")
    s.add_argument("-o", "--out", type=Path, default=Path("eval/spotcheck"))
    args = p.parse_args()
    if args.cmd == "sample":
        sample(args.runs, args.runs_per_language, args.not_yes, args.yes, args.seed, args.out)
    else:
        compare(args.out)


if __name__ == "__main__":
    main()
