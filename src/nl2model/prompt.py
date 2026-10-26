"""System prompts for both routes, filled from the package."""

from __future__ import annotations

from jinja2 import Environment, PackageLoader, StrictUndefined

from .metamodel import Attribute, Metamodel
from .package import LanguagePackage

_env = Environment(
    loader=PackageLoader("nl2model", "prompts"),
    undefined=StrictUndefined,
    trim_blocks=True,
    lstrip_blocks=True,
    keep_trailing_newline=True,
)


def _attribute(a: Attribute, with_description: bool = True) -> str:
    if a.type == "enum":
        kind = "one of: " + ", ".join(a.values)
    elif a.type == "model_ref":
        kind = f"id of a {a.target} model"
    else:
        kind = a.type
    line = f"{a.name} ({kind}{', required' if a.required else ''})"
    return line + (f": {a.description}" if a.description and with_description else "")


def describe_constructs(mm: Metamodel, with_descriptions: bool = True) -> str:
    def desc(text: str, sep: str = ": ") -> str:
        return f"{sep}{text}" if text and with_descriptions else ""

    out = ["# Model types", ""]
    for m in mm.model_types.values():
        out.append(f"- {m.name}" + desc(m.description))
        out.append(f"  Elements: {', '.join(m.classes)}. Relations: {', '.join(m.relations) or 'none'}.")

    out += ["", "# Element classes", ""]
    for c in mm.classes.values():
        head = f"- {c.name}"
        if c.abstract:
            head += " (abstract, use a subclass)"
        if c.extends:
            head += f", subclass of {c.extends}"
        out.append(head + desc(c.description))
        if c.containers:
            out.append(f"  Placed inside: {', '.join(c.containers)}.")
        for a in c.attributes:
            out.append(f"  - {_attribute(a, with_descriptions)}")

    out += ["", "# Relations", ""]
    for r in mm.relations.values():
        line = f"- {r.name}: from {' or '.join(r.sources)} to {' or '.join(r.targets)}"
        if r.scope == "any_model":
            line += ", may connect elements of different models"
        out.append(line + desc(r.description, ". "))
        for a in r.attributes:
            out.append(f"  - {_attribute(a, with_descriptions)}")

    if mm.rules:
        out += ["", "# Rules", ""]
        out += [f"- {rule.text}" for rule in mm.rules]
    return "\n".join(out)


# parts of the prompt that an ablation run can leave out
PROMPT_PARTS = ("examples", "descriptions", "fidelity")


def system_prompt(pkg: LanguagePackage, route: str, with_examples: bool = True,
                  with_descriptions: bool = True, with_fidelity: bool = True) -> str:
    if route not in pkg.routes:
        raise ValueError(f"{pkg.name} does not support route {route}")
    if route == "A":
        examples = [e for e in pkg.examples if e.target] if with_examples else []
    else:
        examples = [e for e in pkg.examples if e.ir] if with_examples else []
    template = _env.get_template(f"route_{route.lower()}.j2")
    text = template.render(pkg=pkg, constructs=describe_constructs(pkg.metamodel, with_descriptions),
                           examples=examples, fidelity=with_fidelity)
    while "\n\n\n" in text:
        text = text.replace("\n\n\n", "\n\n")
    return text.strip() + "\n"
