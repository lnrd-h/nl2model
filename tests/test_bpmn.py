import copy
import json
from pathlib import Path

import jsonschema
import pytest

from nl2model.acceptance import check_package
from nl2model.checks import check_wellformed
from nl2model.generate import generate
from nl2model.ir import validate_ir
from nl2model.package import load_package
from nl2model.schema import ir_schema, strip_nulls, with_nulls

BPMN = Path(__file__).parents[1] / "languages" / "bpmn"


@pytest.fixture(scope="module")
def pkg():
    return load_package(BPMN)


@pytest.fixture
def ir():
    return json.loads((BPMN / "examples" / "urlaubsantrag" / "ir.json").read_text(encoding="utf-8"))


def codes(ir, pkg):
    return {i.code for i in validate_ir(ir, pkg.metamodel)}


def test_package_checker_passes():
    report = check_package(BPMN)
    assert report.passed, str(report)


def test_example_matches_generated_schema(pkg, ir):
    schema = ir_schema(pkg.metamodel)
    filled = with_nulls(ir, schema)
    jsonschema.validate(filled, schema)
    assert strip_nulls(filled) == ir


def test_unknown_class(pkg, ir):
    ir["models"][0]["objects"][4]["class"] = "Activity2"
    assert "class-unknown" in codes(ir, pkg)


def test_abstract_class(pkg, ir):
    ir["models"][0]["objects"][4]["class"] = "Gateway"
    assert "class-abstract" in codes(ir, pkg)


def test_dangling_flow(pkg, ir):
    ir["models"][0]["relations"][0]["to"] = "missing"
    assert "ref-missing" in codes(ir, pkg)


def test_lane_cannot_contain_lane(pkg, ir):
    ir["models"][0]["objects"][1]["in"] = "l_ma"
    assert "in-class" in codes(ir, pkg)


def test_start_event_with_incoming_flow(pkg, ir):
    ir["models"][0]["relations"].append(
        {"id": "f9", "type": "SequenceFlow", "from": "pruefen", "to": "start", "attributes": {}}
    )
    assert "rule" in codes(ir, pkg)


def test_enum_value(pkg, ir):
    ir["models"][0]["objects"][3]["attributes"]["trigger"] = "signal"
    assert "attr-value" in codes(ir, pkg)


def test_sequence_flow_across_models(pkg, ir):
    other = copy.deepcopy(ir["models"][0])
    for o in other["objects"] + other["relations"]:
        o["id"] = "x_" + o["id"]
        for key in ("in", "from", "to"):
            if key in o:
                o[key] = "x_" + o[key]
    other["id"] = "p_other"
    other["relations"][0]["to"] = "antrag"
    ir["models"].append(other)
    assert "end-model" in codes(ir, pkg)


def test_collaboration_generates_valid_xml(pkg):
    ir = {
        "models": [
            {"id": "c", "type": "Collaboration", "name": "Bestellung", "objects": [
                {"id": "kunde", "class": "Participant", "attributes": {"name": "Kunde"}},
                {"id": "shop", "class": "Participant", "attributes": {"name": "Shop", "process": "p"}},
            ], "relations": [
                {"id": "m1", "type": "MessageFlow", "from": "kunde", "to": "s", "attributes": {"name": "Bestellung"}},
            ]},
            {"id": "p", "type": "Process", "name": "Bestellung bearbeiten", "objects": [
                {"id": "s", "class": "StartEvent", "attributes": {"trigger": "message"}},
                {"id": "t", "class": "Task", "attributes": {"name": "Ware versenden"}},
                {"id": "e", "class": "EndEvent", "attributes": {}},
            ], "relations": [
                {"id": "f1", "type": "SequenceFlow", "from": "s", "to": "t", "attributes": {}},
                {"id": "f2", "type": "SequenceFlow", "from": "t", "to": "e", "attributes": {}},
            ]},
        ]
    }
    assert validate_ir(ir, pkg.metamodel) == []
    assert check_wellformed(pkg, generate(pkg, ir)) == []
