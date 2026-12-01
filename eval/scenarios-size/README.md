# Size test scenarios

One additional scenario per language, much longer and more complex than the evaluation corpus in
`../scenarios/`. They show how the pipeline behaves with clearly larger inputs: validity, repair
rounds, number of elements, tokens, duration and outputs cut off at the output limit. There is no
fact list, so no recall is computed. The scenarios are kept apart from the corpus, so the main and
ablation runs stay unchanged. Runs: `../size.yaml`.

| language | id | words | longest corpus text | content |
|---|---|---|---|---|
| bpmn | size01 | 1621 | 230 (k10) | building permit procedure: 11 roles, one applicant, 15 decisions, 5 parallel blocks, 7 loops, 4 end outcomes |
| 4em | size01 | 3294 | 1359 (k-c4) | maker of electric cargo bikes, controlled style with sub-model headings like k-c4, all six sub-models |
| rota | size01 | 1072 | 200 (own06) | volunteer fire brigade: 16 members, 20 duties, 6 rotations, 10 absences with covers and skips |

Written by Claude Opus 5.5 on 2026-12-01, `origin: llm-generated` in `meta.yaml`. Texts reviewed
and released on 2026-12-01 (`reviewed: true`).

The BPMN text stays within what the package covers: no sub-processes, data objects, timers or
interrupting events, which `../scenarios/bpmn/own04` covers. The rota text contains nothing the
language cannot express. Doubtful points a modeller may meet are listed in each `meta.yaml` under
`notes`.
