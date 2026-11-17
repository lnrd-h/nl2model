# rota evaluation corpus

Six own scenarios, written alongside the language specification (`spec/rota/SPEZIFIKATION.md`)
from the selection criteria and committed before the package was bound. Each folder holds
`scenario.md`, `facts.yaml`, `meta.yaml` and `reference.rota`. The reference model is a parser test
fixture (`tests/test_rota.py`), not a gold model: the judge only uses the fact list.

| id | words | facts | not expressible | difficulty | kind | content |
|---|---|---|---|---|---|---|
| own01 | 117 | 23 | 2 | easy | regular | one weekly rotation, two fixed duties |
| own02 | 171 | 37 | 2 | medium | regular | weekly and two-weekly rotations, cover and skip during one absence |
| own03 | 171 | 39 | 2 | medium | regular | monthly and three-monthly rotations, absence without cover |
| own04 | 185 | 51 | 6 | hard | regular | two rotations, covers for a rotation and for a fixed duty, skip |
| own05 | 151 | 34 | 2 | medium | weakness | rotation with two of five members, fixed duties lapse during an absence |
| own06 | 200 | 56 | 2 | hard | stress | twelve members (upper bound), monthly turns from the 31st, a pause the language cannot express |

Total: 995 words, 240 facts. Difficulty by fact count, fixed before the runs: easy up to 25, medium
26 to 45, hard above 45.

`origin: llm-generated` in `meta.yaml`. Texts reviewed and released on 2026-11-17 (`reviewed: true`); fact lists checked by sample.

## Fact lists

Same format as `../bpmn/README.md` and `../4em/README.md`, with one addition:

- `expressible: false` marks a stated fact the language cannot express (spec, section 9), such as
  the reason someone is or is not in a rotation, or a pause of a single duty. These facts are
  reported separately, like the `cross` facts of 4EM, and do not count in recall.
- Negative facts ("nobody takes over the compost") state that the text rules something out; a model
  covers them by leaving the cover away.
- Skipping an absent member is a fact where the text says so; in a model it follows from an absence
  without a cover for that rotation.

Doubtful points found while writing the lists, with the reading adopted: own03 treats the treasurer role as a duty fixed to
Dorota; own05 treats the mowing as fixed to Kofi although only the compost is called permanent;
own06 reads "the Okafors in flat 12" as the member flat 12 and "in July 2027" as one absence.
