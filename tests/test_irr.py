"""Tests for inter-rater reliability metrics."""

from __future__ import annotations

import pytest

from calibrator.irr import cohens_kappa, interpret_kappa, percent_agreement
from calibrator.models import Judgment, SwapResult


def _make_result(pair_id: str, winner_orig: str, winner_swap: str) -> SwapResult:
    return SwapResult(
        pair_id=pair_id,
        original=Judgment(pair_id=pair_id, winner=winner_orig, reasoning="", position_order="original"),
        swapped=Judgment(pair_id=pair_id, winner=winner_swap, reasoning="", position_order="swapped"),
        consistent=winner_orig == winner_swap,
    )


def test_perfect_agreement():
    results = [_make_result(f"p-{i}", "A", "A") for i in range(10)]
    k = cohens_kappa(results)
    assert k == pytest.approx(1.0)
    assert percent_agreement(results) == 1.0


def test_perfect_agreement_varied():
    """Perfect agreement with varied categories."""
    results = [
        _make_result("p-0", "A", "A"),
        _make_result("p-1", "B", "B"),
        _make_result("p-2", "tie", "tie"),
        _make_result("p-3", "A", "A"),
        _make_result("p-4", "B", "B"),
    ]
    k = cohens_kappa(results)
    assert k == pytest.approx(1.0)
    assert percent_agreement(results) == 1.0


def test_known_kappa_example():
    """Textbook example: 2 raters, known kappa.

    Rater1: A A A A B B B B tie tie
    Rater2: A A B B B B tie tie tie A

    Agreement matrix (R1 rows, R2 cols):
           A  B  tie
    A      2  2  0    = 4
    B      0  2  2    = 4
    tie    1  0  1    = 2
           3  4  3    = 10

    p_o = (2+2+1)/10 = 0.5
    p_e = (4*3 + 4*4 + 2*3) / 100 = (12+16+6)/100 = 0.34
    kappa = (0.5 - 0.34) / (1 - 0.34) = 0.16/0.66 = 0.2424...
    """
    results = [
        _make_result("p-0", "A", "A"),
        _make_result("p-1", "A", "A"),
        _make_result("p-2", "A", "B"),
        _make_result("p-3", "A", "B"),
        _make_result("p-4", "B", "B"),
        _make_result("p-5", "B", "B"),
        _make_result("p-6", "B", "tie"),
        _make_result("p-7", "B", "tie"),
        _make_result("p-8", "tie", "tie"),
        _make_result("p-9", "tie", "A"),
    ]
    k = cohens_kappa(results)
    assert k == pytest.approx(0.2424, abs=0.01)
    assert percent_agreement(results) == pytest.approx(0.5)


def test_zero_agreement():
    """Complete systematic disagreement."""
    results = [
        _make_result("p-0", "A", "B"),
        _make_result("p-1", "B", "A"),
        _make_result("p-2", "A", "B"),
        _make_result("p-3", "B", "A"),
    ]
    k = cohens_kappa(results)
    # Kappa should be negative (worse than chance)
    assert k < 0
    assert percent_agreement(results) == 0.0


def test_empty_results():
    assert cohens_kappa([]) == 0.0
    assert percent_agreement([]) == 0.0


def test_interpret_kappa():
    assert interpret_kappa(-0.1) == "poor"
    assert interpret_kappa(0.0) == "slight"
    assert interpret_kappa(0.15) == "slight"
    assert interpret_kappa(0.25) == "fair"
    assert interpret_kappa(0.45) == "moderate"
    assert interpret_kappa(0.65) == "substantial"
    assert interpret_kappa(0.85) == "almost_perfect"
    assert interpret_kappa(1.0) == "almost_perfect"
