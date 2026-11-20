from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .acceptance import check_package
from .checks import apply_layout, check_wellformed
from .generate import generate
from .ir import validate_ir
from .package import load_package
from .prompt import PROMPT_PARTS, system_prompt
from .schema import ir_schema


def _leave_out_flags(p: argparse.ArgumentParser) -> None:
    for part in PROMPT_PARTS:
        p.add_argument(f"--no-{part}", action="store_true", help=f"leave the {part} out of the prompt (ablation)")


def _parts(args) -> dict[str, bool]:
    return {part: not getattr(args, f"no_{part}") for part in PROMPT_PARTS}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="nl2model")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check", help="run the package checker")
    p.add_argument("package", type=Path)

    p = sub.add_parser("prompt", help="print the system prompt of a route")
    p.add_argument("package", type=Path)
    p.add_argument("--route", choices=["A", "B"], default="B")
    _leave_out_flags(p)

    p = sub.add_parser("schema", help="print the IR schema")
    p.add_argument("package", type=Path)

    p = sub.add_parser("generate", help="IR file to target file (route B without LLM)")
    p.add_argument("package", type=Path)
    p.add_argument("ir", type=Path)
    p.add_argument("-o", "--output", type=Path)
    p.add_argument("--no-layout", action="store_true")

    p = sub.add_parser("run", help="generate a model from a scenario with an LLM")
    p.add_argument("package", type=Path)
    p.add_argument("scenario", type=Path, help="text file with the scenario description")
    p.add_argument("--route", choices=["A", "B"], default="B")
    p.add_argument("--model", default="glm", help="entry in models.yaml")
    p.add_argument("--models", type=Path, default=Path("models.yaml"))
    p.add_argument("--env-file", type=Path, default=Path(".env"))
    p.add_argument("--runs", type=Path, default=Path("runs"))
    p.add_argument("--clarify", action="store_true", help="clarification step first, with stated assumptions")
    _leave_out_flags(p)

    p = sub.add_parser("clarify", help="print the questions and assumptions of the clarification step")
    p.add_argument("package", type=Path)
    p.add_argument("scenario", type=Path)
    p.add_argument("--mode", choices=["ask", "assume"], default="ask")
    p.add_argument("--model", default="glm")
    p.add_argument("--models", type=Path, default=Path("models.yaml"))
    p.add_argument("--env-file", type=Path, default=Path(".env"))

    p = sub.add_parser("ui", help="start the web interface")
    p.add_argument("--port", type=int, default=8766)
    p.add_argument("--languages", type=Path, default=Path("languages"))
    p.add_argument("--models", type=Path, default=Path("models.yaml"))
    p.add_argument("--env-file", type=Path, default=Path(".env"))
    p.add_argument("--runs", type=Path, default=Path("runs/ui"))

    p = sub.add_parser("batch", help="run the cells of an evaluation spec, skipping finished runs")
    p.add_argument("spec", type=Path)
    p.add_argument("--models", type=Path, default=Path("models.yaml"))
    p.add_argument("--env-file", type=Path, default=Path(".env"))
    p.add_argument("--dry-run", action="store_true", help="only list the planned runs")
    p.add_argument("--judge", action="store_true", help="also judge finished runs that have a facts.yaml")
    p.add_argument("--judge-model", default="judge", help="entry in models.yaml used with --judge")
    p.add_argument("--summary-only", action="store_true", help="only rewrite the CSV summary")

    p = sub.add_parser("judge", help="judge one run against a fact list")
    p.add_argument("run_dir", type=Path)
    p.add_argument("facts", type=Path)
    p.add_argument("--judge-model", default="judge", help="entry in models.yaml")
    p.add_argument("--retries", type=int, default=1, help="new attempts after an invalid answer")
    p.add_argument("--out", default="judge.json", help="file name in the run folder")
    p.add_argument("--models", type=Path, default=Path("models.yaml"))
    p.add_argument("--env-file", type=Path, default=Path(".env"))

    p = sub.add_parser("render", help="print the neutral statement list the judge sees")
    p.add_argument("run_dir", type=Path)

    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    if args.cmd == "run":
        from .llm import load_env, load_models
        from .run import run, write_protocol

        load_env(args.env_file)
        model = load_models(args.models)[args.model]
        pkg = load_package(args.package)
        scenario = args.scenario.read_text(encoding="utf-8").strip()
        parts = _parts(args)
        message, extra = scenario, None
        if args.clarify:
            from .clarify import clarify, with_clarification

            c = clarify(pkg, model, scenario, "assume")
            message = with_clarification(scenario, c)
            extra = {"clarification": c.protocol(), "user_message": message}
        result, system = run(pkg, args.model, model, message, args.route, parts=parts)
        folder = write_protocol(args.runs, pkg, args.model, model, args.route, scenario, system, result, parts=parts,
                                extra=extra)
        print(f"{result.status} after {len(result.rounds)} call(s), {result.seconds} s: {folder}")
        if result.reason:
            print(result.reason)
        return 0 if result.status == "ok" else 1

    if args.cmd == "clarify":
        from .clarify import clarify
        from .llm import load_env, load_models

        load_env(args.env_file)
        c = clarify(load_package(args.package), load_models(args.models)[args.model],
                    args.scenario.read_text(encoding="utf-8").strip(), args.mode)
        print(json.dumps(c.protocol() | {"system_prompt": None}, indent=2, ensure_ascii=False))
        return 0

    if args.cmd == "ui":
        from .ui import serve

        serve(args.port, args.languages, args.models, args.env_file, args.runs)
        return 0

    if args.cmd == "batch":
        from .batch import execute, judge_all, load_spec, plan, write_summary
        from .llm import load_env

        spec = load_spec(args.spec)
        planned = plan(spec)
        summary = Path(spec.get("summary") or Path(spec.get("runs", "runs/eval")) / "summary.csv")
        if args.dry_run:
            for p in planned:
                flags = " ".join(f"--no-{k}" for k, v in p.parts if not v)
                print(f"{'done' if p.done else 'todo'}  {p.folder.as_posix()}  {p.language} {p.route} {p.model} {flags}".rstrip())
            todo = sum(1 for p in planned if not p.done)
            print(f"{len(planned)} runs planned, {todo} to do; missing scenarios: "
                  f"{len({p.scenario_file for p in planned if not p.scenario_file.exists()})}")
            return 0
        errors = 0
        if not args.summary_only:
            missing = sorted({p.scenario_file.as_posix() for p in planned if not p.scenario_file.exists()})
            if missing:
                print("missing scenario files:\n" + "\n".join(missing), file=sys.stderr)
                return 1
            load_env(args.env_file)
            errors = execute(planned, args.models)
            if args.judge:
                errors += judge_all(planned, args.models, args.judge_model)
        print(f"summary: {write_summary(planned, summary)}")
        return 1 if errors else 0

    if args.cmd == "judge":
        from .judge import judge_run
        from .llm import load_env, load_models

        load_env(args.env_file)
        result = judge_run(args.run_dir, args.facts, args.judge_model, load_models(args.models)[args.judge_model],
                           retries=args.retries, out=args.out)
        print(json.dumps({k: result.get(k) for k in ("status", "scores", "usage_total", "seconds", "problems")}, indent=2))
        return 0 if result["status"] == "ok" else 1

    if args.cmd == "render":
        from .judge import model_ir, run_package

        protocol = json.loads((args.run_dir / "run.json").read_text(encoding="utf-8"))
        pkg = run_package(protocol)
        ir = model_ir(args.run_dir, protocol, pkg)
        if ir is None:
            print(f"run status {protocol.get('status')!r}, no model", file=sys.stderr)
            return 1
        from .render import render

        print(render(ir, pkg.metamodel)[1], end="")
        return 0

    if args.cmd == "check":
        report = check_package(args.package)
        print(report)
        return 0 if report.passed else 1

    pkg = load_package(args.package)
    if args.cmd == "prompt":
        print(system_prompt(pkg, args.route, **{f"with_{k}": v for k, v in _parts(args).items()}), end="")
    elif args.cmd == "schema":
        print(json.dumps(ir_schema(pkg.metamodel), indent=2))
    elif args.cmd == "generate":
        ir = json.loads(args.ir.read_text(encoding="utf-8"))
        issues = validate_ir(ir, pkg.metamodel)
        if issues:
            print("\n".join(map(str, issues)), file=sys.stderr)
            return 1
        text = generate(pkg, ir)
        if not args.no_layout:
            text = apply_layout(pkg, text)
        problems = check_wellformed(pkg, text)
        if problems:
            print("\n".join(problems), file=sys.stderr)
        if args.output:
            pkg.write_target(args.output, text)
        else:
            print(text, end="")
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
