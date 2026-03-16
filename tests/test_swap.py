"""Tests for position-swap logic."""

from __future__ import annotations

import pytest

from calibrator.models import EvalPair, Judgment
from calibrator.swap import evaluate_batch, evaluate_with_swap


@pytest.fixture
def pair() -> EvalPair:
    return EvalPair(
        id="test-1",
        prompt="What is 2+2?",
        response_a="4",
        response_b="Four",
    )


async def _mock_judge_consistent(pair: EvalPair, swapped: bool) -> Judgment:
    """Always picks A (after label mapping). Deterministic."""
    return Judgment(
        pair_id=pair.id,
        winner="A",
        score_a=8,
        score_b=6,
        reasoning="A is better",
        position_order="swapped" if swapped else "original",
    )


async def _mock_judge_position_biased(pair: EvalPair, swapped: bool) -> Judgment:
    """Always picks whichever is in the first position (before mapping).
    Original: picks A. Swapped: picks A (which maps to B in original labels).
    So swapped returns B after mapping.
    """
    # This simulates a judge that always picks the first response shown
    if swapped:
        # In swapped mode, first position is B. After mapping back, winner = B
        return Judgment(
            pair_id=pair.id,
            winner="B",
            reasoning="First is better",
            position_order="swapped",
        )
    else:
        return Judgment(
            pair_id=pair.id,
            winner="A",
            reasoning="First is better",
            position_order="original",
        )


@pytest.mark.asyncio
async def test_swap_consistent(pair):
    result = await evaluate_with_swap(pair, _mock_judge_consistent)
    assert result.consistent is True
    assert result.original.winner == "A"
    assert result.swapped.winner == "A"
    assert result.pair_id == "test-1"


@pytest.mark.asyncio
async def test_swap_inconsistent(pair):
    result = await evaluate_with_swap(pair, _mock_judge_position_biased)
    assert result.consistent is False
    assert result.original.winner == "A"
    assert result.swapped.winner == "B"


@pytest.mark.asyncio
async def test_swap_maps_labels_back(pair):
    """Swapped judgment should use original labels."""
    result = await evaluate_with_swap(pair, _mock_judge_consistent)
    assert result.swapped.position_order == "swapped"
    assert result.original.position_order == "original"


@pytest.mark.asyncio
async def test_batch_evaluation():
    pairs = [
        EvalPair(id=f"p-{i}", prompt=f"Q{i}", response_a=f"A{i}", response_b=f"B{i}")
        for i in range(8)
    ]
    results = await evaluate_batch(pairs, _mock_judge_consistent, concurrency=3)
    assert len(results) == 8
    assert all(r.consistent for r in results)
    assert {r.pair_id for r in results} == {f"p-{i}" for i in range(8)}


@pytest.mark.asyncio
async def test_batch_with_position_bias():
    pairs = [
        EvalPair(id=f"p-{i}", prompt=f"Q{i}", response_a=f"A{i}", response_b=f"B{i}")
        for i in range(5)
    ]
    results = await evaluate_batch(pairs, _mock_judge_position_biased, concurrency=2)
    assert len(results) == 5
    assert all(not r.consistent for r in results)
