"""Counts lines per package component, without blank and comment lines (for the connection logs)."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

COMMENT = {
    ".py": re.compile(r"^\s*#"),
    ".yaml": re.compile(r"^\s*#"),
    ".yml": re.compile(r"^\s*#"),
    ".mjs": re.compile(r"^\s*//"),
    ".js": re.compile(r"^\s*//"),
    ".j2": re.compile(r"^\s*\{#.*#\}\s*$"),
    ".md": re.compile(r"^\s*<!--.*-->\s*$"),
}
DECLARATIVE = ["manifest", "metamodel", "tool", "description", "template", "examples"]
CODE = ["template code", "check code", "layout code"]
SKIP_DIRS = {"node_modules", "__pycache__"}
SKIP_FILES = {"package-lock.json", "ANBINDUNG.md"}
FOREIGN = {".xsd"}  # schemas taken over unchanged, not written for the package


def component(rel: Path) -> str:
    parts = rel.parts
    if rel.name == "package.yaml" and len(parts) == 1:
        return "manifest"
    if rel.name == "metamodel.yaml" and len(parts) == 1:
        return "metamodel"
    if rel.name == "tool.yaml" and len(parts) == 1:
        return "tool"
    if parts[:2] == ("syntax", "description.md"):
        return "description"
    if parts[:2] == ("syntax", "generator"):
        return "template" if rel.suffix == ".j2" else "template code"
    if parts[0] == "checks":
        return "check code"
    if parts[0] == "layout":
        return "layout code"
    if parts[0] == "examples":
        return "examples"
    return "other"


def count_file(path: Path) -> int:
    pattern = COMMENT.get(path.suffix)
    text = path.read_bytes().decode("utf-8", errors="replace")
    return sum(1 for line in text.splitlines() if line.strip() and not (pattern and pattern.match(line)))


def count_package(root: Path) -> dict:
    counts: dict[str, int] = {}
    foreign: dict[str, int] = {}
    for path in sorted(root.rglob("*")):
        if not path.is_file() or SKIP_DIRS & set(path.parts) or path.name in SKIP_FILES:
            continue
        rel = path.relative_to(root)
        if path.suffix in FOREIGN:
            foreign[rel.as_posix()] = count_file(path)
            continue
        key = component(rel)
        counts[key] = counts.get(key, 0) + count_file(path)
    return {
        "package": root.name,
        "components": counts,
        "declarative": sum(counts.get(k, 0) for k in DECLARATIVE),
        "code": sum(counts.get(k, 0) for k in CODE),
        "foreign": foreign,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packages", nargs="+", type=Path)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()
    results = [count_package(p) for p in args.packages]
    if args.json:
        print(json.dumps(results, indent=2))
        return
    keys = DECLARATIVE + CODE + ["other"]
    print("| component | " + " | ".join(r["package"] for r in results) + " |")
    print("|---|" + "---|" * len(results))
    for key in keys:
        print(f"| {key} | " + " | ".join(str(r["components"].get(key, 0)) for r in results) + " |")
    print("| **declarative** | " + " | ".join(str(r["declarative"]) for r in results) + " |")
    print("| **code** | " + " | ".join(str(r["code"]) for r in results) + " |")


if __name__ == "__main__":
    main()
