"""ADL for the 4EM toolkit: check, read back into the IR, lay out.

    adl.py check  <file>
    adl.py read   <file>          prints the IR as JSON
    adl.py layout <in> <out>
"""

import json
import re
import sys
from collections import defaultdict
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
TOOL = yaml.safe_load((ROOT / "tool.yaml").read_text(encoding="utf-8"))
META = yaml.safe_load((ROOT / "metamodel.yaml").read_text(encoding="utf-8"))
SPELL = TOOL["spellings"]
LABELS = TOOL["relation_labels"]

MODEL = re.compile(r"^BUSINESS PROCESS MODEL <(?P<name>[^>]*)> : <[^>]*>\s*\nVERSION <[^>]*>\s*\nTYPE <(?P<type>[^>]*)>", re.M)
INSTANCE = re.compile(r"^INSTANCE <(?P<name>[^>]*)> : <(?P<cls>[^>]*)>", re.M)
RELATION = re.compile(r"^RELATION <(?P<rc>[^>]*)>\s*\n\s*FROM <(?P<f>[^>]*)> : <(?P<fc>[^>]*)>\s*\n\s*TO <(?P<t>[^>]*)> : <(?P<tc>[^>]*)>", re.M)
ATTR = re.compile(r"^\s*ATTRIBUTE <(?P<name>[^>]*)>\s*\n\s*VALUE (?P<value>\"(?:[^\"\\]|\\.)*\"|[^\n]*)", re.M)
UNIT = re.compile(r"^(?:INSTANCE|RELATION) ", re.M)

# ADL attribute name -> IR attribute name
ATTR_NAMES = {"Description": "description", "Priority": "priority", "Criticality": "criticality",
              "type": "kind", "Data Type": "data_type"}


def unquote(v):
    v = v.strip()
    if v.startswith('"') and v.endswith('"'):
        return v[1:-1].replace('\\"', '"').replace("\\\\", "\\")
    return v


def split_models(text):
    heads = list(MODEL.finditer(text))
    if not heads:
        raise ValueError("no model found: expected 'BUSINESS PROCESS MODEL <name> : <...>', 'VERSION <>', 'TYPE <...>'")
    for i, m in enumerate(heads):
        end = heads[i + 1].start() if i + 1 < len(heads) else len(text)
        yield m, text[m.end():end]


def units(body):
    starts = [m.start() for m in UNIT.finditer(body)] + [len(body)]
    return [body[a:b] for a, b in zip(starts, starts[1:])]


def check(text):
    problems = []
    if not re.search(r"^VERSION <[^>]+>", text, re.M):
        problems.append("missing 'VERSION <4.0>' line before the first model")
    model_types = {SPELL[m["name"]]: m for m in META["model_types"]}
    try:
        models = list(split_models(text))
    except ValueError as exc:
        return [str(exc)]
    for head, body in models:
        mtype = head["type"]
        if mtype not in model_types:
            problems.append(f"model '{head['name']}': TYPE <{mtype}> is not a model type of the library; use one of {', '.join(model_types)}")
            continue
        allowed = {SPELL[c] for c in model_types[mtype]["classes"]}
        names = {}
        for u in units(body):
            if u.startswith("INSTANCE"):
                m = INSTANCE.match(u)
                if not m:
                    problems.append(f"model '{head['name']}': malformed INSTANCE line: {u.splitlines()[0][:80]}")
                    continue
                if m["cls"] not in allowed:
                    problems.append(f"model '{head['name']}': class <{m['cls']}> is not allowed in {mtype}; use one of {', '.join(sorted(allowed))}")
                if m["name"] in names:
                    problems.append(f"model '{head['name']}': instance name <{m['name']}> is used twice")
                names[m["name"]] = m["cls"]
            else:
                m = RELATION.match(u)
                if not m:
                    problems.append(f"model '{head['name']}': malformed RELATION block: {u.splitlines()[0][:80]}")
                    continue
                if m["rc"] != "4EM_Relation":
                    problems.append(f"relation class <{m['rc']}> unknown; the library has only <4EM_Relation>")
                for end, cls in (("f", "fc"), ("t", "tc")):
                    if m[end] not in names:
                        problems.append(f"model '{head['name']}': relation refers to unknown instance <{m[end]}>")
                    elif names[m[end]] != m[cls]:
                        problems.append(f"model '{head['name']}': <{m[end]}> is a {names[m[end]]}, not a {m[cls]}")
        for line in body.splitlines():
            if line.strip().startswith("VALUE \"") and not re.fullmatch(r'\s*VALUE "(?:[^"\\]|\\.)*"\s*', line):
                problems.append(f"model '{head['name']}': unbalanced quotes in: {line.strip()[:80]}")
    return problems


