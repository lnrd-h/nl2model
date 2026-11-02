"""Optional clarification step before generation: questions to the user or stated assumptions."""

from __future__ import annotations

from dataclasses import dataclass, field

import jsonschema

from .llm import complete
from .package import LanguagePackage
from .prompt import _env, describe_constructs

MODES = ("ask", "assume")
MAX_QUESTIONS = 5


def _items(key: str) -> dict:
    return {
        "type": "array",
        "items": {
            "type": "object",
            "properties": {"gap": {"type": "string"}, key: {"type": "string"}},
            "required": ["gap", key],
            "additionalProperties": False,
        },
    }


def clarification_schema(mode: str) -> dict:
    props = {"assumptions": _items("assumption")}
    if mode == "ask":
        props = {"questions": _items("question"), **props}
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


@dataclass
class Clarification:
    mode: str
    questions: list[dict] = field(default_factory=list)
    assumptions: list[dict] = field(default_factory=list)
    answers: dict[int, str] = field(default_factory=dict)  # question index -> answer; unanswered = skipped
    usage: dict = field(default_factory=dict)
    seconds: float = 0.0
    system: str = ""

    def protocol(self) -> dict:
        return {
            "mode": self.mode,
            "questions": [q | {"answer": self.answers.get(i)} for i, q in enumerate(self.questions)],
            "assumptions": self.assumptions,
            "usage": self.usage,
            "seconds": self.seconds,
            "system_prompt": self.system,
        }


def clarification_prompt(pkg: LanguagePackage, mode: str) -> str:
    if mode not in MODES:
        raise ValueError(f"mode must be one of {MODES}")
    return _env.get_template("clarify.j2").render(
        pkg=pkg, mode=mode, max_questions=MAX_QUESTIONS, constructs=describe_constructs(pkg.metamodel)
    ).strip() + "\n"


def clarify(pkg: LanguagePackage, model: dict, scenario: str, mode: str = "assume") -> Clarification:
    system = clarification_prompt(pkg, mode)
    schema = clarification_schema(mode)
    reply = complete(model, system, [{"role": "user", "content": scenario}], schema)
    data = reply.json()
    jsonschema.validate(data, schema)
    return Clarification(mode, data.get("questions", [])[:MAX_QUESTIONS], data["assumptions"],
                         usage=reply.usage, seconds=reply.seconds, system=system)


def with_clarification(scenario: str, c: Clarification) -> str:
    """The user message for generation: the scenario plus answers and assumptions."""
    answered = [(q["question"], c.answers[i]) for i, q in enumerate(c.questions) if c.answers.get(i)]
    if not answered and not c.assumptions:
        return scenario
    out = [scenario, "", "# Clarifications"]
    if answered:
        out += ["", "Answers of the user to questions about the description:"]
        out += [f"- {q} {a}" for q, a in answered]
    if c.assumptions:
        out += ["", "Assumptions for gaps in the description. Follow them, and model nothing beyond them:"]
        out += [f"- {a['assumption']}" for a in c.assumptions]
    return "\n".join(out)
