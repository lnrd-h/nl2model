"""Loads a language package directory (layout described in README.md)."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .metamodel import Metamodel, load_metamodel

ROUTES = {"A", "B"}
FORMAT_VERSION = 1


class PackageError(ValueError):
    pass


@dataclass
class Example:
    name: str
    scenario: str
    ir: dict | None
    target: str | None
    target_path: Path | None


@dataclass
class LanguagePackage:
    root: Path
    name: str
    title: str
    version: str
    file_extension: str
    routes: list[str]
    metamodel: Metamodel
    tool: dict
    description: str | None
    examples: list[Example] = field(default_factory=list)

    @property
    def encoding(self) -> str:
        return self.tool.get("encoding", "utf-8")

    def write_target(self, path: Path, text: str) -> None:
        Path(path).write_text(text, encoding=self.encoding, errors="replace")

    @property
    def generator_dir(self) -> Path:
        return self.root / "syntax" / "generator"

    def path(self, relative: str) -> Path:
        return self.root / relative


def _load_examples(root: Path, ext: str, encoding: str) -> list[Example]:
    examples = []
    base = root / "examples"
    if not base.is_dir():
        return examples
    for case in sorted(p for p in base.iterdir() if p.is_dir()):
        scenario = (case / "scenario.md").read_text(encoding="utf-8")
        ir_path = case / "ir.json"
        target_path = case / f"target{ext}"
        examples.append(
            Example(
                name=case.name,
                scenario=scenario.strip(),
                ir=json.loads(ir_path.read_text(encoding="utf-8")) if ir_path.exists() else None,
                target=target_path.read_text(encoding=encoding) if target_path.exists() else None,
                target_path=target_path if target_path.exists() else None,
            )
        )
    return examples


def load_package(root: Path) -> LanguagePackage:
    root = Path(root)
    manifest_path = root / "package.yaml"
    if not manifest_path.exists():
        raise PackageError(f"{root}: package.yaml missing")
    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))
    missing = [k for k in ("name", "version", "format", "file_extension", "routes") if k not in manifest]
    if missing:
        raise PackageError(f"package.yaml: missing {', '.join(missing)}")
    if manifest["format"] != FORMAT_VERSION:
        raise PackageError(f"package.yaml: format {manifest['format']}, core reads format {FORMAT_VERSION}")
    routes = [str(r) for r in manifest["routes"]]
    if not set(routes) <= ROUTES:
        raise PackageError(f"package.yaml: routes must be a subset of {sorted(ROUTES)}")

    metamodel = load_metamodel(root / "metamodel.yaml")
    tool_path = root / "tool.yaml"
    tool = yaml.safe_load(tool_path.read_text(encoding="utf-8")) if tool_path.exists() else {}

    description_path = root / "syntax" / "description.md"
    description = description_path.read_text(encoding="utf-8") if description_path.exists() else None
    if "A" in routes and description is None:
        raise PackageError("route A needs syntax/description.md")
    if "B" in routes and not (root / "syntax" / "generator" / "main.j2").exists():
        raise PackageError("route B needs syntax/generator/main.j2")

    ext = manifest["file_extension"]
    return LanguagePackage(
        root=root,
        name=manifest["name"],
        title=manifest.get("title", manifest["name"]),
        version=str(manifest["version"]),
        file_extension=ext,
        routes=routes,
        metamodel=metamodel,
        tool=tool or {},
        description=description,
        examples=_load_examples(root, ext, (tool or {}).get("encoding", "utf-8")),
    )
