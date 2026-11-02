"""JSON schema for route B's structured output, derived from the metamodel.

Kept flat (no recursion, no per-class conditionals) because providers only
accept a subset of JSON Schema. Optional keys are required but nullable:
providers emit keys in schema order, so an optional key the model wants to
write after a later one would otherwise be lost (found binding rota).
"""

from __future__ import annotations

from .metamodel import Attribute, Metamodel


def _attribute_property(attrs: list[Attribute]) -> dict:
    # attributes of the same name across classes share one property
    if all(a.type == "enum" for a in attrs):
        values = sorted({v for a in attrs for v in a.values})
        return {"anyOf": [{"type": "string", "enum": values}, {"type": "null"}]}
    if all(a.type == "number" for a in attrs):
        return {"type": ["number", "null"]}
    return {"type": ["string", "null"]}


def _attributes_schema(groups: dict[str, list[Attribute]]) -> dict:
    return {
        "type": "object",
        "properties": {name: _attribute_property(attrs) for name, attrs in sorted(groups.items())},
        "required": sorted(groups),
        "additionalProperties": False,
    }


def with_nulls(ir: dict, schema: dict) -> dict:
    """An IR as the schema asks for it: every absent key present as null (package examples)."""
    model = schema["properties"]["models"]["items"]["properties"]
    obj_keys = model["objects"]["items"]["properties"]["attributes"]["properties"]
    rel_keys = model["relations"]["items"]["properties"]["attributes"]["properties"]
    out = {"models": []}
    for m in ir.get("models") or []:
        objects = [{**o, "in": o.get("in"), "attributes": {k: (o.get("attributes") or {}).get(k) for k in obj_keys}}
                   for o in m.get("objects") or []]
        relations = [{**r, "attributes": {k: (r.get("attributes") or {}).get(k) for k in rel_keys}}
                     for r in m.get("relations") or []]
        out["models"].append({**m, "objects": objects, "relations": relations})
    return out


def strip_nulls(ir: dict) -> dict:
    """Drops the null placeholders the schema asks for, before checks and generator see the IR."""
    for m in ir.get("models") or []:
        for item in (m.get("objects") or []) + (m.get("relations") or []):
            if item.get("in") is None:
                item.pop("in", None)
            if isinstance(item.get("attributes"), dict):
                item["attributes"] = {k: v for k, v in item["attributes"].items() if v is not None}
    return ir


def ir_schema(mm: Metamodel) -> dict:
    object_attrs: dict[str, list[Attribute]] = {}
    for name in mm.concrete_classes():
        for attr in mm.attributes_of(name).values():
            object_attrs.setdefault(attr.name, []).append(attr)
    relation_attrs: dict[str, list[Attribute]] = {}
    for rel in mm.relations.values():
        for attr in rel.attributes:
            relation_attrs.setdefault(attr.name, []).append(attr)

    obj = {
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            "class": {"type": "string", "enum": mm.concrete_classes()},
            "in": {"type": ["string", "null"], "description": "id of the containing object, if any"},
            "attributes": _attributes_schema(object_attrs),
        },
        "required": ["id", "class", "in", "attributes"],
        "additionalProperties": False,
    }
    rel = {
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            "type": {"type": "string", "enum": list(mm.relations)},
            "from": {"type": "string"},
            "to": {"type": "string"},
            "attributes": _attributes_schema(relation_attrs),
        },
        "required": ["id", "type", "from", "to", "attributes"],
        "additionalProperties": False,
    }
    model = {
        "type": "object",
        "properties": {
            "id": {"type": "string"},
            "type": {"type": "string", "enum": list(mm.model_types)},
            "name": {"type": "string"},
            "objects": {"type": "array", "items": obj},
            "relations": {"type": "array", "items": rel},
        },
        "required": ["id", "type", "name", "objects", "relations"],
        "additionalProperties": False,
    }
    return {
        "$schema": "https://json-schema.org/draft/2020-12/schema",
        "title": f"Intermediate representation for {mm.language}",
        "type": "object",
        "properties": {"models": {"type": "array", "items": model}},
        "required": ["models"],
        "additionalProperties": False,
    }
