"""Package checker: a package counts as connected once this passes."""

from __future__ import annotations

from dataclasses import dataclass, field

import jsonschema

from .checks import apply_layout, check_wellformed, read_back
from .generate import generate
from .ir import validate_ir
from .package import LanguagePackage, load_package
from .prompt import system_prompt
from .schema import ir_schema, with_nulls


@dataclass
class Report:
    package: str
    version: str
    steps: list[tuple[str, bool, str]] = field(default_factory=list)

    def add(self, step: str, ok: bool, detail: str = "") -> bool:
        self.steps.append((step, ok, detail))
        return ok

    @property
    def passed(self) -> bool:
        return all(ok for _, ok, _ in self.steps)

    def __str__(self) -> str:
        lines = [f"{self.package} {self.version}: {'PASSED' if self.passed else 'FAILED'}"]
        for step, ok, detail in self.steps:
            lines.append(f"  {'ok  ' if ok else 'FAIL'} {step}" + (f": {detail}" if detail else ""))
        return "\n".join(lines)


def check_package(root) -> Report:
    try:
        pkg = load_package(root)
    except Exception as exc:
        report = Report(str(root), "?")
        report.add("load package", False, str(exc))
        return report
    report = Report(pkg.name, pkg.version)
    report.add("load package", True, f"{len(pkg.metamodel.classes)} classes, {len(pkg.metamodel.relations)} relations, {len(pkg.examples)} examples")

    for route in pkg.routes:
        text = system_prompt(pkg, route)
        report.add(f"system prompt route {route}", bool(text.strip()), f"{len(text)} characters")

    schema = ir_schema(pkg.metamodel)
    try:
        jsonschema.Draft202012Validator.check_schema(schema)
        report.add("IR schema", True)
    except jsonschema.SchemaError as exc:
        report.add("IR schema", False, exc.message)

    if "A" in pkg.routes:
        # without a reader, route A would be checked less strictly than route B
        report.add("reader for route A", bool(pkg.tool.get("reader")), "" if pkg.tool.get("reader") else "tool.yaml has no reader")
    if not pkg.examples:
        report.add("examples", False, "no examples")
    for ex in pkg.examples:
        _check_example(pkg, ex, schema, report)
    return report


def _check_example(pkg: LanguagePackage, ex, schema: dict, report: Report) -> None:
    name = f"example {ex.name}"
    if ex.target is not None:
        problems = check_wellformed(pkg, ex.target)
        report.add(f"{name}: target file well-formed", not problems, "; ".join(problems[:3]))
        if not problems and pkg.tool.get("reader"):
            ir, problems = read_back(pkg, ex.target)
            if ir is not None:
                problems = [str(i) for i in validate_ir(ir, pkg.metamodel)]
            report.add(f"{name}: target file read back, valid against metamodel", not problems, "; ".join(problems[:3]))
    if "B" not in pkg.routes:
        return
    if ex.ir is None:
        report.add(f"{name}: IR", False, "ir.json missing")
        return
    errors = sorted(jsonschema.Draft202012Validator(schema).iter_errors(with_nulls(ex.ir, schema)), key=str)
    if not report.add(f"{name}: IR matches schema", not errors, "; ".join(e.message for e in errors[:3])):
        return
    issues = validate_ir(ex.ir, pkg.metamodel)
    if not report.add(f"{name}: IR valid against metamodel", not issues, "; ".join(map(str, issues[:3]))):
        return
    text = generate(pkg, ex.ir)
    problems = check_wellformed(pkg, text)
    if not report.add(f"{name}: generated file well-formed", not problems, "; ".join(problems[:3])):
        return
    try:
        laid_out = apply_layout(pkg, text)
    except RuntimeError as exc:
        report.add(f"{name}: layout", False, str(exc))
        return
    problems = check_wellformed(pkg, laid_out)
    report.add(f"{name}: laid-out file well-formed", not problems, "; ".join(problems[:3]))
