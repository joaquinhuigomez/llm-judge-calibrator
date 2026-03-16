"""Shared fixtures for tests."""

from __future__ import annotations

import pytest

from calibrator.models import EvalPair, Judgment, SwapResult


@pytest.fixture
def sample_pairs() -> list[EvalPair]:
    """Return a small set of eval pairs for testing."""
    return [
        EvalPair(
            id=f"pair-{i}",
            prompt=f"Test prompt {i}",
            response_a=f"Response A for pair {i}" + (" extra words" * (i % 3)),
            response_b=f"Response B for pair {i}" + (" more content" * ((i + 1) % 3)),
        )
        for i in range(10)
    ]


@pytest.fixture
def consistent_swap_results() -> list[SwapResult]:
    """All pairs agree: original and swapped both pick A."""
    results = []
    for i in range(10):
        pid = f"pair-{i}"
        results.append(
            SwapResult(
                pair_id=pid,
                original=Judgment(pair_id=pid, winner="A", reasoning="", position_order="original"),
                swapped=Judgment(pair_id=pid, winner="A", reasoning="", position_order="swapped"),
                consistent=True,
            )
        )
    return results


@pytest.fixture
def inconsistent_swap_results() -> list[SwapResult]:
    """All pairs disagree: original picks A, swapped picks B."""
    results = []
    for i in range(10):
        pid = f"pair-{i}"
        results.append(
            SwapResult(
                pair_id=pid,
                original=Judgment(pair_id=pid, winner="A", reasoning="", position_order="original"),
                swapped=Judgment(pair_id=pid, winner="B", reasoning="", position_order="swapped"),
                consistent=False,
            )
        )
    return results


@pytest.fixture
def mixed_swap_results() -> list[SwapResult]:
    """8 consistent, 2 inconsistent (pair-3 and pair-7 flip)."""
    results = []
    flip_indices = {3, 7}
    for i in range(10):
        pid = f"pair-{i}"
        if i in flip_indices:
            results.append(
                SwapResult(
                    pair_id=pid,
                    original=Judgment(pair_id=pid, winner="A", reasoning="", position_order="original"),
                    swapped=Judgment(pair_id=pid, winner="B", reasoning="", position_order="swapped"),
                    consistent=False,
                )
            )
        else:
            results.append(
                SwapResult(
                    pair_id=pid,
                    original=Judgment(pair_id=pid, winner="A", reasoning="", position_order="original"),
                    swapped=Judgment(pair_id=pid, winner="A", reasoning="", position_order="swapped"),
                    consistent=True,
                )
            )
    return results
