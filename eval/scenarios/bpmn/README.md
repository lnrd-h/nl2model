# BPMN evaluation corpus

14 scenarios: 10 process descriptions from the benchmark of Kourani et al. 2025 and 4 own
scenarios (2 weakness, 2 stress). Each folder holds `facts.yaml` (the fact list the judge checks
against) and `meta.yaml` (source, size, difficulty). The own scenarios also hold `scenario.md`
(the input text). For k01 to k10 it is not included, `tools/fetch_kourani.py` restores it (see
Kourani texts below).
Difficulty follows the fact count, fixed before the runs: easy up to 25, medium 26 to 35,
hard above 35 (recalibrated 26.10.2026 for atomic facts, as in `meta.yaml`).

| id | source | words | facts | difficulty | kind | reason chosen |
|---|---|---|---|---|---|---|
| k01 | Kourani long/15 | 79 | 22 | easy | benchmark | shortest text; plain sequence with a decision whose negative outcome is not described |
| k02 | Kourani long/01 | 88 | 21 | easy | benchmark | short; two decisions with only the positive outcome described, alternating roles |
| k03 | Kourani long/08 | 92 | 22 | easy | benchmark | baseline without any branching: pure sequence with one named team |
| k04 | Kourani long/09 | 97 | 23 | easy | benchmark | loop (refine and test again) and two different end outcomes |
| k05 | Kourani long/13 | 99 | 24 | easy | benchmark | decision with both outcomes described, the paths merge again, optional step at the end |
| k06 | Kourani long/19 | 109 | 23 | easy | benchmark | parallelism, exclusive choice, a branch independent of another, loop over returns |
| k07 | Kourani long/14 | 126 | 25 | easy | benchmark | loop of several review rounds with optional adjustments, three roles |
| k08 | Kourani long/20 | 162 | 37 | hard | benchmark | parallel work of three roles with synchronisation, optional branch given as a percentage |
| k09 | Kourani long/16 | 219 | 43 | hard | benchmark | most constructs: parallelism, any-order steps, two loops, conditional investigation, five roles |
| k10 | Kourani long/18 | 230 | 42 | hard | benchmark | longest text: decisions, parallelism, deadline, grouped sub-steps, loop per semester |
| own01 | own, LLM-generated | 162 | 27 | medium | weakness | as-is invoice processing with media break, duplicate check and a dead end for non-matching invoices |
| own02 | own, LLM-generated | 160 | 29 | medium | weakness | as-is damage reports with duplicate inspection, media break and a tenant who is never informed |
| own03 | own, LLM-generated | 146 | 30 | medium | stress | collaboration: three pools, lanes in two of them, seven messages between pools |
| own04 | own, LLM-generated | 180 | 33 | medium | stress | constructs outside the package: sub-process, data object, interrupting and timer boundary events |

Total: 1,949 words, 401 facts.

## Kourani texts

Source: `github.com/humam-kourani/EvaluatingLLMsProcessModeling`, folder
`ground_truth/ground_truth_process_descriptions`, commit `0a0f8cb` (2024-11-13), fetched
2026-10-26. The folder holds three length variants per process (`short`, `med`, `long`); the 79 to
230 word range cited in the paper is the `long` set, so all ten texts come from there. The
repository states no license, so the texts are not included here, and their fact lists carry no
`evidence` spans. `uv run python tools/fetch_kourani.py` downloads the texts from the pinned commit
and checks each against the git blob hash in `meta.yaml`; the result is byte-identical to the
files the runs used.

Selection: the 20 texts cluster between 79 and 99 words (15 of them), five are longer (109 to
230). The ten chosen cover the whole range (79, 88, 92, 97, 99, 109, 126, 162, 219, 230) and each
adds at least one construct the others lack. Not chosen:

- 02, 03, 04, 05, 06, 07, 10, 11, 12: all 85 to 98 words and mostly sequential, already
  represented by k02 to k05
- 17 (196 words): length band covered by k09 and k10; its topic (online order, stock check,
  shipping) is close to the `bestellung` example in `languages/bpmn/examples/`

k06 is also an online purchase, but told from the buyer's side without stock check or shipping,
and it is the only text with an explicit independent branch; it stays in.

## Own scenarios

