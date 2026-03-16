"""Position-swap logic for detecting position bias."""

from __future__ import annotations

import asyncio
from typing import Awaitable, Callable

from calibrator.models import EvalPair, Judgment, SwapResult

JudgeFn = Callable[[EvalPair, bool], Awaitable[Judgment]]


async def evaluate_with_swap(pair: EvalPair, judge_fn: JudgeFn) -> SwapResult:
    """Evaluate a pair in both orderings and check consistency.

    Args:
        pair: The evaluation pair.
        judge_fn: Async callable(pair, swapped: bool) -> Judgment.

    Returns:
        SwapResult with original and swapped judgments and consistency flag.
    """
    original, swapped = await asyncio.gather(
        judge_fn(pair, False),
        judge_fn(pair, True),
    )

    consistent = original.winner == swapped.winner

    return SwapResult(
        pair_id=pair.id,
        original=original,
        swapped=swapped,
        consistent=consistent,
    )


async def evaluate_batch(
    pairs: list[EvalPair],
    judge_fn: JudgeFn,
    concurrency: int = 5,
) -> list[SwapResult]:
    """Evaluate a batch of pairs with concurrency control.

    Args:
        pairs: List of evaluation pairs.
        judge_fn: Async callable(pair, swapped: bool) -> Judgment.
        concurrency: Maximum concurrent evaluations.

    Returns:
        List of SwapResults in the same order as input pairs.
    """
    semaphore = asyncio.Semaphore(concurrency)

    async def _limited(pair: EvalPair) -> SwapResult:
        async with semaphore:
            return await evaluate_with_swap(pair, judge_fn)

    return await asyncio.gather(*[_limited(p) for p in pairs])
