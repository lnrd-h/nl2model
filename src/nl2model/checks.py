"""Well-formedness check, reader and layout step, all configured in tool.yaml."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
from functools import lru_cache
from pathlib import Path

import xmlschema

from .package import LanguagePackage


@lru_cache(maxsize=8)
def _xsd(path: str) -> xmlschema.XMLSchema:
    return xmlschema.XMLSchema(path)


def check_wellformed(pkg: LanguagePackage, text: str) -> list[str]:
    """Problems found by the package's checker; empty means well-formed."""
    check = pkg.tool.get("check") or {"kind": "none"}
    kind = check.get("kind")
    if kind == "none":
        return []
    if kind == "xsd":
        schema = _xsd(str(pkg.path(check["schema"])))
        try:
            errors = list(schema.iter_errors(text))
        except Exception as exc:  # not even parseable XML
            return [f"not well-formed XML: {exc}"]
        return [f"{e.path or '/'}: {e.reason}" for e in errors]
    if kind == "command":
        proc, _ = _run_on_file(pkg, list(check["command"]), text)
        return [] if proc.returncode == 0 else [line for line in (proc.stdout + proc.stderr).splitlines() if line.strip()]
    raise ValueError(f"unknown check kind {kind!r}")


def read_back(pkg: LanguagePackage, text: str) -> tuple[dict | None, list[str]]:
    """Target file back to the intermediate representation, via the package's reader."""
    reader = pkg.tool.get("reader")
    if not reader:
        return None, []
    proc, _ = _run_on_file(pkg, list(reader["command"]), text)
    if proc.returncode != 0:
        return None, [line for line in (proc.stdout + proc.stderr).splitlines() if line.strip()] or ["file could not be read"]
    return json.loads(proc.stdout), []


def apply_layout(pkg: LanguagePackage, text: str) -> str:
    layout = pkg.tool.get("layout") or {"kind": "none"}
    if layout.get("kind", "command") == "none":
        return text
    proc, output = _run_on_file(pkg, list(layout["command"]), text)
    if proc.returncode != 0 or output is None:
        raise RuntimeError(f"layout failed: {(proc.stdout + proc.stderr).strip()}")
    return output


def _run_on_file(pkg: LanguagePackage, command: list[str], text: str):
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / f"in{pkg.file_extension}"
        dst = Path(tmp) / f"out{pkg.file_extension}"
        src.write_text(text, encoding="utf-8")
        args = [a.format(input=src, output=dst) for a in command]
        if args[0] == "python":
            args[0] = sys.executable
        # package scripts print UTF-8 whatever the console code page is
        env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
        proc = subprocess.run(args, cwd=pkg.root, capture_output=True, text=True, encoding="utf-8", env=env)
        return proc, dst.read_text(encoding="utf-8") if dst.exists() else None
