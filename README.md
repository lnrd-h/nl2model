# nl2model

Turns a scenario described in natural language into a model file for a target modelling
language, using an LLM. Everything language-specific lives in a language package; the core
contains no language-specific code. Packages included: BPMN 2.0, 4EM (ADL import into the ADOxx
4EM toolkit) and rota, a small textual language.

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

API keys in `.env`: `OPENROUTER_API_KEY`, `ANTHROPIC_API_KEY`, `DEEPSEEK_API_KEY` (judge).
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

Change logs (`NACH-EINFRIEREN.md`, `languages/*/ANBINDUNG.md`) and the rota specification are
in German. The tag `freeze-1` marks the core before the rota package was added.

## License

Code: MIT, see `LICENSE`. Own scenarios, all fact lists and results: CC BY 4.0. The 4EM scenario
texts are from Kolev et al. 2026 (Zenodo 10.5281/zenodo.17195451, CC BY 4.0); the BPMN XML
schemas are from the OMG (omg.org/spec/BPMN).
