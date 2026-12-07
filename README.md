# nl2model

Turns a scenario described in natural language into a model file for a target modelling
language, using an LLM. Everything language-specific lives in a language package; the core
contains no language-specific code. Packages included: BPMN 2.0, 4EM (For Enterprise Modelling, as ADL
import into the ADOxx 4EM toolkit) and rota, a small textual language.

Two routes per run:

- **A**: the LLM writes the target file directly.
- **B**: the LLM writes a JSON intermediate representation, constrained by a schema derived from
  the package metamodel; a generator writes the target file.

Every output is checked against the package; failed checks go back to the LLM as repair rounds.

## Setup

Python 3.14 with [uv](https://docs.astral.sh/uv/), Node.js for the BPMN layout.

```
uv sync
npm install --prefix languages/bpmn/layout
```

Without the npm step the BPMN package check and its test fail; 4EM and rota do not need it.

API keys in `.env` (template `.env.example`): `OPENROUTER_API_KEY`, `ANTHROPIC_API_KEY`,
`DEEPSEEK_API_KEY` (judge).
Model entries are in `models.yaml`.

## Usage

```
uv run python -m nl2model run languages/bpmn scenario.md --route B --model sonnet
uv run python -m nl2model ui                     # web interface on http://127.0.0.1:8766
uv run python -m nl2model check languages/rota   # package checker
uv run pytest
```

## Evaluation

`eval/` holds the scenarios with fact lists, the run specifications (`main.yaml`,
`ablation.yaml`, `pilot.yaml`, `size.yaml`), the hand ratings of the judge and the results.
The ten BPMN texts by Kourani et al. are not included (no license); fetch them first:

```
uv run python tools/fetch_kourani.py
uv run python -m nl2model batch eval/main.yaml --judge --judge-model judge_flash_low
uv run python tools/analysis.py
```

The run folders are not included; `eval/results/` holds one summary row per run and the analysis.
`tools/analysis.py` recomputes the analysis from your own runs under `runs/`.

## Language packages

Each package was built in the same eight steps, logged in `languages/<name>/ANBINDUNG.md`:
1 survey the sources, 2 scope the sub-language, 3 abstract syntax, 4 tool details, 5 concrete
syntax, 6 examples, 7 acceptance by the package checker, 8 the log itself. `F<n>` in a log row
names a decision on the package format, described in that row. The tag `freeze-1` marks the core
before the rota package was added; later core changes are listed in `NACH-EINFRIEREN.md`. These
logs, `NACH-EINFRIEREN.md` and the rota specification are in German.

## License

Code and documentation: MIT, see `LICENSE`, unless stated otherwise. Own scenarios, the fact
lists of own and Kolev scenarios, and the results: CC BY 4.0. The fact lists of the BPMN
scenarios k01 to k10 describe third-party texts without a license; no license is granted for
them, nor for the lines of the hand-rating files in `eval/pilot/` and `eval/spotcheck/` that
quote them. The 4EM scenario texts are from Kolev et al. 2026 (Zenodo 10.5281/zenodo.17195451,
CC BY 4.0). The BPMN XML schemas in `languages/bpmn/checks/xsd/` are unchanged files of the OMG
(omg.org/spec/BPMN) and not covered by the MIT license.