Written by Claude Opus 5.5 on 2026-10-26, `origin: llm-generated` in
`meta.yaml`. Texts reviewed and released on 2026-11-17 (`reviewed: true`); fact lists checked by sample. Topics avoid
the two package examples (leave request, online order).

- **own01**: supplier invoices at a metalworking company. W1 media break (PDF printed, data typed
  by hand), W2 duplicate check (clerk compares again after the purchaser), W3 no path for a
  non-matching invoice (stays in the tray, nobody informed).
- **own02**: damage reports at a property management company. W1 duplicate inspection
  (caretaker, then property manager), W2 media break (phone, paper form, spreadsheet), W3 the
  tenant is never informed about the decision or the appointment.
- **own03**: windscreen replacement between car owner, workshop and insurer. The package covers
  pools, lanes and message flows; the stress is several process models with message flows
  between them in one run, and a car owner pool whose own process is only partly described.
- **own04**: lift safety inspection. Four points the package excludes (header of
  `metamodel.yaml`): the inspection as a sub-process with three ordered steps, the inspection
  report as a data object, an interrupting event at any point of the inspection, and a timer on
  the decision task after which another role takes over. `meta.yaml` maps each point to its facts.

Weaknesses stated as an absence (nobody is informed) cannot be shown by the presence of a fact.
For those, `weaknesses[].facts` lists the facts of the path that ends without the step, and the
missing step is in `not_in_text`; the weakness is kept if the model has the path and not the step.

## Fact conventions

- `element`: a task, start, end, decision, role, party or document named in the text.
- `relation`: order (`A happens before B`), performer (`R performs A`), conditional successor
  (`If c, B follows A`), parallelism, loop, part-of, message between parties.
- `attribute`: a property of one element (optional, deadline, frequency, share of cases).
- Performer facts only where the text names who does the step. In k06 the user is the only actor,
  so one role fact replaces a performer fact per task.
- Order facts rest on explicit markers (then, after, once, before, finally) or, for lists of
  steps in one sentence, on the order of the list. Where the text leaves the order open, there is
  no order fact.
- Every `evidence` (own scenarios only) is a verbatim span of `scenario.md`, curly apostrophes included.
- `not_in_text` lists what a model plausibly adds from general knowledge: missing negative paths,
  notifications, payments, limits on loops.

## Doubtful points in the Kourani texts

Ambiguities a judge will meet; the fact lists do not resolve them, they only state what is there.

- k01 (15): no outcome when the criteria are not met; whether corrections depend on found gaps is
  left open ("necessary corrections"); "external audit" is read as the auditors' review.
- k02 (01): no path for an uninterested customer or a declined quote; the role is a disjunction
  ("Sales staff or customer support"), the sales representative may be the same people.
- k03 (08): "a fix, training, or policy change" may be kinds of solution or alternative paths;
  order of closing the report and notifying stakeholders is open.
- k04 (09): "may be refined" and "If a refinement is needed" describe the same loop twice; no
  decision point or criterion for approval against discarding, nor its link to the loop.
- k05 (13): two determinations (complaint valid, refund justified) but only the refund outcome
  continues; an invalid complaint has no path of its own.
- k06 (19): "simultaneously" for one actor; the reward branch is "independent of the payment
  activities" but both must end before the delivery ("Finally"); returns can repeat without limit.
- k07 (14): unclear whether a round repeats both reviews or only one; "allocated" and
  "distributed" may be one step; no approver of the final version is named.
- k08 (20): the manager "also" orders from the sommelier, yet only 80 percent of orders include
  alcohol, so whether the sommelier branch is conditional is open; the 80 percent cannot be
  modelled; the synchronisation names food, wine and cart but not the nonalcoholic drinks; no
  explicit end.
- k09 (16): the return to the review after clarifications is only implied ("Once all documents
  are reviewed without issues"); no path for "no high risk" is stated, "After all risks are
  addressed" implies the join; "audit team" and "central audit team" are probably the same.
- k10 (18): the end of the cancellation path is not stated; the wait for missing documents is
  implied; where the parallel fee processing joins is open; which steps repeat each semester is
  open; visa assistance has no position relative to account setup.

## Validation

All evidence spans, fact ids, weakness references and the `words`, `facts` and `difficulty`
values in `meta.yaml` were checked by script against `scenario.md` (for k01 to k10 the fetched
texts) and `facts.yaml`.
