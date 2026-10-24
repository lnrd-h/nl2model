"""Checks an intermediate representation against a metamodel.

Covers what the JSON schema cannot: references, inherited attributes, rules.
Messages are fed back to the LLM, so they say what would be allowed.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from .metamodel import Attribute, Metamodel


@dataclass(frozen=True)
class Issue:
    code: str
    where: str
    message: str

    def __str__(self) -> str:
        return f"[{self.code}] {self.where}: {self.message}"


def _check_attributes(
    where: str, values: dict, allowed: dict[str, Attribute], model_ids: dict[str, str]
) -> list[Issue]:
    issues = []
    for name, value in (values or {}).items():
        attr = allowed.get(name)
        if attr is None:
            issues.append(Issue("attr-unknown", where, f"attribute {name!r} is not defined; allowed: {', '.join(sorted(allowed)) or 'none'}"))
            continue
        if value is None or value == "":
            continue
        if attr.type == "enum" and str(value) not in attr.values:
            issues.append(Issue("attr-value", where, f"{name}={value!r} is not allowed; use one of {', '.join(attr.values)}"))
        elif attr.type == "number" and not isinstance(value, (int, float)):
            issues.append(Issue("attr-value", where, f"{name} must be a number, got {value!r}"))
        elif attr.type == "model_ref":
            if value not in model_ids:
                issues.append(Issue("ref-missing", where, f"{name} refers to unknown model {value!r}"))
            elif model_ids[value] != attr.target:
                issues.append(Issue("ref-type", where, f"{name} must refer to a {attr.target} model, {value!r} is a {model_ids[value]}"))
    for name, attr in allowed.items():
        if attr.required and (values or {}).get(name) in (None, ""):
            issues.append(Issue("attr-missing", where, f"required attribute {name!r} is missing"))
    return issues


def validate_ir(ir: dict, mm: Metamodel) -> list[Issue]:
    issues: list[Issue] = []
    models = ir.get("models") or []
    if not models:
        return [Issue("empty", "models", "the representation contains no model")]

    ids = [m.get("id") for m in models]
    for m in models:
        ids += [o.get("id") for o in m.get("objects", [])]
        ids += [r.get("id") for r in m.get("relations", [])]
    for dup, n in Counter(ids).items():
        if n > 1:
            issues.append(Issue("id-duplicate", str(dup), f"identifier used {n} times; identifiers must be unique across all models"))

    model_ids = {m["id"]: m.get("type") for m in models if "id" in m}
    objects = {}  # id -> (object, model)
    for m in models:
        for o in m.get("objects", []):
            objects.setdefault(o.get("id"), (o, m))

    for m in models:
        mt = m.get("type")
        mwhere = f"model {m.get('id')}"
        if mt not in mm.model_types:
            issues.append(Issue("model-type", mwhere, f"unknown model type {mt!r}; use one of {', '.join(mm.model_types)}"))
            continue

        for o in m.get("objects", []):
            where = f"object {o.get('id')}"
            cls = o.get("class")
            if cls not in mm.classes:
                issues.append(Issue("class-unknown", where, f"unknown class {cls!r}; use one of {', '.join(mm.concrete_classes())}"))
                continue
            if mm.classes[cls].abstract:
                issues.append(Issue("class-abstract", where, f"{cls} is abstract; use a subclass"))
            if not mm.allowed_in(mt, cls):
                issues.append(Issue("class-placement", where, f"{cls} is not allowed in a {mt} model"))
            parent = o.get("in")
            if parent:
                if parent not in objects:
                    issues.append(Issue("in-missing", where, f"container {parent!r} does not exist"))
                else:
                    pobj, pmodel = objects[parent]
                    allowed = mm.containers_of(cls)
                    if pmodel is not m:
                        issues.append(Issue("in-model", where, f"container {parent!r} is in another model"))
                    elif pobj.get("class") in mm.classes and not mm.matches(pobj["class"], allowed):
                        issues.append(Issue("in-class", where, f"{cls} cannot be inside {pobj['class']}; allowed containers: {', '.join(allowed) or 'none'}"))
            issues += _check_attributes(where, o.get("attributes"), mm.attributes_of(cls), model_ids)

        for r in m.get("relations", []):
            where = f"relation {r.get('id')}"
            rt = r.get("type")
            rel = mm.relations.get(rt)
            if rel is None:
                issues.append(Issue("relation-unknown", where, f"unknown relation type {rt!r}; use one of {', '.join(mm.relations)}"))
                continue
            if rt not in mm.model_types[mt].relations:
                issues.append(Issue("relation-placement", where, f"{rt} is not allowed in a {mt} model"))
            for end, allowed in (("from", rel.sources), ("to", rel.targets)):
                ref = r.get(end)
                if ref not in objects:
                    issues.append(Issue("ref-missing", where, f"{end} refers to unknown object {ref!r}"))
                    continue
                eobj, emodel = objects[ref]
                if eobj.get("class") in mm.classes and not mm.matches(eobj["class"], allowed):
                    issues.append(Issue("end-class", where, f"{end} is a {eobj['class']}; {rt} {end} must be one of {', '.join(allowed)}"))
                if rel.scope == "same_model" and emodel is not m:
                    issues.append(Issue("end-model", where, f"{end} {ref!r} is in another model; {rt} must stay inside one model"))
            issues += _check_attributes(where, r.get("attributes"), {a.name: a for a in rel.attributes}, model_ids)

    issues += _check_rules(models, mm)
    return issues


def _check_rules(models: list[dict], mm: Metamodel) -> list[Issue]:
    issues = []
    for rule in mm.rules:
        p = rule.params
        if rule.kind in ("min_count", "max_count"):
            for m in models:
                if m.get("type") != p["per"]:
                    continue
                n = sum(1 for o in m.get("objects", []) if o.get("class") in mm.classes and mm.is_a(o["class"], p["class"]))
                if rule.kind == "min_count" and n < p["min"]:
                    issues.append(Issue("rule", f"model {m.get('id')}", f"{rule.text} (found {n})"))
                if rule.kind == "max_count" and n > p["max"]:
                    issues.append(Issue("rule", f"model {m.get('id')}", f"{rule.text} (found {n})"))
        elif rule.kind == "degree":
            key = "from" if p["direction"] == "out" else "to"
            counts = Counter(r.get(key) for m in models for r in m.get("relations", []) if r.get("type") == p["relation"])
            for m in models:
                for o in m.get("objects", []):
                    if o.get("class") not in mm.classes or not mm.is_a(o["class"], p["class"]):
                        continue
                    n = counts.get(o.get("id"), 0)
                    if n < p.get("min", 0) or ("max" in p and n > p["max"]):
                        issues.append(Issue("rule", f"object {o.get('id')}", f"{rule.text} (found {n})"))
    return issues
