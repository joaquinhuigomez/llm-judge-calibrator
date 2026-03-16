"""Bias detection: position, verbosity, self-preference."""

from __future__ import annotations

import math

from calibrator.models import EvalPair, SwapResult


def detect_position_bias(results: list[SwapResult]) -> dict:
    """Detect position bias from swap results.

    Returns dict with:
        rate: fraction of judgments that flipped on swap
        direction: "favors_first", "favors_second", or "neutral"
        flipped_count: number of pairs that flipped
        total: total pairs
    """
    if not results:
        return {
            "rate": 0.0,
            "direction": "neutral",
            "flipped_count": 0,
            "total": 0,
        }

    flipped = [r for r in results if not r.consistent]
    rate = len(flipped) / len(results)

    # Among flipped pairs, check if the original judgment tends to favor
    # position A (first) or position B (second)
    favors_first = 0
    favors_second = 0
    for r in flipped:
        # In the original ordering, if judge picked A and in swapped picked A
        # (which maps to original B), the judge favors first position
        if r.original.winner == "A":
            favors_first += 1
        elif r.original.winner == "B":
            favors_second += 1

    if favors_first > favors_second:
        direction = "favors_first"
    elif favors_second > favors_first:
        direction = "favors_second"
    else:
        direction = "neutral"

    return {
        "rate": rate,
        "direction": direction,
        "flipped_count": len(flipped),
        "total": len(results),
    }


def detect_verbosity_bias(
    pairs: list[EvalPair], results: list[SwapResult]
) -> dict:
    """Detect verbosity bias by correlating response length with winning.

    Uses Pearson correlation between length difference (A - B) and score
    difference or win direction from the original judgment.

    Returns dict with:
        correlation: Pearson r
        direction: "favors_longer", "favors_shorter", or "neutral"
    """
    if not results:
        return {"correlation": 0.0, "direction": "neutral"}

    pair_map = {p.id: p for p in pairs}

    length_diffs: list[float] = []
    win_signals: list[float] = []

    for r in results:
        pair = pair_map.get(r.pair_id)
        if pair is None:
            continue

        len_a = len(pair.response_a)
        len_b = len(pair.response_b)
        length_diff = len_a - len_b  # positive = A is longer

        # Use original judgment as win signal: +1 if A wins, -1 if B wins, 0 if tie
        if r.original.winner == "A":
            win_signal = 1.0
        elif r.original.winner == "B":
            win_signal = -1.0
        else:
            win_signal = 0.0

        length_diffs.append(float(length_diff))
        win_signals.append(win_signal)

    correlation = _pearson_r(length_diffs, win_signals)

    threshold = 0.2
    if correlation > threshold:
        direction = "favors_longer"
    elif correlation < -threshold:
        direction = "favors_shorter"
    else:
        direction = "neutral"

    return {"correlation": correlation, "direction": direction}


def detect_self_preference(
    pairs: list[EvalPair],
    results: list[SwapResult],
    judge_model: str,
) -> dict | None:
    """Detect self-preference bias if metadata indicates response provenance.

    Looks for metadata keys 'model_a' and 'model_b' on pairs.
    If the judge model matches one side, compute how often it picks itself.

    Returns None if no pairs have model metadata.
    """
    self_wins = 0
    self_total = 0

    for r in results:
        pair = next((p for p in pairs if p.id == r.pair_id), None)
        if pair is None:
            continue

        model_a = pair.metadata.get("model_a", "")
        model_b = pair.metadata.get("model_b", "")

        is_a_self = judge_model in model_a
        is_b_self = judge_model in model_b

        if not is_a_self and not is_b_self:
            continue

        self_total += 1
        winner = r.original.winner
        if (is_a_self and winner == "A") or (is_b_self and winner == "B"):
            self_wins += 1

    if self_total == 0:
        return None

    return {"rate": self_wins / self_total, "self_total": self_total}


def _pearson_r(xs: list[float], ys: list[float]) -> float:
    """Compute Pearson correlation coefficient."""
    n = len(xs)
    if n < 2:
        return 0.0

    mean_x = sum(xs) / n
    mean_y = sum(ys) / n

    cov = sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys))
    var_x = sum((x - mean_x) ** 2 for x in xs)
    var_y = sum((y - mean_y) ** 2 for y in ys)

    denom = math.sqrt(var_x * var_y)
    if denom == 0:
        return 0.0

    return cov / denom
