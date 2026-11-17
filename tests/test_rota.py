import importlib.util
from pathlib import Path

import pytest

from nl2model.checks import read_back
from nl2model.generate import generate
from nl2model.package import load_package

ROOT = Path(__file__).parents[1]
_spec = importlib.util.spec_from_file_location("rota_checks", ROOT / "languages/rota/checks/rota.py")
rota = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rota)

BASE = """arrangement a "A" {
  member x "X"; member y "Y"; member z "Z";
  duty d "D" on monday;
  duty e "E";
  rotation r { duties d; order x, y, z; every 1 week starting 2027-01-04; }
  assign e to x;
  %s
}"""
cases = {
    "ok": "",
    "R1 non-ascii": "member ü \"U\";",
    "R2 upper": "member X2 \"U\";",
    "R2 empty string": 'member w "";',
    "R3 keyword as name": 'member order "O";',
    "R3 missing semicolon": 'member w "W"',
    "R4 duplicate": 'member d "Dup";',
    "R5 unknown member": "absence q from 2027-01-01 to 2027-01-02;",
    "R7 cover target member": "absence x from 2027-01-01 to 2027-01-02 { cover y by z; }",
    "R8 bad date": "absence x from 2027-02-29 to 2027-03-02;",
    "R9 backwards": "absence x from 2027-03-02 to 2027-03-01;",
    "R10 duplicate": "rotation r2 { duties f; order x, x; every 1 day starting 2027-01-01; } duty f \"F\";",
    "R10 one": "rotation r2 { duties f; order x; every 1 day starting 2027-01-01; } duty f \"F\";",
    "R11": 'duty g "G" on monday, monday; assign g to y;',
    "R12 none": 'duty g "G";',
    "R12 two": "assign d to y;",
    "R13 not in rotation": 'member w "W"; absence w from 2027-01-01 to 2027-01-02 { cover r by x; }',
    "R13 duty not fixed": "absence y from 2027-01-01 to 2027-01-02 { cover e by z; }",
    "R13 self": "absence x from 2027-01-01 to 2027-01-02 { cover r by x; }",
    "R14": "absence x from 2027-01-01 to 2027-01-02 { cover r by y; cover r by z; }",
    "R15 rotation": "absence x from 2027-01-04 to 2027-01-10 { cover r by y; } absence y from 2027-01-10 to 2027-01-12;",
    "R15 boundary ok": "absence x from 2027-01-04 to 2027-01-10 { cover r by y; } absence y from 2027-01-11 to 2027-01-12;",
    "R15 duty": "absence x from 2027-01-04 to 2027-01-10 { cover e by y; } absence y from 2027-01-10 to 2027-01-12;",
    "R16": "absence x from 2027-01-04 to 2027-01-10; absence x from 2027-01-10 to 2027-01-12;",
    "R17": "absence x from 2027-01-04 to 2027-01-10; absence y from 2027-01-04 to 2027-01-10; absence z from 2027-01-05 to 2027-01-06;",
    "month clamp": "rotation r2 { duties f; order y, z; every 1 month starting 2027-01-31; } duty f \"F\"; absence y from 2027-02-28 to 2027-03-30 { cover r2 by z; } absence z from 2027-03-31 to 2027-04-01;",
}

VALID = {"ok", "R15 boundary ok", "month clamp"}


@pytest.mark.parametrize("name", list(cases))
def test_rule_cases(name):
    problems = rota.check(BASE % cases[name])
    assert (not problems) == (name in VALID), problems


@pytest.mark.parametrize("ref", sorted((ROOT / "eval/scenarios/rota").glob("*/reference.rota")), ids=lambda p: p.parent.name)
def test_reference_round_trip(ref):
    pkg = load_package(ROOT / "languages/rota")
    ir, problems = read_back(pkg, ref.read_text(encoding="utf-8"))
    assert not problems
    assert read_back(pkg, generate(pkg, ir))[0] == ir


def test_route_b_repairs_a_date_only_the_parser_rejects(monkeypatch):
    import json

    from nl2model import run
    from nl2model.llm import Reply
    from nl2model.schema import with_nulls

    pkg = load_package(ROOT / "languages/rota")
    ir, _ = read_back(pkg, (ROOT / "eval/scenarios/rota/own02/reference.rota").read_text(encoding="utf-8"))
    good = json.dumps(ir)
    bad = good.replace("2027-02-01", "2027-02-29")
    assert bad != good
    replies = iter([bad, good])
    seen = []

    def fake(cfg, system, messages, schema):
        seen.append(messages[-1]["content"])
        return Reply(json.dumps(with_nulls(json.loads(next(replies)), schema)), {"input": 1, "output": 1}, 0.1, "stop")

    monkeypatch.setattr(run, "complete", fake)
    result, _ = run.run(pkg, "fake", {"provider": "fake"}, "x", "B")
    assert result.status == "ok" and len(result.rounds) == 2
    assert result.rounds[0].stage == "generated" and result.rounds[0].problems
    assert "Generated file:" in seen[1] and "2027-02-29" in seen[1]
