"""Statistics for the main runs and the ablation, against the expectations listed in EXPECTATIONS.

Scenario-level aggregation before every test: a scenario counts as valid when at least 2 of its 3 runs are;
recall and precision are the mean over its valid runs, tokens and seconds over all its runs. A against B is paired
by scenario, separately per language and LLM. Intervals are over scenarios too: the three runs of a scenario are not
independent trials. Stress scenarios are left out of every rate and test and shown only in the
sensitivity tables. 4EM facts with perspective 'cross' and rota facts with 'expressible: false' are left out of
recall and precision and reported on their own. No scipy: the tests are small enough to compute exactly.
"""

from __future__ import annotations

EXPECTATIONS = [
    "H1: route B's first answer is valid more often than route A's, most clearly for 4EM.",
    'H2: the gap shrinks in the repair loop, with most of the gain in round 1.',
    'H4: route B reaches a higher mean recall than route A, and the gap grows with difficulty.',
    'H5: built-in weaknesses are partly smoothed over on both routes.',
    'H6: route A produces more output tokens than route B.',
]

import argparse
import itertools
import json
import math
import re
import statistics as st
from collections import Counter, defaultdict
from pathlib import Path

import jsonschema
import yaml

from nl2model.batch import load_spec, plan
from nl2model.checks import check_wellformed, read_back
from nl2model.generate import generate
from nl2model.ir import validate_ir
from nl2model.package import load_package
from nl2model.schema import ir_schema, strip_nulls

PRESENT = {"yes": 1.0, "partial": 0.5, "no": 0.0}
LANGS = ("bpmn", "4em", "rota")
MODELS = ("glm", "sonnet")
MAX_REPAIRS = 5


# ---------- intervals and tests ----------

def _poisson_lambda(x: int, alpha: float) -> float:
    """lambda_x of Brown et al. 2001, eq. (10): P(Y <= x-1) = 1 - alpha for Y ~ Poisson(lambda)."""
    lo, hi = 0.0, 50.0
    for _ in range(200):
        mid = (lo + hi) / 2
        cdf = math.exp(-mid) * sum(mid ** k / math.factorial(k) for k in range(x))
        lo, hi = (mid, hi) if cdf > 1 - alpha else (lo, mid)
    return (lo + hi) / 2


def wilson(x: int, n: int, alpha: float = 0.05) -> tuple[float, float]:
    """Wilson interval with the boundary modification of Brown et al. 2001, section 4.1.1 (x* = 2 below n = 50, else 3)."""
    if n == 0:
        return (math.nan, math.nan)
    z = 1.959963984540054
    p = x / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    lo, hi = max(0.0, centre - half), min(1.0, centre + half)
    xstar = 2 if n < 50 else 3
    if 1 <= x <= xstar:
        lo = _poisson_lambda(x, alpha) / n
    if 1 <= n - x <= xstar:
        hi = 1 - _poisson_lambda(n - x, alpha) / n
    return lo, hi


def mcnemar(b: int, c: int) -> dict:
    """b: only A valid, c: only B valid. Mid-p and asymptotic test without continuity correction (Fagerland et al. 2013)."""
    n = b + c
    if n == 0:
        return {"b": b, "c": c, "mid_p": None, "asym_p": None}
    pmf = [math.comb(n, k) / 2 ** n for k in range(n + 1)]
    k = min(b, c)
    # Fagerland et al. 2013, eq. (5); eq. (6) when the discordant counts are equal
    mid = 1 - pmf[k] / 2 if b == c else 2 * sum(pmf[: k + 1]) - pmf[k]
    zsq = (b - c) ** 2 / n
    asym = math.erfc(math.sqrt(zsq / 2))
    return {"b": b, "c": c, "mid_p": mid, "asym_p": asym}


