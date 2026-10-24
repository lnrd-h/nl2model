# nl2model

Prototype of a language-independent framework that turns a scenario described in
natural language into a model file the target tool can import. Everything
language-specific lives in a language package; the core never branches on a
language.

Two routes per run:

- **A**: the LLM writes the target syntax directly.
- **B**: the LLM writes an intermediate representation (JSON, constrained by a
  schema derived from the metamodel), a deterministic generator writes the file.

## Language packages

```
languages/<name>/
  package.yaml            name, version, file extension, supported routes, sources
  metamodel.yaml          abstract syntax: model types, classes, relations, attributes, rules
  syntax/description.md   serialisation rules, used in the route A prompt
  syntax/generator/       Jinja templates for route B (main.j2), optional extension.py
  tool.yaml               well-formedness check, layout command, tool-side spellings
  checks/                 files the check needs (e.g. XSD)
  examples/<case>/        scenario.md, ir.json, target.<ext>
  ANBINDUNG.md            effort log of connecting the language
```

A package counts as connected once the package checker passes.

## Usage

```
uv sync
npm install --prefix languages/bpmn/layout
uv run python -m nl2model check languages/bpmn
uv run python -m nl2model prompt languages/bpmn --route A
uv run python -m nl2model schema languages/bpmn
uv run python -m nl2model generate languages/bpmn languages/bpmn/examples/bestellung/ir.json -o out.bpmn
uv run pytest
```

`tools/viewer/index.html?file=<path>` renders a BPMN file with bpmn-js when the
repository is served over HTTP.
