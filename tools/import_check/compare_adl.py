"""Compares an ADL export of the 4EM toolkit with the file that was imported.

    python tools/import_check/compare_adl.py <imported.adl> <exported.adl>

Counts objects per class and relations per model. ADOxx drops what it does not know without a message,
so the counts are what shows whether everything arrived.
"""

from __future__ import annotations

import argparse
import re
from collections import Counter
from pathlib import Path

MODEL = re.compile(r"^BUSINESS PROCESS MODEL <(?P<name>[^>]*)>", re.M)
TYPE = re.compile(r"^TYPE <([^>]+)>", re.M)
INSTANCE = re.compile(r"^\s*INSTANCE <[^>]*>\s*:\s*<([^>]+)>", re.M)
RELATION = re.compile(r"^\s*RELATION <", re.M)


def models(path: Path) -> dict[str, dict]:
    text = path.read_bytes().decode("cp1252", "replace")
    heads = list(MODEL.finditer(text))
    out = {}
    for i, head in enumerate(heads):
        body = text[head.end(): heads[i + 1].start() if i + 1 < len(heads) else len(text)]
        kind = TYPE.search(body)
        out[head["name"]] = {"type": kind[1] if kind else None, "objects": Counter(INSTANCE.findall(body)),
                             "relations": len(RELATION.findall(body))}
    return out


def compare(imported: dict, exported: dict) -> tuple[list[str], list[str]]:
    """(complete models, problem lines)"""
    complete, problems = [], []
    for name, a in imported.items():
        b = exported.get(name)
        if b is None:
            problems.append(f"{name}: model missing")
            continue
        diff = [f"type {a['type']} -> {b['type']}"] if a["type"] != b["type"] else []
        lost = a["objects"] - b["objects"]
        gained = b["objects"] - a["objects"]
        diff += [f"{n} {c} missing" for c, n in lost.items()] + [f"{n} {c} extra" for c, n in gained.items()]
        if a["relations"] != b["relations"]:
            diff.append(f"relations {a['relations']} -> {b['relations']}")
        if diff:
            problems.append(f"{name}: " + "; ".join(diff))
        else:
            complete.append(name)
    return complete, problems


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("imported", type=Path)
    ap.add_argument("exported", type=Path)
    args = ap.parse_args()
    complete, problems = compare(models(args.imported), models(args.exported))
    print(f"{len(complete)} of {len(complete) + len(problems)} models complete")
    for p in problems:
        print("-", p)


if __name__ == "__main__":
    main()
