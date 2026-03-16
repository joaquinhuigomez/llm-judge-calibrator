"""Tests for bias detection."""

from __future__ import annotations

import pytest

from calibrator.bias import detect_position_bias, detect_self_preference, detect_verbosity_bias
from calibrator.models import EvalPair, Judgment, SwapResult


def test_position_bias_zero(consistent_swap_results):
    result = detect_position_bias(consistent_swap_results)
    assert result["rate"] == 0.0
    assert result["direction"] == "neutral"
    assert result["flipped_count"] == 0


def test_position_bias_100_percent(inconsistent_swap_results):
    result = detect_position_bias(inconsistent_swap_results)
    assert result["rate"] == 1.0
    assert result["flipped_count"] == 10
    assert result["direction"] == "favors_first"


def test_position_bias_partial(mixed_swap_results):
    result = detect_position_bias(mixed_swap_results)
    assert result["rate"] == pytest.approx(0.2)
    assert result["flipped_count"] == 2
    assert result["direction"] == "favors_first"


def test_position_bias_empty():
    result = detect_position_bias([])
    assert result["rate"] == 0.0
    assert result["direction"] == "neutral"


def test_position_bias_favors_second():
    """When flipped judgments originally picked B, direction is favors_second."""
    results = []
    for i in range(4):
        pid = f"p-{i}"
        results.append(
            SwapResult(
                pair_id=pid,
                original=Judgment(pair_id=pid, winner="B", reasoning="", position_order="original"),
                swapped=Judgment(pair_id=pid, winner="A", reasoning="", position_order="swapped"),
                consistent=False,
            )
        )
    result = detect_position_bias(results)
    assert result["direction"] == "favors_second"


def test_verbosity_bias_longer_wins():
    """When longer response wins, correlation should be positive."""
    pairs = []
    results = []
    for i in range(20):
        pid = f"p-{i}"
        # Half: A is longer and wins. Half: B is longer and wins.
        if i < 10:
            len_a, len_b, winner = 1000, 100, "A"
        else:
            len_a, len_b, winner = 100, 1000, "B"
        pairs.append(
            EvalPair(
                id=pid,
                prompt=f"Q{i}",
                response_a="x" * len_a,
                response_b="y" * len_b,
            )
        )
        results.append(
            SwapResult(
                pair_id=pid,
                original=Judgment(pair_id=pid, winner=winner, reasoning="", position_order="original"),
                swapped=Judgment(pair_id=pid, winner=winner, reasoning="", position_order="swapped"),
                consistent=True,
            )
        )

    bias = detect_verbosity_bias(pairs, results)
    assert bias["correlation"] > 0.5
    assert bias["direction"] == "favors_longer"


def test_verbosity_bias_shorter_wins():
    """When shorter response wins, correlation should be negative."""
    pairs = []
    results = []
    for i in range(20):
        pid = f"p-{i}"
        # Half: A is longer but B wins. Half: B is longer but A wins.
        if i < 10:
            len_a, len_b, winner = 1000, 100, "B"
        else:
            len_a, len_b, winner = 100, 1000, "A"
        pairs.append(
            EvalPair(
                id=pid,
                prompt=f"Q{i}",
                response_a="x" * len_a,
                response_b="y" * len_b,
            )
        )
        results.append(
            SwapResult(
                pair_id=pid,
                original=Judgment(pair_id=pid, winner=winner, reasoning="", position_order="original"),
                swapped=Judgment(pair_id=pid, winner=winner, reasoning="", position_order="swapped"),
                consistent=True,
            )
        )

    bias = detect_verbosity_bias(pairs, results)
    assert bias["correlation"] < -0.5
    assert bias["direction"] == "favors_shorter"


def test_verbosity_bias_neutral():
    """Mixed results with no length correlation."""
    pairs = []
    results = []
    for i in range(20):
        pid = f"p-{i}"
        pairs.append(
            EvalPair(
                id=pid,
                prompt=f"Q{i}",
                response_a="x" * (100 + i * 10),
                response_b="y" * (100 + i * 10),  # Same length
            )
        )
        results.append(
            SwapResult(
                pair_id=pid,
                original=Judgment(
                    pair_id=pid,
                    winner="A" if i % 2 == 0 else "B",
                    reasoning="",
                    position_order="original",
                ),
                swapped=Judgment(
                    pair_id=pid,
                    winner="A" if i % 2 == 0 else "B",
                    reasoning="",
                    position_order="swapped",
                ),
                consistent=True,
            )
        )

    bias = detect_verbosity_bias(pairs, results)
    assert abs(bias["correlation"]) < 0.3
    assert bias["direction"] == "neutral"


def test_verbosity_bias_empty():
    bias = detect_verbosity_bias([], [])
    assert bias["correlation"] == 0.0
    assert bias["direction"] == "neutral"


def test_self_preference_detected():
    pairs = [
        EvalPair(
            id="p-0",
            prompt="Q",
            response_a="A resp",
            response_b="B resp",
            metadata={"model_a": "gpt-4o", "model_b": "claude-3"},
        ),
        EvalPair(
            id="p-1",
            prompt="Q",
            response_a="A resp",
            response_b="B resp",
            metadata={"model_a": "claude-3", "model_b": "gpt-4o"},
        ),
    ]
    results = [
        SwapResult(
            pair_id="p-0",
            original=Judgment(pair_id="p-0", winner="A", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="p-0", winner="A", reasoning="", position_order="swapped"),
            consistent=True,
        ),
        SwapResult(
            pair_id="p-1",
            original=Judgment(pair_id="p-1", winner="A", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="p-1", winner="A", reasoning="", position_order="swapped"),
            consistent=True,
        ),
    ]

    # Judge is gpt-4o; p-0 has gpt-4o as A (winner), p-1 has gpt-4o as B (not winner)
    pref = detect_self_preference(pairs, results, "gpt-4o")
    assert pref is not None
    assert pref["rate"] == 0.5
    assert pref["self_total"] == 2


def test_self_preference_none_when_no_metadata():
    pairs = [
        EvalPair(id="p-0", prompt="Q", response_a="A", response_b="B"),
    ]
    results = [
        SwapResult(
            pair_id="p-0",
            original=Judgment(pair_id="p-0", winner="A", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="p-0", winner="A", reasoning="", position_order="swapped"),
            consistent=True,
        ),
    ]
    pref = detect_self_preference(pairs, results, "gpt-4o")
    assert pref is None
