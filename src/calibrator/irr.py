"""Inter-rater reliability: Cohen's Kappa, percent agreement."""

from __future__ import annotations

from calibrator.models import SwapResult

CATEGORIES = ("A", "B", "tie")


def cohens_kappa(results: list[SwapResult]) -> float:
    """Compute Cohen's Kappa treating original and swapped as two raters.

    K = (p_o - p_e) / (1 - p_e)
    where p_o = observed agreement, p_e = expected agreement by chance.
    """
    if not results:
        return 0.0

    n = len(results)

    # Count agreements
    agree = sum(1 for r in results if r.original.winner == r.swapped.winner)
    p_o = agree / n

    # Count marginals for each rater
    rater1_counts = {c: 0 for c in CATEGORIES}
    rater2_counts = {c: 0 for c in CATEGORIES}

    for r in results:
        rater1_counts[r.original.winner] += 1
        rater2_counts[r.swapped.winner] += 1

    # Expected agreement by chance
    p_e = sum(
        (rater1_counts[c] / n) * (rater2_counts[c] / n) for c in CATEGORIES
    )

    if p_e == 1.0:
        return 1.0

    return (p_o - p_e) / (1 - p_e)


def percent_agreement(results: list[SwapResult]) -> float:
    """Compute simple percent agreement between original and swapped judgments."""
    if not results:
        return 0.0

    agree = sum(1 for r in results if r.original.winner == r.swapped.winner)
    return agree / len(results)


def interpret_kappa(kappa: float) -> str:
    """Interpret Cohen's Kappa using the Landis & Koch scale.

    < 0.00: poor
    0.00 - 0.20: slight
    0.21 - 0.40: fair
    0.41 - 0.60: moderate
    0.61 - 0.80: substantial
    0.81 - 1.00: almost_perfect
    """
    if kappa < 0.0:
        return "poor"
    if kappa <= 0.20:
        return "slight"
    if kappa <= 0.40:
        return "fair"
    if kappa <= 0.60:
        return "moderate"
    if kappa <= 0.80:
        return "substantial"
    return "almost_perfect"