def read(text):
    by_spelling = defaultdict(list)
    for name, spelling in SPELL.items():
        by_spelling[spelling].append(name)
    def labels_of(model_type):
        own = TOOL.get("relation_labels_by_model", {}).get(model_type, {})
        result = defaultdict(list)
        for rel, label in LABELS.items():
            result[own.get(rel, label)].append(rel)
        return result

    rel_ends = {r["name"]: (r["from"], r["to"]) for r in META["relations"]}
    mt_by_spelling = {SPELL[m["name"]]: m for m in META["model_types"]}
    parents = {c["name"]: c.get("extends") for c in META["classes"]}

    def is_a(cls, allowed):
        while cls:
            if cls in allowed:
                return True
            cls = parents.get(cls)
        return False

    models = []
    for i, (head, body) in enumerate(split_models(text)):
        mt = mt_by_spelling[head["type"]]
        labels = labels_of(mt["name"])
        mid = f"m{i + 1}"
        objects, relations, ids = [], [], {}
        for u in units(body):
            attrs = {a["name"]: unquote(a["value"]) for a in ATTR.finditer(u)}
            if u.startswith("INSTANCE"):
                m = INSTANCE.match(u)
                # several library classes share a spelling (AND); take the one this model type has
                cls = next(c for c in by_spelling[m["cls"]] if c in mt["classes"])
                oid = f"{mid}_o{len(objects) + 1}"
                ids[m["name"]] = (oid, cls)
                values = {"name": m["name"]} if is_a(cls, ["Element"]) else {}
                values.update({ATTR_NAMES[k]: v for k, v in attrs.items() if k in ATTR_NAMES and v})
                if cls == "Requirement" and attrs.get("Type"):
                    values["kind"] = attrs["Type"]
                objects.append({"id": oid, "class": cls, "attributes": values})
            else:
                m = RELATION.match(u)
                (fid, fcls), (tid, tcls) = ids[m["f"]], ids[m["t"]]
                label = attrs.get("Type", "")
                if label in ("1:1", "1:n", "n:m"):
                    rtype, extra = "Association", {"cardinality": label}
                else:
                    candidates = [r for r in labels.get(label, []) if r in mt["relations"]
                                  and is_a(fcls, rel_ends[r][0]) and is_a(tcls, rel_ends[r][1])]
                    rtype, extra = (candidates[0] if candidates else f"<{label or 'unlabelled'}>"), {}
                relations.append({"id": f"{mid}_r{len(relations) + 1}", "type": rtype, "from": fid, "to": tid, "attributes": extra})
        models.append({"id": mid, "type": mt["name"], "name": head["name"], "objects": objects, "relations": relations})
    return {"models": models}


def _set_position(unit, attr, value):
    # route A may leave positions out; the layout owns them either way
    pattern = rf'(ATTRIBUTE <{attr}>\s*\n\s*VALUE )"[^"]*"'
    if re.search(pattern, unit):
        return re.sub(pattern, lambda m: m.group(1) + value, unit, count=1)
    # a relation keeps FROM and TO directly under its RELATION line, as the export does
    m = RELATION.match(unit)
    cut = m.end() if m else len(unit.partition("\n")[0])
    return f"{unit[:cut]}\n\n\tATTRIBUTE <{attr}>\n\tVALUE {value}\n{unit[cut:].lstrip(chr(10))}"


def layout(text):
    # layered left-to-right layout per model: longest path from the sources, 4 x 2 cm boxes
    out, pos = [], 0
    for head, body in split_models(text):
        out.append(text[pos:head.end()])
        pos = head.end() + len(body)
        nodes = [INSTANCE.match(u)["name"] for u in units(body) if u.startswith("INSTANCE")]
        edges = [(m["f"], m["t"]) for u in units(body) if u.startswith("RELATION") and (m := RELATION.match(u))]
        layer = {n: 0 for n in nodes}
        for _ in range(len(nodes)):
            changed = False
            for f, t in edges:
                if f in layer and t in layer and layer[t] < layer[f] + 1 and layer[f] + 1 < len(nodes):
                    layer[t] = layer[f] + 1
                    changed = True
            if not changed:
                break
        row = defaultdict(int)
        coords = {}
        for n in nodes:
            coords[n] = (2 + layer[n] * 6, 2 + row[layer[n]] * 3.5)
            row[layer[n]] += 1
        counter = 0
        new_units = []
        for u in units(body):
            counter += 1
            if u.startswith("INSTANCE"):
                x, y = coords[INSTANCE.match(u)["name"]]
                u = _set_position(u, "Position", f'"NODE x:{x:g}cm y:{y:g}cm w:4cm h:2cm index:{counter}"')
            else:
                u = _set_position(u, "Positions", f'"EDGE 0 index:{counter}"')
            new_units.append(u)
        prefix = body[:len(body) - sum(map(len, units(body)))] if units(body) else body
        out.append(prefix + "".join(new_units))
    out.append(text[pos:])
    return "".join(out)


if __name__ == "__main__":
    cmd, src = sys.argv[1], Path(sys.argv[2]).read_text(encoding="utf-8")
    if cmd == "check":
        problems = check(src)
        print("\n".join(problems))
        sys.exit(1 if problems else 0)
    problems = check(src)
    if problems:
        print("\n".join(problems))
        sys.exit(1)
    if cmd == "read":
        print(json.dumps(read(src), ensure_ascii=False))
    elif cmd == "layout":
        Path(sys.argv[3]).write_text(layout(src), encoding="utf-8")