def _ranks(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and abs(values[order[j + 1]] - values[order[i]]) < 1e-12:
            j += 1
        for k in range(i, j + 1):
            ranks[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return ranks


def wilcoxon(diffs: list[float]) -> dict:
    """Signed-rank test as in Demšar 2006, p. 7: zero differences split their ranks between both sums (one dropped
    if their number is odd), T = min(R+, R-); two-sided p exact by enumerating the signs of the non-zero differences."""
    d = [x if abs(x) > 1e-12 else 0.0 for x in diffs]
    zeros = [i for i, x in enumerate(d) if x == 0.0]
    if len(zeros) % 2:
        d.pop(zeros[0])
    n = len(d)
    if n == 0:
        return {"n": 0, "T": None, "p": None}
    r = _ranks([abs(x) for x in d])
    zero_half = sum(r[i] for i in range(n) if d[i] == 0.0) / 2
    nz = [i for i in range(n) if d[i] != 0.0]
    total = sum(r[i] for i in nz)
    rplus = sum(r[i] for i in nz if d[i] > 0) + zero_half
    rminus = sum(r[i] for i in nz if d[i] < 0) + zero_half
    t_obs = min(rplus, rminus)
    hits = 0
    for signs in itertools.product((0, 1), repeat=len(nz)):
        rp = sum(r[i] for i, s in zip(nz, signs) if s) + zero_half
        rm = total - (rp - zero_half) + zero_half
        hits += min(rp, rm) <= t_obs + 1e-9
    return {"n": n, "T": t_obs, "p": hits / 2 ** len(nz)}


def holm(ps: list[float | None]) -> list[float | None]:
    """Adjusted p over the whole list; a cell without a test counts as a comparison (p 1) but gets no value."""
    idx = sorted(range(len(ps)), key=lambda i: 1.0 if ps[i] is None else ps[i])
    out: list[float | None] = [None] * len(ps)
    m, running = len(ps), 0.0
    for rank, i in enumerate(idx):
        if ps[i] is not None:
            running = max(running, min(1.0, (m - rank) * ps[i]))
            out[i] = running
    return out


# ---------- loading ----------

def load_runs(spec_path: Path) -> list[dict]:
    rows = []
    for p in plan(load_spec(spec_path)):
        if not p.done:
            continue
        protocol = json.loads((p.folder / "run.json").read_text(encoding="utf-8"))
        meta_file = p.scenario_file.parent / "meta.yaml"
        meta = yaml.safe_load(meta_file.read_text(encoding="utf-8")) if meta_file.exists() else {}
        usage = protocol.get("usage_total") or {}
        row = {"cell": p.cell, "language": p.language, "route": p.route, "model": p.model, "scenario": p.scenario,
               "rep": p.rep, "difficulty": meta.get("difficulty"), "kind": meta.get("kind"), "ok": protocol["status"] == "ok",
               "status": protocol["status"], "repairs": protocol.get("repair_rounds", 0), "rounds": protocol.get("rounds") or [],
               "output": usage.get("output"), "seconds": protocol.get("seconds"), "folder": p.folder}
        row["checked0"] = bool(row["rounds"]) and not row["rounds"][0]["problems"]
        row["round0"] = row["ok"] and row["checked0"]
        row["output0"] = row["rounds"][0]["usage"].get("output") if row["rounds"] else None
        judged = p.folder / "judge.json"
        if row["ok"] and judged.exists():
            j = json.loads(judged.read_text(encoding="utf-8"))
            if j.get("status") == "ok":
                row |= content_scores(j, p.scenario_file.parent / "facts.yaml")
        rows.append(row)
    return rows


def content_scores(j: dict, facts_file: Path) -> dict:
    raw = yaml.safe_load(facts_file.read_text(encoding="utf-8"))
    facts = raw.get("facts") or []
    cross = {str(f["id"]) for f in facts if f.get("perspective") == "cross" or f.get("expressible") is False}
    weak = {str(w["id"]) for w in raw.get("weaknesses") or []}
    present = {f["id"]: f["present"] for f in j["verdict"]["facts"]}
    def rec(ids):
        return sum(PRESENT.get(present.get(i, "no"), 0.0) for i in ids) / len(ids) if ids else None
    inner = [str(f["id"]) for f in facts if str(f["id"]) not in cross]
    # statements covered only by a cross fact count as neither covered nor invented
    known = set(inner) | weak
    covered = invented = both = 0
    for s in j["verdict"]["statements"]:
        by = set(s.get("covered_by") or [])
        if by & known:
            covered += 1
            both += bool(s.get("invented"))
        elif s.get("invented") and not (by & cross):
            invented += 1
    n = len(j["verdict"]["statements"])
    kept = j["scores"].get("weaknesses_kept")
    return {"recall": rec(inner), "recall_all": rec([str(f["id"]) for f in facts]), "recall_cross": rec(sorted(cross)),
            "precision_judged": covered / (covered + invented) if covered + invented else None,
            # statements marked covered and invented at once counted as invented instead
            "precision_strict": (covered - both) / (covered + invented) if covered + invented else None,
            "precision": covered / n if n else None, "invented": invented, "both": both, "statements": n,
            "weaknesses_kept": kept}


# ---------- aggregation ----------

def by_scenario(rows: list[dict], key) -> dict:
    out: dict = defaultdict(lambda: defaultdict(list))
    for r in rows:
        out[key(r)][r["scenario"]].append(r)
    return out


def scen_mean(runs: list[dict], field: str) -> float | None:
    vals = [r[field] for r in runs if r.get(field) is not None]
    return st.mean(vals) if vals else None


def fmt(x, nd=3):
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "-"
    return f"{x:.{nd}f}"


def fp(p):
    return "-" if p is None else (f"{p:.3f}" if p >= 0.001 else "<0.001")


# ---------- sections ----------

def cell_rows(rows, lang, route, m) -> list[dict]:
    return [r for r in rows if (r["language"], r["route"], r["model"]) == (lang, route, m)]


def majority(rows, field) -> dict[str, bool]:
    return {s: sum(bool(r[field]) for r in runs) >= 2 for s, runs in by_scenario(rows, lambda r: 0)[0].items()}


def validity_table(rows) -> list[str]:
    out = ["## Validity per cell", "",
           "Runs: counts only, no interval (three runs of one scenario are not independent). Scenarios: valid when at least"
           " 2 of 3 runs are; 95 % Wilson interval with boundary modification (Brown et al. 2001) over scenarios.", "",
           "| language | route | model | runs | runs valid round 0 | runs valid final | mean repair rounds | scenarios |"
           " scenarios valid round 0 | CI | scenarios valid final | CI |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for lang in LANGS:
        for route in "AB":
            for m in MODELS:
                rs = cell_rows(rows, lang, route, m)
                n, x0, x = len(rs), sum(r["round0"] for r in rs), sum(r["ok"] for r in rs)
                m0, mf = majority(rs, "round0"), majority(rs, "ok")
                k, s0, sf = len(m0), sum(m0.values()), sum(mf.values())
                (lo0, hi0), (lo, hi) = wilson(s0, k), wilson(sf, k)
                out.append(f"| {lang} | {route} | {m} | {n} | {x0} ({x0/n:.2f}) | {x} ({x/n:.2f}) | {st.mean(r['repairs'] for r in rs):.2f} | "
                           f"{k} | {s0} ({s0/k:.2f}) | {lo0:.2f} to {hi0:.2f} | {sf} ({sf/k:.2f}) | {lo:.2f} to {hi:.2f} |")
    return out + [""]


def cumulative_table(rows) -> list[str]:
    out = ["## H2: share valid after k repair rounds (runs)", "",
           "| language | route | model | " + " | ".join(f"k={k}" for k in range(MAX_REPAIRS + 1)) + " |",
           "|---|---|---|" + "---|" * (MAX_REPAIRS + 1)]
    for lang in LANGS:
        for route in "AB":
            for m in MODELS:
                rs = [r for r in rows if (r["language"], r["route"], r["model"]) == (lang, route, m)]
                cells = [f"{sum(r['ok'] and r['repairs'] <= k for r in rs) / len(rs):.2f}" for k in range(MAX_REPAIRS + 1)]
                out.append(f"| {lang} | {route} | {m} | " + " | ".join(cells) + " |")
    return out + [""]


def mcnemar_table(rows, fields=(("round0", "round 0"), ("ok", "final")), title=None) -> list[str]:
    out = [f"## {title or 'H1: A against B, valid yes/no per scenario (at least 2 of 3 runs), McNemar'}", "",
           "b: only A valid, c: only B valid; concordant pairs do not enter (Fagerland et al. 2013). Holm over the six"
           " cells of one measure.", "",
           "| language | model | measure | scenarios | A valid | B valid | b | c | mid-p | asymptotic p | Holm mid-p |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for field, label in fields:
        cells = []
        for lang in LANGS:
            for m in MODELS:
                agg = {route: majority(cell_rows(rows, lang, route, m), field) for route in "AB"}
                scen = sorted(set(agg["A"]) & set(agg["B"]))
                b = sum(agg["A"][s] and not agg["B"][s] for s in scen)
                c = sum(agg["B"][s] and not agg["A"][s] for s in scen)
                cells.append((lang, m, len(scen), sum(agg["A"][s] for s in scen), sum(agg["B"][s] for s in scen), mcnemar(b, c)))
        for (lang, m, n, va, vb, t), hp in zip(cells, holm([c[-1]["mid_p"] for c in cells])):
            out.append(f"| {lang} | {m} | {label} | {n} | {va} | {vb} | {t['b']} | {t['c']} | {fp(t['mid_p'])} | {fp(t['asym_p'])} | {fp(hp)} |")
    return out + [""]


def paired(rows, lang, m, field, routes=("A", "B")) -> tuple[list[float], list[float], list[str]]:
    sel = {route: by_scenario([r for r in rows if (r["language"], r["route"], r["model"]) == (lang, route, m)],
                              lambda r: 0)[0] for route in routes}
    a_vals, b_vals, names = [], [], []
    for s in sorted(set(sel[routes[0]]) & set(sel[routes[1]])):
        a, b = scen_mean(sel[routes[0]][s], field), scen_mean(sel[routes[1]][s], field)
        if a is not None and b is not None:
            a_vals.append(a)
            b_vals.append(b)
            names.append(s)
    return a_vals, b_vals, names


def wilcoxon_table(rows, fields, title, note="") -> list[str]:
    out = [f"## {title}", ""] + ([note, ""] if note else []) + [
        "Holm over the six cells of one measure.", "",
        "| language | model | measure | scenarios | mean A | mean B | median B-A | B higher | A higher | T | exact p | Holm p |",
        "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for field in fields:
        cells = []
        for lang in LANGS:
            for m in MODELS:
                a, b, _ = paired(rows, lang, m, field)
                if a:
                    d = [y - x for x, y in zip(a, b)]
                    cells.append((lang, m, d, a, b, wilcoxon(d)))
        for (lang, m, d, a, b, t), hp in zip(cells, holm([c[-1]["p"] for c in cells])):
            out.append(f"| {lang} | {m} | {field} | {len(d)} | {fmt(st.mean(a))} | {fmt(st.mean(b))} | {fmt(st.median(d))} | "
                       f"{sum(x > 1e-12 for x in d)} | {sum(x < -1e-12 for x in d)} | {fmt(t['T'], 1)} | {fp(t['p'])} | {fp(hp)} |")
    return out + [""]


def cross_table(rows) -> list[str]:
    out = ["## Facts left out of recall: 4EM cross facts, rota facts marked expressible: false (mean over runs)", "",
           "Cross facts link sub-models, for which the 4EM package has no relation; the rota facts cannot be expressed in the language.", "",
           "| language | route | model | runs | recall without them | recall all facts | recall of these facts |", "|---|---|---|---|---|---|---|"]
    for lang in ("4em", "rota"):
        for route in "AB":
            for m in MODELS:
                rs = [r for r in cell_rows(rows, lang, route, m) if r.get("recall") is not None and r["recall_cross"] is not None]
                out.append(f"| {lang} | {route} | {m} | {len(rs)} | {fmt(st.mean(r['recall'] for r in rs))} | "
                           f"{fmt(st.mean(r['recall_all'] for r in rs))} | {fmt(st.mean(r['recall_cross'] for r in rs))} |")
    return out + [""]


def case_table(rows) -> list[str]:
    out = ["## 4EM by case: the Kolev scenarios are one case (MultiHeat) in three styles, each version contained in the next", "",
           "Scenarios of one case are not independent, so the tests above overstate the 4EM evidence; this table carries no test.", "",
           "| model | case | scenarios | round 0 valid, runs A | runs B | recall A | recall B | B-A |", "|---|---|---|---|---|---|---|---|"]
    for m in MODELS:
        a, b = cell_rows(rows, "4em", "A", m), cell_rows(rows, "4em", "B", m)
        for case in ("MultiHeat", "own01"):
            mine = lambda r: r["scenario"].startswith("k-") if case == "MultiHeat" else r["scenario"] == case
            ra, rb = [r for r in a if mine(r)], [r for r in b if mine(r)]
            ga, gb = by_scenario(ra, lambda r: 0)[0], by_scenario(rb, lambda r: 0)[0]
            va, vb = [st.mean(scen_mean(v, "recall") for v in g.values()) for g in (ga, gb)]
            out.append(f"| {m} | {case} | {len(ga)} | {sum(r['round0'] for r in ra)} of {len(ra)} | {sum(r['round0'] for r in rb)} of {len(rb)} | "
                       f"{fmt(va)} | {fmt(vb)} | {fmt(vb - va)} |")
    return out + [""]


def set_sensitivity(rows) -> list[str]:
    sets = (("all scenarios", lambda r: True), ("without stress (main)", lambda r: r["kind"] != "stress"),
            ("without stress and weakness", lambda r: r["kind"] not in ("stress", "weakness")))
    out = ["## Sensitivity: which scenarios count", "",
           "Stress scenarios are left out of the rates by design. Weakness scenarios count in the main rates; the last block leaves them out too.", "",
           "| scenarios | language | model | n | round 0 b / c (only A / only B valid) | mid-p | Recall A | Recall B | p (Wilcoxon) |",
           "|---|---|---|---|---|---|---|---|---|"]
    for name, keep in sets:
        for lang in LANGS:
            for m in MODELS:
                sel = [r for r in rows if keep(r)]
                maj = {route: majority(cell_rows(sel, lang, route, m), "round0") for route in "AB"}
                scen = sorted(set(maj["A"]) & set(maj["B"]))
                b, c = sum(maj["A"][x] and not maj["B"][x] for x in scen), sum(maj["B"][x] and not maj["A"][x] for x in scen)
                va, vb, _ = paired(sel, lang, m, "recall")
                t = wilcoxon([y - x for x, y in zip(va, vb)])
                out.append(f"| {name} | {lang} | {m} | {len(scen)} | {b} / {c} | {fp(mcnemar(b, c)['mid_p'])} | {fmt(st.mean(va))} | "
                           f"{fmt(st.mean(vb))} | {fp(t['p'])} |")
    return out + [""]


def difficulty_table(rows) -> list[str]:
    out = ["## H4: recall by difficulty (scenario means; descriptive)", "",
           "| language | model | difficulty | scenarios | recall A | recall B | B-A |", "|---|---|---|---|---|---|---|"]
    for lang in LANGS:
        for model in ("both",) + MODELS:
            for dif in ("easy", "medium", "hard"):
                per = {}
                for route in "AB":
                    sel = [r for r in rows if r["language"] == lang and r["route"] == route and r["difficulty"] == dif
                           and model in ("both", r["model"])]
                    per[route] = {s: scen_mean(v, "recall") for s, v in by_scenario(sel, lambda r: 0)[0].items()}
                scen = [s for s in per["A"] if per["A"][s] is not None and per["B"].get(s) is not None]
                if not scen:
                    continue
                a, b = st.mean(per["A"][s] for s in scen), st.mean(per["B"][s] for s in scen)
                out.append(f"| {lang} | {model} | {dif} | {len(scen)} | {fmt(a)} | {fmt(b)} | {fmt(b - a)} |")
    return out + [""]


def weakness_table(rows) -> list[str]:
    out = ["## H5: kept weaknesses (runs on scenarios with built-in weaknesses)", "",
           "Not kept means missing or shown corrected; the judge does not tell the two apart.", "",
           "| language | route | model | runs | share of weaknesses kept | runs with all kept |", "|---|---|---|---|---|---|"]
    for lang in LANGS:
        for route in "AB":
            for m in MODELS:
                rs = [r for r in rows if (r["language"], r["route"], r["model"]) == (lang, route, m) and r.get("weaknesses_kept") is not None]
                if rs:
                    out.append(f"| {lang} | {route} | {m} | {len(rs)} | {fmt(st.mean(r['weaknesses_kept'] for r in rs))} | "
                               f"{sum(r['weaknesses_kept'] == 1 for r in rs)} |")
    return out + [""]


def ablation_table(main_rows, abl_rows) -> list[str]:
    out = ["## Ablation: each left-out part against the full prompt (GLM, same 4 scenarios), Holm over the 3 comparisons", "",
           "With 4 paired scenarios the smallest two-sided exact p of the signed-rank test is 2/16 = 0.125, so no comparison"
           " can reach 0.05; the table is descriptive in effect. Valid runs per scenario as in the main matrix.", "",
           "| language | route | measure | left out | scenarios | mean full | mean ablated | median ablated - full | exact p | Holm p | valid runs |",
           "|---|---|---|---|---|---|---|---|---|---|---|"]
    for lang in ("bpmn", "4em"):
        scen = sorted({r["scenario"] for r in abl_rows if r["language"] == lang})
        for route in "AB":
            full = by_scenario([r for r in main_rows if (r["language"], r["route"], r["model"]) == (lang, route, "glm")
                                and r["scenario"] in scen], lambda r: 0)[0]
            for field in ("recall", "precision_judged", "weaknesses_kept"):
                lines, ps = [], []
                for part in ("noex", "nodesc", "nofid"):
                    cell = f"{lang}_{route}_glm_{part}"
                    abl = by_scenario([r for r in abl_rows if r["cell"] == cell], lambda r: 0)[0]
                    pairs = [(scen_mean(full[s], field), scen_mean(abl[s], field)) for s in scen if s in full and s in abl]
                    pairs = [(x, y) for x, y in pairs if x is not None and y is not None]
                    if not pairs:
                        continue
                    d = [y - x for x, y in pairs]
                    t = wilcoxon(d)
                    ps.append(t["p"])
                    valid = sum(r["ok"] for v in abl.values() for r in v)
                    lines.append([lang, route, field, part, len(pairs), fmt(st.mean(x for x, _ in pairs)),
                                  fmt(st.mean(y for _, y in pairs)), fmt(st.median(d)), fp(t["p"]), None, f"{valid}/12"])
                for line, hp in zip(lines, holm(ps)):
                    line[9] = fp(hp)
                    out.append("| " + " | ".join(str(x) for x in line) + " |")
    return out + [""]


CLASSES = [
    ("syntax", re.compile(r"not well-formed|no model found|malformed|missing 'VERSION|^line \d+|unexpected character|expected a name")),
    ("schema (XSD)", re.compile(r"^/bpmn:|IDREF")),
    ("unknown or misplaced construct", re.compile(r"\[relation-unknown\]|\[attr-unknown\]|\[class-placement\]|\[relation-placement\]|is not allowed in|is not part of this language package")),
    ("containment", re.compile(r"\[in-class\]|\[in-model\]|\[in-missing\]")),
    ("relation end", re.compile(r"\[end-class\]|\[end-model\]|, not a ")),
    ("duplicate identifier", re.compile(r"\[id-duplicate\]|used twice")),
    ("reference to nothing", re.compile(r"\[ref-missing\]|not declared|unknown instance")),
    ("required attribute missing", re.compile(r"\[attr-missing\]")),
    ("language rule", re.compile(r"\[rule\]")),
]


def classify(msg: str) -> str:
    for name, rx in CLASSES:
        if rx.search(msg):
            return name
    return "other"


def error_tables(rows, title) -> tuple[list[str], list[str]]:
    others = []
    out = [f"## Error classes, {title}: runs with at least one checker message of the class in any round", "",
           "Counted per run, not per message (one duplicated identifier scheme yields dozens of messages).", ""]
    names = [n for n, _ in CLASSES] + ["other"]
    out += ["| language | route | model | runs | runs with problems | " + " | ".join(names) + " |",
            "|---|---|---|---|---|" + "---|" * len(names)]
    for lang in LANGS:
        for route in "AB":
            for m in MODELS:
                rs = [r for r in rows if (r["language"], r["route"], r["model"]) == (lang, route, m)]
                if not rs:
                    continue
                per_class = Counter()
                with_problems = 0
                for r in rs:
                    found = {classify(p) for rnd in r["rounds"] for p in rnd["problems"]}
                    with_problems += bool(found)
                    per_class.update(found)
                    others += [p for rnd in r["rounds"] for p in rnd["problems"] if classify(p) == "other"]
                out.append(f"| {lang} | {route} | {m} | {len(rs)} | {with_problems} | " + " | ".join(str(per_class[n]) for n in names) + " |")
    return out + [""], others


def checked_like_a(package, reply: str) -> str:
    """Route B's JSON through what route A goes through: file, checker, reader, metamodel check. '' if it passes."""
    try:
        ir = json.loads(reply)
        if next(jsonschema.Draft202012Validator(ir_schema(package.metamodel)).iter_errors(ir), None):
            return "schema"
        ir = strip_nulls(ir)
        text = generate(package, ir)
        if check_wellformed(package, text):
            return "checker"
        back, problems = read_back(package, text)
        if problems or back is None:
            return "reader"
        if validate_ir(back, package.metamodel):
            return "metamodel"
        for kind in ("objects", "relations"):
            if sum(len(m.get(kind, [])) for m in back["models"]) < sum(len(m.get(kind, [])) for m in ir["models"]):
                return "elements lost"
        for m in ir["models"]:
            linked = {r[end] for r in m["relations"] for end in ("from", "to")}
            ids = {o["id"] for o in m["objects"]}
            if package.name == "4em" and any(o.get("in") in ids and o["id"] not in linked for o in m["objects"]):
                return "containment lost"
            if package.name == "4em" and len({o["attributes"].get("name") or o["id"] for o in m["objects"]}) < len(m["objects"]):
                return "duplicate name renamed"
        return ""
    except Exception as exc:
        return f"generator: {type(exc).__name__}"


def like_a_table(rows) -> list[str]:
    packages = {lang: load_package(Path("languages") / lang) for lang in LANGS}
    for r in rows:
        r["like_a"] = r["like_a_strict"] = r["no_in"] = r["round0"]
        if r["route"] == "B":
            first = r["rounds"][0]
            verdict = checked_like_a(packages[r["language"]], first["reply"])
            r["like_a"] = verdict in ("", "containment lost", "duplicate name renamed")
            r["like_a_strict"] = verdict == ""
            r["no_in"] = all(p.startswith("[in-") for p in first["problems"])
    out = ["## Sensitivity: route B's first answer under the check route A gets (exploratory, after the runs)", "",
           "The checks differ in both directions. Stricter on B: containment (the IR field 'in' is offered to every language, 4EM"
           " and rota have none) and identifier uniqueness, which the target files cannot break. More lenient on B: constrained"
           " JSON, normalised identifiers, renamed duplicate names. Round 0 is therefore no neutral measure of A against B."
           " 'without in-*' ignores containment messages; 'as A' generates the file from the first JSON and runs checker, reader"
           " and metamodel check; 'as A, nothing lost' also fails objects tied only by 'in' and names the generator had to rename.", "",
           "| language | model | runs | B valid round 0 | B without in-* | B as A | B as A, nothing lost | A valid round 0 |", "|---|---|---|---|---|---|---|---|"]
    for lang in LANGS:
        for m in MODELS:
            b, a = cell_rows(rows, lang, "B", m), cell_rows(rows, lang, "A", m)
            out.append(f"| {lang} | {m} | {len(b)} | {sum(r['round0'] for r in b)} | {sum(r['no_in'] for r in b)} | "
                       f"{sum(r['like_a'] for r in b)} | {sum(r['like_a_strict'] for r in b)} | {sum(r['round0'] for r in a)} |")
    out += [""]
    out += mcnemar_table(rows, (("no_in", "without in-*"), ("like_a", "as A"), ("like_a_strict", "as A, nothing lost")),
                         "Sensitivity: A against B in round 0 under these readings, McNemar")
    out += mcnemar_table(rows, (("checked0", "checks alone"),),
                         "Sensitivity: round 0 by the checks alone (the aborted run bpmn_A_glm/k05/1 passed them)")
    return out


def failures(rows) -> list[str]:
    out = ["## Runs not valid at the end", "", "| cell | scenario | rep | status | last problems |", "|---|---|---|---|---|"]
    for r in rows:
        if not r["ok"]:
            last = r["rounds"][-1]["problems"][:2] if r["rounds"] else []
            out.append(f"| {r['cell']} | {r['scenario']} | {r['rep']} | {r['status']} | {'; '.join(p[:90] for p in last)} |")
    return out + [""]


def ablation_validity(main_rows, abl_rows) -> list[str]:
    out = ["## Ablation: valid runs (GLM, 4 scenarios, 12 runs per cell)", "",
           "| language | route | full round 0 | full final | " + " | ".join(f"{x} round 0 | {x} final" for x in ("noex", "nodesc", "nofid")) + " |",
           "|---|---|---|---|---|---|---|---|---|---|"]
    for lang in ("bpmn", "4em"):
        scen = {r["scenario"] for r in abl_rows if r["language"] == lang}
        for route in "AB":
            full = [r for r in cell_rows(main_rows, lang, route, "glm") if r["scenario"] in scen]
            cells = [f"{sum(r['round0'] for r in full)} | {sum(r['ok'] for r in full)}"]
            for part in ("noex", "nodesc", "nofid"):
                rs = [r for r in abl_rows if r["cell"] == f"{lang}_{route}_glm_{part}"]
                cells.append(f"{sum(r['round0'] for r in rs)} | {sum(r['ok'] for r in rs)}")
            out.append(f"| {lang} | {route} | " + " | ".join(cells) + " |")
    return out + [""]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--main", type=Path, default=Path("eval/main.yaml"))
    ap.add_argument("--ablation", type=Path, default=Path("eval/ablation.yaml"))
    ap.add_argument("-o", "--out", type=Path, default=Path("eval/results/analysis.md"))
    args = ap.parse_args()
    main_rows, abl_rows = load_runs(args.main), load_runs(args.ablation)
    core = [r for r in main_rows if r["kind"] != "stress"]
    lines = ["# Analysis of the main runs and the ablation", "",
             f"Generated by `tools/analysis.py` from {len(main_rows)} main runs and {len(abl_rows)} ablation runs. Stress scenarios are"
             f" left out of every rate and test ({len(core)} runs stay). 4EM cross facts and inexpressible rota facts do not count in"
             " recall and precision; precision_judged is the main precision measure (covered / (covered + invented)).", "",
             "Scenarios of 4EM are not independent: ten of them are one case in several versions. p-values there are no evidence for"
             " twelve independent texts; see the table by case.", "",
             "Expectations checked below (H3, importability, is checked in `import_bpmn.md`):", ""] + [f"- {e}" for e in EXPECTATIONS] + [""]
    lines += validity_table(core) + cumulative_table(core) + mcnemar_table(core)
    lines += wilcoxon_table(core, ("recall", "precision_judged"), "H4: A against B, content per scenario (mean of valid runs), Wilcoxon signed-rank")
    lines += case_table(main_rows) + cross_table(core) + difficulty_table(core) + weakness_table(main_rows)
    both, stated = sum(r.get("both", 0) for r in core), sum(r.get("statements", 0) for r in core)
    lines += wilcoxon_table(core, ("precision_strict",), "Sensitivity: precision with contradictory statements counted as invented",
                            f"{both} of {stated} statements are marked covered and invented at once; the main measure counts them as covered.")
    lines += ["Contradictory statements per cell: " + "; ".join(f"{l} {r} {m}: {sum(x.get('both', 0) for x in cell_rows(core, l, r, m))}"
              for l in LANGS for m in MODELS for r in "AB"), ""]
    lines += wilcoxon_table(core, ("output", "seconds"), "H6: A against B, output tokens and seconds per run (scenario means of all runs)",
                            "Tokens compared within one LLM only (own tokenizers); all rounds of a run. Seconds include waiting for the provider.")
    lines += wilcoxon_table(core, ("output0",), "Sensitivity: output tokens of the first answer only")
    lines += like_a_table(core) + set_sensitivity(main_rows)
    lines += ablation_validity(main_rows, abl_rows) + ablation_table(main_rows, abl_rows)
    t1, o1 = error_tables(main_rows, "main runs (all scenarios)")
    t2, o2 = error_tables(abl_rows, "ablation")
    lines += t1 + t2 + failures(main_rows + abl_rows)
    if o1 + o2:
        lines += ["## Unclassified messages", ""] + [f"- {m[:160]}" for m in sorted(set(o1 + o2))[:30]] + [""]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(lines), encoding="utf-8", newline="\n")
    print(f"{args.out}: {len(lines)} lines")


if __name__ == "__main__":
    main()
