from pathlib import Path

import jsonschema

from nl2model.batch import plan
from nl2model.clarify import Clarification, clarification_prompt, clarification_schema, with_clarification
from nl2model.package import load_package

BPMN = Path(__file__).parents[1] / "languages" / "bpmn"


def test_assume_mode_has_no_questions():
    schema = clarification_schema("assume")
    assert list(schema["properties"]) == ["assumptions"]
    jsonschema.validate({"assumptions": [{"gap": "g", "assumption": "a"}]}, schema)
    assert "questions" not in clarification_prompt(load_package(BPMN), "assume").split("# Output")[1]


def test_message_keeps_scenario_and_adds_only_answered_questions():
    c = Clarification("ask", questions=[{"gap": "g1", "question": "Q1?"}, {"gap": "g2", "question": "Q2?"}],
                      assumptions=[{"gap": "g3", "assumption": "A3."}], answers={1: "Yes."})
    message = with_clarification("Scenario text.", c)
    assert message.startswith("Scenario text.\n")
    assert "Q2? Yes." in message and "Q1?" not in message and "A3." in message
    assert with_clarification("Scenario text.", Clarification("assume")) == "Scenario text."


def test_batch_cell_with_clarification_gets_own_name(tmp_path):
    (tmp_path / "bpmn" / "s1").mkdir(parents=True)
    (tmp_path / "bpmn" / "s1" / "scenario.md").write_text("x", encoding="utf-8")
    spec = {"scenarios": str(tmp_path), "runs": str(tmp_path / "runs"), "repetitions": 1,
            "cells": [{"language": "bpmn", "route": "A", "model": "glm"},
                      {"language": "bpmn", "route": "A", "model": "glm", "clarify": True}]}
    planned = plan(spec)
    assert [(p.cell, p.clarify) for p in planned] == [("bpmn_A_glm", False), ("bpmn_A_glm_clar", True)]
