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
uv run python tools/count_lines.py languages/bpmn languages/4em   # lines per component, effort log
```

`package.yaml` carries `format`, the version of the package format the core reads (currently 1).
The core refuses a package written for another format.

**Clarification.** An optional LLM call before generation checks the scenario against the
metamodel and returns questions (mode `ask`, web interface only) and stated assumptions. Answers
and assumptions are appended to the scenario for generation; `run.json` keeps them under
`clarification`, with the user message as sent. On the command line and in batch cells
(`clarify: true`, cell suffix `_clar`) the step runs in mode `assume`; evaluation runs leave it off.

```
uv run python -m nl2model clarify languages/bpmn scenario.md --mode ask --model sonnet
uv run python -m nl2model run languages/bpmn scenario.md --clarify
```

**Web interface.** `uv run python -m nl2model ui` serves
`http://127.0.0.1:8766`: scenario, language, route and LLM, clarification questions to answer or
skip, then the model file to download and the run protocol. Runs go to `runs/ui/`.

`tools/viewer/index.html?file=<path>` renders a BPMN file with bpmn-js when the
repository is served over HTTP.

## Evaluation

Scenarios live in `eval/scenarios/<language>/<id>/` with `scenario.md`, `facts.yaml` (facts,
`weaknesses`, `not_in_text`) and `meta.yaml`. API keys come from `.env` in the working directory, or from `--env-file <path>`.

**Ablation.** `run` and `prompt` take `--no-examples`, `--no-descriptions` (all `description`
fields of `metamodel.yaml`: model types, classes, relations, attributes) and `--no-fidelity` (the
sentence on modelling exactly what the description says, in `route_a.j2` and `route_b.j2`). The
parts a run used are recorded in `run.json` under `prompt_parts`.

**Batch.** A spec lists cells; `language`, `route` and `model` may be lists and expand to their
product. Paths are relative to the working directory.

```yaml
runs: runs/eval              # default
scenarios: eval/scenarios    # default
repetitions: 3               # default
cells:
  - {language: [bpmn, 4em], route: [A, B], model: [glm, sonnet]}
  - {language: bpmn, route: [A, B], model: glm, scenarios: [k01, k02, k03, k04], leave_out: [examples]}
  - {language: 4em, route: [A, B], model: glm, scenarios: [k-c1, k-c2, k-o1, own01], leave_out: [fidelity]}
```

```
uv run python -m nl2model batch eval.yaml --dry-run          # list planned runs, done or todo
uv run python -m nl2model batch eval.yaml [--judge]
uv run python -m nl2model batch eval.yaml --summary-only     # rewrite the CSV only
```

Runs go to `runs/eval/<cell>/<scenario>/<rep>/`; the cell name is `<language>_<route>_<model>`
plus `_noex`, `_nodesc`, `_nofid`. A run counts as done once its `run.json` exists, so an
interrupted batch resumes where it stopped; runs that raised (network, provider) leave no
`run.json` and are retried. `runs/eval/summary.csv` has one row per planned run: status, calls,
repair rounds, tokens, cost, seconds, `wellformed_round0` (first answer passed every check and the
run ended ok), `wellformed_final`, difficulty from `meta.yaml`, and the judge scores if present.

**Judge.** The judge (`judge` in `models.yaml`, DeepSeek, thinking left at the provider default,
which is on) sees the fact list and a neutral statement list of the model, never the route, the
generating model or the file. The statement list comes from the target file read back by the
package reader, for both routes, so both pass the same channel; sorted, without ids.

```
uv run python -m nl2model render runs/eval/4em_A_glm/k-c1/1               # what the judge sees
uv run python -m nl2model judge runs/eval/4em_A_glm/k-c1/1 eval/scenarios/4em/k-c1/facts.yaml
```

`judge.json` next to `run.json` holds the statements, the verdict, the reasoning and the scores:
recall (fact present yes 1, partial 0.5, no 0, over all facts), precision (statements covered by a
fact or weakness over all statements), `precision_judged` (covered over covered plus invented,
leaving out statements the judge marks as neither), invented statements and the share of kept
weaknesses. DeepSeek offers JSON mode but no JSON schema, so the answer is validated against the
schema and asked again once if it does not match.

**4EM collection import.** One ADL file per cell for a single import into the 4EM toolkit; model
names get the run id appended (`<name> (<scenario>-<rep>)`), the header is written once, the
encoding stays cp1252, and the result is checked with the package checker:

```
uv run python languages/4em/collect.py runs/eval/4em_A_glm -o runs/eval/4em_A_glm.adl
```
