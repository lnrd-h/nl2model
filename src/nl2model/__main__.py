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
from .prompt import system_prompt
from .schema import ir_schema


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="nl2model")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("check", help="run the package checker")
    p.add_argument("package", type=Path)

    p = sub.add_parser("prompt", help="print the system prompt of a route")
    p.add_argument("package", type=Path)
    p.add_argument("--route", choices=["A", "B"], default="B")
    p.add_argument("--no-examples", action="store_true")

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

    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")

    if args.cmd == "run":
        from .llm import load_env, load_models
        from .run import run, write_protocol

        load_env(args.env_file)
        model = load_models(args.models)[args.model]
        pkg = load_package(args.package)
        scenario = args.scenario.read_text(encoding="utf-8").strip()
        result, system = run(pkg, args.model, model, scenario, args.route)
        folder = write_protocol(args.runs, pkg, args.model, model, args.route, scenario, system, result)
        print(f"{result.status} after {len(result.rounds)} call(s), {result.seconds} s: {folder}")
        if result.reason:
            print(result.reason)
        return 0 if result.status == "ok" else 1

    if args.cmd == "check":
        report = check_package(args.package)
        print(report)
        return 0 if report.passed else 1

    pkg = load_package(args.package)
    if args.cmd == "prompt":
        print(system_prompt(pkg, args.route, with_examples=not args.no_examples), end="")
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
            args.output.write_text(text, encoding="utf-8")
        else:
            print(text, end="")
        return 1 if problems else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
