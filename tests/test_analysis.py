"""Worked examples and tables from the cited papers for the functions in tools/analysis.py."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "tools"))
from analysis import _poisson_lambda, holm, mcnemar, wilcoxon, wilson  # noqa: E402


@pytest.mark.parametrize("x, expected", [(1, 0.051), (2, 0.355)])
def test_poisson_lambda_brown_2001(x, expected):
    assert _poisson_lambda(x, 0.05) == pytest.approx(expected, abs=5e-4)


def test_wilson_boundary():
    assert wilson(14, 14)[0] == pytest.approx(14 / (14 + 1.96**2), abs=1e-3)
    assert wilson(1, 12)[0] == pytest.approx(_poisson_lambda(1, 0.05) / 12)


def test_mcnemar_midp_fagerland_2013():
    assert mcnemar(6, 0)["mid_p"] == pytest.approx(1 / 64)
    assert mcnemar(1, 1)["mid_p"] == pytest.approx(0.75)  # eq. (6)
    assert mcnemar(0, 0)["mid_p"] is None


def test_wilcoxon_demsar_2006_table_2():
    d = [.005, -.008, .017, .033, .006, -.005, .007, 0, .063, 0, .022, .047, .009, .021]
    t = wilcoxon(d)
    assert t["n"] == 14 and t["T"] == 12 and t["p"] < 0.05


def test_wilcoxon_smallest_p():
    assert wilcoxon([1, 2, 3, 4])["p"] == 0.125
    assert wilcoxon([1, 2, 3, 4, 5, 6])["p"] == 2 / 64


def test_holm():
    assert holm([0.01, 0.04, 0.03]) == pytest.approx([0.03, 0.06, 0.06])
    assert holm([0.01, None]) == [pytest.approx(0.02), None]  # untested cells still count as comparisons
