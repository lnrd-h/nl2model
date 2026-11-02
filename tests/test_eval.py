import importlib.util
import json
from pathlib import Path

import pytest

from nl2model.batch import plan
from nl2model.checks import check_wellformed, read_back
from nl2model.generate import generate
from nl2model.judge import scores, verdict_problems
from nl2model.package import load_package
from nl2model.prompt import system_prompt
from nl2model.render import render
from nl2model.schema import with_nulls
from nl2model.run import RunResult, prompt_parts, write_protocol

LANGUAGES = Path(__file__).parents[1] / "languages"
FIDELITY = "Model exactly what the description says."


def example_ir(language, case):
    return json.loads((LANGUAGES / language / "examples" / case / "ir.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def em():
    return load_package(LANGUAGES / "4em")


@pytest.fixture(scope="module")
def bpmn():
    return load_package(LANGUAGES / "bpmn")


@pytest.mark.parametrize("language", ["bpmn", "4em"])
@pytest.mark.parametrize("route", ["A", "B"])
def test_each_flag_removes_its_part(language, route):
    pkg = load_package(LANGUAGES / language)
    full = system_prompt(pkg, route)
    description = next(c.description for c in pkg.metamodel.classes.values() if c.description)
    assert FIDELITY in full and description in full and pkg.examples[0].scenario in full

    no_fid = system_prompt(pkg, route, with_fidelity=False)
    no_desc = system_prompt(pkg, route, with_descriptions=False)
    no_ex = system_prompt(pkg, route, with_examples=False)
    assert len({full, no_fid, no_desc, no_ex}) == 4
    assert FIDELITY not in no_fid and description in no_fid
    assert description not in no_desc and FIDELITY in no_desc
    assert pkg.examples[0].scenario not in no_ex and description in no_ex


def test_protocol_records_prompt_parts(em, tmp_path):
    parts = prompt_parts(fidelity=True)
    folder = write_protocol(tmp_path, em, "m", {"provider": "x"}, "B", "s", "system", RunResult("failed"),
                            parts=parts, folder=tmp_path / "cell" / "1")
    protocol = json.loads((folder / "run.json").read_text(encoding="utf-8"))
    assert protocol["prompt_parts"] == {"examples": True, "descriptions": True, "fidelity": False}


def test_render_4em_example(em):
    ir = example_ir("4em", "fahrradwerkstatt")
    statements, text = render(ir, em.metamodel)
    assert len(statements) == sum(len(m["objects"]) + len(m["relations"]) for m in ir["models"])
    assert "Goal 'Mehr Stammkunden gewinnen' (priority: High)" in statements
    assert "GoalAnd #1" in text
    ids = {o["id"] for m in ir["models"] for o in m["objects"]} | {m["id"] for m in ir["models"]}
    assert not any(f"'{i}'" in text or f" {i} " in text for i in ids)


def test_render_bpmn_example(bpmn):
    ir = example_ir("bpmn", "bestellung")
    statements, text = render(ir, bpmn.metamodel)
    assert "Participant 'Onlineshop' (process: Process 'Bestellung bearbeiten')" in statements
    assert "Task 'Vorrat prüfen', inside Lane 'Vertrieb'" in statements
    assert any(s.startswith("MessageFlow: UserTask 'Ware bestellen' [in Process 'Bestellen'] -> ") for s in statements)
    assert "pool_shop" not in text and "p_shop" not in text


def test_render_is_the_same_after_reading_the_file_back(em):
    ir = example_ir("4em", "fahrradwerkstatt")
    back, problems = read_back(em, generate(em, ir))
    assert problems == []
    assert render(back, em.metamodel) == render(ir, em.metamodel)


FACTS = [{"id": "F1", "text": "a"}, {"id": "F2", "text": "b"}, {"id": "F3", "text": "c"}, {"id": "F4", "text": "d"}]
WEAK = [{"id": "W1", "text": "w"}, {"id": "W2", "text": "v"}]
VERDICT = {
    "facts": [{"id": "F1", "present": "yes", "statements": [1]}, {"id": "F2", "present": "partial", "statements": [2]},
              {"id": "F3", "present": "no", "statements": []}, {"id": "F4", "present": "yes", "statements": [2, 3]}],
    "statements": [{"n": 1, "covered_by": ["F1"], "invented": False}, {"n": 2, "covered_by": ["F2", "F4"], "invented": False},
                   {"n": 3, "covered_by": ["W1"], "invented": False}, {"n": 4, "covered_by": [], "invented": True},
                   {"n": 5, "covered_by": [], "invented": False}],
    "weaknesses": [{"id": "W1", "kept": True}, {"id": "W2", "kept": False}],
}


def test_scores():
    s = scores(FACTS, WEAK, 5, VERDICT)
    assert s["recall"] == 0.625  # (1 + 0.5 + 0 + 1) / 4
    assert s["precision"] == 0.6  # statements 1 to 3 covered
    assert s["statements_invented"] == 1 and s["statements_neutral"] == 1
    assert s["precision_judged"] == 0.75  # 3 covered of 4 judged
    assert s["weaknesses_kept"] == 0.5


def test_scores_count_missing_answers_as_absent():
    s = scores(FACTS, [], 2, {"facts": [{"id": "F1", "present": "yes", "statements": [1]}], "statements": [], "weaknesses": []})
    assert s["recall"] == 0.25 and s["precision"] == 0.0 and s["weaknesses_kept"] is None


def test_verdict_problems():
    ids, wids = [f["id"] for f in FACTS], [w["id"] for w in WEAK]
    assert verdict_problems(VERDICT, ids, wids, 5) == []
    broken = json.loads(json.dumps(VERDICT))
    broken["facts"] = broken["facts"][:3]
    broken["statements"].append({"n": 5, "covered_by": [], "invented": False})
    problems = verdict_problems(broken, ids, wids, 5)
    assert any("missing F4" in p for p in problems) and any("more than once 5" in p for p in problems)
    broken = json.loads(json.dumps(VERDICT))
    broken["facts"][0]["present"] = "maybe"
    assert verdict_problems(broken, ids, wids, 5)


def test_batch_plan(tmp_path):
    for sid in ("s1", "s2"):
        (tmp_path / "sc" / "4em" / sid).mkdir(parents=True)
        (tmp_path / "sc" / "4em" / sid / "scenario.md").write_text("x", encoding="utf-8")
    spec = {"runs": str(tmp_path / "out"), "scenarios": str(tmp_path / "sc"), "repetitions": 2, "cells": [
        {"language": "4em", "route": ["A", "B"], "model": "glm"},
        {"language": "4em", "route": "B", "model": "glm", "scenarios": ["s1"], "leave_out": ["fidelity", "no-examples"]},
    ]}
    planned = plan(spec)
    assert len(planned) == 2 * 2 * 2 + 2
    last = planned[-1]
    assert last.cell == "4em_B_glm_noex_nofid" and dict(last.parts) == {"examples": False, "descriptions": True, "fidelity": False}
    assert last.folder == tmp_path / "out" / "4em_B_glm_noex_nofid" / "s1" / "2"
    (planned[0].folder).mkdir(parents=True)
    (planned[0].folder / "run.json").write_text("{}", encoding="utf-8")
    assert [p.done for p in plan(spec)].count(True) == 1


def test_collect_4em_files(em, tmp_path):
    spec = importlib.util.spec_from_file_location("collect", LANGUAGES / "4em" / "collect.py")
    collect = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(collect)
    text = generate(em, example_ir("4em", "fahrradwerkstatt"))
    for rep in ("1", "2"):
        (tmp_path / "cell" / "s1" / rep).mkdir(parents=True)
        em.write_target(tmp_path / "cell" / "s1" / rep / "model.adl", text)
    out = tmp_path / "all.adl"
    assert collect.main([str(tmp_path / "cell"), "-o", str(out)]) == 0
    combined = out.read_text(encoding="cp1252")
    assert combined.count("VERSION <4.0>") == 1
    assert check_wellformed(em, combined) == []
    back, problems = read_back(em, combined)
    names = [m["name"] for m in back["models"]]
    assert problems == [] and len(names) == 2 * len(example_ir("4em", "fahrradwerkstatt")["models"])
    assert len(set(names)) == len(names) and all(n.endswith(("(s1-1)", "(s1-2)")) for n in names)


def test_batch_and_judge_with_fake_llm(tmp_path, monkeypatch):
    import re

    import yaml

    from nl2model import judge, run
    from nl2model.batch import execute, judge_all, write_summary
    from nl2model.llm import Reply

    ir = example_ir("4em", "fahrradwerkstatt")
    monkeypatch.setattr(run, "complete", lambda cfg, system, messages, schema: Reply(json.dumps(with_nulls(ir, schema)), {"input": 10, "output": 5}, 0.1, "stop"))

    def fake_judge(cfg, system, messages, schema):
        n = int(re.search(r"from 1 to (\d+)", messages[0]["content"]).group(1))
        verdict = {"facts": [{"id": "F1", "present": "yes", "statements": [1]}],
                   "statements": [{"n": i, "covered_by": ["F1"] if i == 1 else [], "invented": False} for i in range(1, n + 1)],
                   "weaknesses": []}
        return Reply(json.dumps(verdict), {"input": 100, "output": 50}, 0.1, "stop")

    monkeypatch.setattr(judge, "complete", fake_judge)
    scenario = tmp_path / "sc" / "4em" / "s1"
    scenario.mkdir(parents=True)
    (scenario / "scenario.md").write_text("x", encoding="utf-8")
    (scenario / "facts.yaml").write_text("facts:\n  - {id: F1, text: a goal}\n", encoding="utf-8")
    models = tmp_path / "models.yaml"
    models.write_text(yaml.safe_dump({"fake": {"provider": "fake"}, "judge": {"provider": "fake"}}), encoding="utf-8")
    spec = {"runs": str(tmp_path / "out"), "scenarios": str(tmp_path / "sc"), "repetitions": 1, "languages": str(LANGUAGES),
            "cells": [{"language": "4em", "route": "B", "model": "fake", "leave_out": ["fidelity"]}]}

    planned = plan(spec)
    assert execute(planned, models, log=lambda *_: None) == 0
    assert judge_all(planned, models, log=lambda *_: None) == 0
    protocol = json.loads((planned[0].folder / "run.json").read_text(encoding="utf-8"))
    assert protocol["prompt_parts"]["fidelity"] is False and protocol["eval"]["scenario"] == "s1"
    rows = write_summary(planned, tmp_path / "summary.csv").read_text(encoding="utf-8").splitlines()
    head, row = rows[0].split(","), dict(zip(rows[0].split(","), rows[1].split(",")))
    assert row["status"] == "ok" and row["wellformed_round0"] == "1" and row["recall"] == "1.0"
    assert "prompt" in head and row["prompt"] == "examples+descriptions"
