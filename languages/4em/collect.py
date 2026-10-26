"""Collects the ADL files of many runs into one file for a single toolkit import.

    python languages/4em/collect.py <dir> -o <out.adl>

Finds every model.adl below <dir>, appends the run id (its folder path below <dir>) to each
model name, writes the header once and checks the result. Encoding stays cp1252.
"""

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "checks"))
import adl  # noqa: E402

ENCODING = adl.TOOL["encoding"]


def run_id(path: Path, base: Path) -> str:
    parts = path.parent.relative_to(base).parts
    return "-".join(parts) if parts else path.parent.name


def collect(files: list[tuple[str, str]]) -> tuple[str, list[str]]:
    """(run id, ADL text) pairs to one ADL text; also returns the new model names."""
    body, names, used = [], [], set()
    for rid, text in files:
        heads = list(adl.MODEL.finditer(text))
        if not heads:
            raise ValueError(f"{rid}: no model found")
        chunk = text[heads[0].start():].rstrip() + "\n"
        for head in reversed(heads):
            base = f"{head['name']} ({rid})".replace("<", "(").replace(">", ")")
            name, n = base, 2
            while name in used:
                name, n = f"{base} {n}", n + 1
            used.add(name)
            names.append(name)
            start = head.start() - heads[0].start()
            prefix = "BUSINESS PROCESS MODEL <"
            chunk = chunk[:start + len(prefix)] + name + chunk[start + len(prefix) + len(head["name"]):]
        body.append(chunk)
    header = (
        "//////////////////////////////////////////////////////////////\n"
        "//\n"
        f"// Collected by nl2model: {len(names)} models from {len(files)} runs\n"
        "//\n"
        "//////////////////////////////////////////////////////////////\n\n"
        f"VERSION <{adl.TOOL['adl_version']}>\n\n\n"
    )
    return header + "\n\n".join(body), names


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="collect.py")
    parser.add_argument("dir", type=Path, help="folder with runs, e.g. runs/eval/4em_A_glm")
    parser.add_argument("-o", "--output", type=Path, required=True)
    parser.add_argument("--name", default="model.adl")
    args = parser.parse_args(argv)

    paths = sorted(args.dir.rglob(args.name))
    if not paths:
        print(f"no {args.name} below {args.dir}", file=sys.stderr)
        return 1
    files = [(run_id(p, args.dir), p.read_text(encoding=ENCODING)) for p in paths]
    text, names = collect(files)
    problems = adl.check(text)
    args.output.write_text(text, encoding=ENCODING, errors="replace")
    for rid, _ in files:
        print(rid)
    print(f"{len(names)} models from {len(files)} runs: {args.output}")
    if problems:
        print("\n".join(problems), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
