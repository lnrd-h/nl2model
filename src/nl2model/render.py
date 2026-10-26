"""Neutral text form of a model for the judge: numbered statements, no ids, no file syntax."""

from __future__ import annotations

from collections import Counter

from .metamodel import Metamodel


def _quote(value) -> str:
    return "'" + str(value).replace("\n", " ").strip() + "'"


def render(ir: dict, mm: Metamodel) -> tuple[list[str], str]:
    """Statements (number = index + 1) and the full text with one heading per model.

    Order is sorted, not taken from the IR, so it says nothing about how the IR came about.
    """
    models = sorted(ir.get("models") or [], key=lambda m: (str(m.get("type")), str(m.get("name") or "")))
    model_label = {}
    for m in models:
        name = m.get("name")
        model_label[m.get("id")] = f"{m.get('type')} {_quote(name)}" if name else f"{m.get('type')} (no name)"

    owner, label = {}, {}
    for m in models:
        unnamed = Counter()
        for o in m.get("objects", []):
            owner[o.get("id")] = m.get("id")
            name = (o.get("attributes") or {}).get("name")
            if name:
                label[o.get("id")] = f"{o.get('class')} {_quote(name)}"
            else:
                unnamed[o.get("class")] += 1
                label[o.get("id")] = f"{o.get('class')} #{unnamed[o.get('class')]}"

    def attributes(owner_class: str | None, values: dict | None, relation: str | None = None) -> str:
        if relation:
            defs = {a.name: a for a in mm.relations[relation].attributes} if relation in mm.relations else {}
        else:
            defs = mm.attributes_of(owner_class) if owner_class in mm.classes else {}
        parts = []
        for key in sorted(values or {}):
            value = values[key]
            if key == "name" or value in (None, ""):
                continue
            if key in defs and defs[key].type == "model_ref":
                value = model_label.get(value, value)
            parts.append(f"{key}: {value}")
        return f" ({'; '.join(parts)})" if parts else ""

    def end(oid, home) -> str:
        text = label.get(oid, "unknown element")
        if oid in owner and owner[oid] != home:
            text += f" [in {model_label[owner[oid]]}]"
        return text

    statements, lines = [], []
    for m in models:
        lines += ["", f"## {model_label[m.get('id')]}"]
        items = []
        for o in m.get("objects", []):
            text = label[o.get("id")] + attributes(o.get("class"), o.get("attributes"))
            if o.get("in"):
                text += f", inside {end(o['in'], m.get('id'))}"
            items.append(text)
        rels = []
        for r in m.get("relations", []):
            rels.append(f"{r.get('type')}: {end(r.get('from'), m.get('id'))} -> {end(r.get('to'), m.get('id'))}"
                        + attributes(None, r.get("attributes"), r.get("type")))
        for text in sorted(items) + sorted(rels):
            statements.append(text)
            lines.append(f"{len(statements)}. {text}")
    return statements, "\n".join(lines).strip() + "\n"
