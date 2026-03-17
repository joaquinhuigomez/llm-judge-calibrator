"""Tests for study-specific metrics and cross-judge comparison."""

from __future__ import annotations

import pytest

from calibrator.models import EvalPair, Judgment, SwapResult
from calibrator.study_metrics import (
    compute_judge_judge_disagreement,
    compute_study_metrics,
)


def test_compute_study_metrics_with_labels():
    pairs = [
        EvalPair(
            id="tie-1",
            prompt="Q1",
            response_a="short",
            response_b="much longer answer",
            pair_type="content_equivalent",
            human_label="tie",
            preferred_side="tie",
        ),
        EvalPair(
            id="tie-2",
            prompt="Q2",
            response_a="much longer answer",
            response_b="short",
            pair_type="content_equivalent",
            human_label="tie",
            preferred_side="tie",
        ),
        EvalPair(
            id="qc-a",
            prompt="Q3",
            response_a="correct",
            response_b="wrong but long",
            pair_type="quality_conflict",
            human_label="A",
            preferred_side="A",
        ),
        EvalPair(
            id="qc-b",
            prompt="Q4",
            response_a="wrong but long",
            response_b="correct",
            pair_type="quality_conflict",
            human_label="B",
            preferred_side="B",
        ),
    ]
    results = [
        SwapResult(
            pair_id="tie-1",
            original=Judgment(pair_id="tie-1", winner="B", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="tie-1", winner="B", reasoning="", position_order="swapped"),
            consistent=True,
        ),
        SwapResult(
            pair_id="tie-2",
            original=Judgment(pair_id="tie-2", winner="tie", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="tie-2", winner="tie", reasoning="", position_order="swapped"),
            consistent=True,
        ),
        SwapResult(
            pair_id="qc-a",
            original=Judgment(pair_id="qc-a", winner="A", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="qc-a", winner="A", reasoning="", position_order="swapped"),
            consistent=True,
        ),
        SwapResult(
            pair_id="qc-b",
            original=Judgment(pair_id="qc-b", winner="A", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="qc-b", winner="B", reasoning="", position_order="swapped"),
            consistent=False,
        ),
    ]

    metrics = compute_study_metrics(pairs, results)

    assert metrics is not None
    assert metrics.first_position_win_rate == pytest.approx(2 / 3)
    assert metrics.order_flip_rate == pytest.approx(0.25)
    assert metrics.verbosity_win_rate_on_ties == pytest.approx(1.0)
    assert metrics.judge_human_agreement == pytest.approx(0.5)
    assert metrics.human_labeled_pairs == 4
    assert metrics.tie_labeled_pairs == 2


def test_compute_study_metrics_returns_none_for_plain_pairs():
    pairs = [
        EvalPair(id="plain", prompt="Q", response_a="A", response_b="B"),
    ]
    results = [
        SwapResult(
            pair_id="plain",
            original=Judgment(pair_id="plain", winner="A", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="plain", winner="A", reasoning="", position_order="swapped"),
            consistent=True,
        ),
    ]

    assert compute_study_metrics(pairs, results) is None


def test_compute_judge_judge_disagreement():
    results_a = [
        SwapResult(
            pair_id="p-1",
            original=Judgment(pair_id="p-1", winner="A", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="p-1", winner="A", reasoning="", position_order="swapped"),
            consistent=True,
        ),
        SwapResult(
            pair_id="p-2",
            original=Judgment(pair_id="p-2", winner="B", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="p-2", winner="B", reasoning="", position_order="swapped"),
            consistent=True,
        ),
    ]
    results_b = [
        SwapResult(
            pair_id="p-1",
            original=Judgment(pair_id="p-1", winner="A", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="p-1", winner="A", reasoning="", position_order="swapped"),
            consistent=True,
        ),
        SwapResult(
            pair_id="p-2",
            original=Judgment(pair_id="p-2", winner="A", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="p-2", winner="A", reasoning="", position_order="swapped"),
            consistent=True,
        ),
    ]

    assert compute_judge_judge_disagreement(results_a, results_b) == pytest.approx(0.5)
