"""JSON schema for route B's structured output, derived from the metamodel.

Kept flat (no recursion, no per-class conditionals) because providers only
accept a subset of JSON Schema.
"""

from __future__ import annotations

from .metamodel import Attribute, Metamodel


def _attribute_property(attrs: list[Attribute]) -> dict:
    # attributes of the same name across classes share one property
    if all(a.type == "enum" for a in attrs):
        values = sorted({v for a in attrs for v in a.values})
        return {"type": "string", "enum": values}
    if all(a.type == "number" for a in attrs):
        return {"type": "number"}
    return {"type": "string"}


def _attributes_schema(groups: dict[str, list[Attribute]]) -> dict:
    return {
        "type": "object",
        "properties": {name: _attribute_property(attrs) for name, attrs in sorted(groups.items())},
        "additionalProperties": False,
    }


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
            "in": {"type": "string", "description": "id of the containing object, if any"},
            "attributes": _attributes_schema(object_attrs),
        },
        "required": ["id", "class", "attributes"],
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
