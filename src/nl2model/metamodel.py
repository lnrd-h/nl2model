"""Abstract syntax of a language package (metamodel.yaml), modelled on FDMM."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

ATTRIBUTE_TYPES = {"text", "number", "enum", "model_ref"}
RELATION_SCOPES = {"same_model", "any_model"}
RULE_KINDS = {"min_count", "max_count", "degree", "text"}


class MetamodelError(ValueError):
    pass


@dataclass(frozen=True)
class Attribute:
    name: str
    type: str
    required: bool = False
    values: tuple[str, ...] = ()
    target: str | None = None  # model type for model_ref
    description: str = ""


@dataclass
class ObjectClass:
    name: str
    description: str = ""
    abstract: bool = False
    extends: str | None = None
    attributes: list[Attribute] = field(default_factory=list)
    containers: list[str] = field(default_factory=list)


@dataclass
class RelationClass:
    name: str
    sources: list[str]
    targets: list[str]
    description: str = ""
    scope: str = "same_model"
    attributes: list[Attribute] = field(default_factory=list)


@dataclass
class ModelType:
    name: str
    description: str = ""
    classes: list[str] = field(default_factory=list)
    relations: list[str] = field(default_factory=list)


@dataclass
class Rule:
    kind: str
    text: str
    params: dict = field(default_factory=dict)


@dataclass
class Metamodel:
    language: str
    model_types: dict[str, ModelType]
    classes: dict[str, ObjectClass]
    relations: dict[str, RelationClass]
    rules: list[Rule]

    def ancestors(self, name: str) -> list[str]:
        chain = []
        current = name
        while current is not None:
            chain.append(current)
            current = self.classes[current].extends
        return chain

    def is_a(self, name: str, other: str) -> bool:
        return other in self.ancestors(name)

    def concrete_classes(self) -> list[str]:
        return [c.name for c in self.classes.values() if not c.abstract]

    def matches(self, name: str, allowed: list[str]) -> bool:
        return any(self.is_a(name, a) for a in allowed)

    def attributes_of(self, name: str) -> dict[str, Attribute]:
        # inherited first, so a subclass can redefine an attribute by name
        result: dict[str, Attribute] = {}
        for cls in reversed(self.ancestors(name)):
            for attr in self.classes[cls].attributes:
                result[attr.name] = attr
        return result

    def containers_of(self, name: str) -> list[str]:
        for cls in self.ancestors(name):
            if self.classes[cls].containers:
                return self.classes[cls].containers
        return []

    def allowed_in(self, model_type: str, class_name: str) -> bool:
        return self.matches(class_name, self.model_types[model_type].classes)


def _attributes(raw: list | None, owner: str) -> list[Attribute]:
    attrs = []
    for a in raw or []:
        typ = a.get("type", "text")
        if typ not in ATTRIBUTE_TYPES:
            raise MetamodelError(f"{owner}.{a.get('name')}: unknown attribute type {typ!r}")
        attrs.append(
            Attribute(
                name=a["name"],
                type=typ,
                required=bool(a.get("required", False)),
                values=tuple(str(v) for v in a.get("values", [])),
                target=a.get("target"),
                description=a.get("description", ""),
            )
        )
    return attrs


def load_metamodel(path: Path) -> Metamodel:
    raw = yaml.safe_load(path.read_text(encoding="utf-8"))
    classes = {
        c["name"]: ObjectClass(
            name=c["name"],
            description=c.get("description", ""),
            abstract=bool(c.get("abstract", False)),
            extends=c.get("extends"),
            attributes=_attributes(c.get("attributes"), c["name"]),
            containers=list(c.get("containers", [])),
        )
        for c in raw.get("classes", [])
    }
    relations = {
        r["name"]: RelationClass(
            name=r["name"],
            sources=list(r["from"]),
            targets=list(r["to"]),
            description=r.get("description", ""),
            scope=r.get("scope", "same_model"),
            attributes=_attributes(r.get("attributes"), r["name"]),
        )
        for r in raw.get("relations", [])
    }
    model_types = {
        m["name"]: ModelType(
            name=m["name"],
            description=m.get("description", ""),
            classes=list(m.get("classes", [])),
            relations=list(m.get("relations", [])),
        )
        for m in raw.get("model_types", [])
    }
    rules = []
    for r in raw.get("rules", []):
        params = {k: v for k, v in r.items() if k not in ("kind", "text")}
        rules.append(Rule(kind=r.get("kind", "text"), text=r["text"], params=params))
    mm = Metamodel(raw.get("language", path.parent.name), model_types, classes, relations, rules)
    check_metamodel(mm)
    return mm


def check_metamodel(mm: Metamodel) -> None:
    problems = []
    for c in mm.classes.values():
        if c.extends and c.extends not in mm.classes:
            problems.append(f"class {c.name}: extends unknown class {c.extends}")
        for k in c.containers:
            if k not in mm.classes:
                problems.append(f"class {c.name}: unknown container class {k}")
        for a in c.attributes:
            if a.type == "enum" and not a.values:
                problems.append(f"class {c.name}: enum attribute {a.name} without values")
            if a.type == "model_ref" and a.target not in mm.model_types:
                problems.append(f"class {c.name}: attribute {a.name} targets unknown model type {a.target}")
    for c in mm.classes:
        seen = set()
        current = c
        while current is not None and current in mm.classes:
            if current in seen:
                problems.append(f"class {c}: cycle in extends")
                break
            seen.add(current)
            current = mm.classes[current].extends
    for r in mm.relations.values():
        for k in r.sources + r.targets:
            if k not in mm.classes:
                problems.append(f"relation {r.name}: unknown end class {k}")
        if r.scope not in RELATION_SCOPES:
            problems.append(f"relation {r.name}: unknown scope {r.scope}")
    for m in mm.model_types.values():
        for k in m.classes:
            if k not in mm.classes:
                problems.append(f"model type {m.name}: unknown class {k}")
        for k in m.relations:
            if k not in mm.relations:
                problems.append(f"model type {m.name}: unknown relation {k}")
    for r in mm.rules:
        if r.kind not in RULE_KINDS:
            problems.append(f"rule {r.text!r}: unknown kind {r.kind}")
        for key in ("class", "per"):
            name = r.params.get(key)
            if name and name not in mm.classes and name not in mm.model_types:
                problems.append(f"rule {r.text!r}: unknown {key} {name}")
        if r.kind == "degree" and r.params.get("relation") not in mm.relations:
            problems.append(f"rule {r.text!r}: unknown relation {r.params.get('relation')}")
    if problems:
        raise MetamodelError("; ".join(problems))
