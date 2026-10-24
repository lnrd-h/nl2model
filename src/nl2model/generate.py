"""Route B generator: renders the package's templates from an IR."""

from __future__ import annotations

import importlib.util
import re

from jinja2 import Environment, FileSystemLoader

from .package import LanguagePackage


class View:
    """Lookup helpers over one IR, exposed to the templates."""

    def __init__(self, ir: dict, pkg: LanguagePackage):
        self.ir = ir
        self.mm = pkg.metamodel
        self.models = ir.get("models", [])
        self._objects = {o["id"]: o for m in self.models for o in m.get("objects", [])}
        self._models = {m["id"]: m for m in self.models}
        self._owner = {o["id"]: m for m in self.models for o in m.get("objects", [])}
        self._relations = [r for m in self.models for r in m.get("relations", [])]

    def object(self, oid):
        return self._objects.get(oid)

    def model(self, mid):
        return self._models.get(mid)

    def owner(self, oid):
        return self._owner.get(oid)

    def is_a(self, obj, cls):
        return obj.get("class") in self.mm.classes and self.mm.is_a(obj["class"], cls)

    def models_of(self, model_type):
        return [m for m in self.models if m.get("type") == model_type]

    def objects(self, model, cls=None):
        return [o for o in model.get("objects", []) if cls is None or self.is_a(o, cls)]

    def relations(self, model=None, rtype=None):
        source = model.get("relations", []) if model else self._relations
        return [r for r in source if rtype is None or r.get("type") == rtype]

    def children(self, obj, cls=None):
        return [o for o in self._objects.values() if o.get("in") == obj["id"] and (cls is None or self.is_a(o, cls))]

    def incoming(self, obj, rtype=None):
        return [r for r in self.relations(rtype=rtype) if r.get("to") == obj["id"]]

    def outgoing(self, obj, rtype=None):
        return [r for r in self.relations(rtype=rtype) if r.get("from") == obj["id"]]


def ncname(value: str) -> str:
    """Turn an arbitrary id into a valid XML NCName, deterministically."""
    s = re.sub(r"[^A-Za-z0-9_.-]", "_", str(value))
    if not re.match(r"[A-Za-z_]", s):
        s = "_" + s
    return s


def _load_extension(pkg: LanguagePackage, env: Environment) -> None:
    path = pkg.generator_dir / "extension.py"
    if not path.exists():
        return
    spec = importlib.util.spec_from_file_location(f"nl2model_ext_{pkg.name}", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.register(env)


def generate(pkg: LanguagePackage, ir: dict) -> str:
    env = Environment(
        loader=FileSystemLoader(pkg.generator_dir),
        trim_blocks=True,
        lstrip_blocks=True,
        keep_trailing_newline=True,
    )
    env.filters["ncname"] = ncname
    spellings = pkg.tool.get("spellings", {})
    env.filters["spell"] = lambda name: spellings.get(name, name)
    _load_extension(pkg, env)
    view = View(ir, pkg)
    return env.get_template("main.j2").render(ir=ir, v=view, tool=pkg.tool, pkg=pkg)
