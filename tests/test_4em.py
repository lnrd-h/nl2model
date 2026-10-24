import json
from pathlib import Path

from nl2model.acceptance import check_package
from nl2model.checks import check_wellformed, read_back
from nl2model.generate import generate
from nl2model.ir import validate_ir
from nl2model.package import load_package

PKG = Path(__file__).parents[1] / "languages" / "4em"


def test_package_checker_passes():
    report = check_package(PKG)
    assert report.passed, str(report)


def test_round_trip_keeps_classes_and_relations():
    pkg = load_package(PKG)
    ir = json.loads((PKG / "examples" / "fahrradwerkstatt" / "ir.json").read_text(encoding="utf-8"))
    back, problems = read_back(pkg, generate(pkg, ir))
    assert problems == []
    for original, read in zip(ir["models"], back["models"]):
        assert sorted(o["class"] for o in original["objects"]) == sorted(o["class"] for o in read["objects"])
        assert sorted(r["type"] for r in original["relations"]) == sorted(r["type"] for r in read["relations"])


def test_checker_rejects_wrong_type_line():
    pkg = load_package(PKG)
    text = pkg.examples[0].target.replace("TYPE <Goal Model>", "TYPE <Goals Model>")
    assert any("TYPE <Goals Model>" in p for p in check_wellformed(pkg, text))


def test_unknown_relation_label_is_reported():
    pkg = load_package(PKG)
    text = pkg.examples[0].target.replace('VALUE "Hinders"', 'VALUE "blocks"')
    ir, problems = read_back(pkg, text)
    assert problems == [] and any(i.code == "relation-unknown" for i in validate_ir(ir, pkg.metamodel))
