"""Generate calibration report."""

from __future__ import annotations

import json
from datetime import datetime, timezone

from calibrator.bias import (
    detect_position_bias,
    detect_self_preference,
    detect_verbosity_bias,
)
from calibrator.irr import cohens_kappa, interpret_kappa, percent_agreement
from calibrator.models import (
    BiasReport,
    CalibrationReport,
    EvalPair,
    IRRReport,
    SwapResult,
)
from calibrator.study_metrics import compute_study_metrics


def generate_report(
    swap_results: list[SwapResult],
    pairs: list[EvalPair],
    judge_model: str,
) -> CalibrationReport:
    """Assemble a full calibration report from swap results."""
    # Bias detection
    pos_bias = detect_position_bias(swap_results)
    verb_bias = detect_verbosity_bias(pairs, swap_results)
    self_pref = detect_self_preference(pairs, swap_results, judge_model)

    bias = BiasReport(
        position_bias_rate=pos_bias["rate"],
        position_bias_direction=pos_bias["direction"],
        verbosity_bias_correlation=verb_bias["correlation"],
        verbosity_bias_direction=verb_bias["direction"],
        self_preference_rate=self_pref["rate"] if self_pref else None,
    )

    # IRR
    kappa = cohens_kappa(swap_results)
    pct_agree = percent_agreement(swap_results)
    interp = interpret_kappa(kappa)

    irr = IRRReport(
        cohens_kappa=kappa,
        percent_agreement=pct_agree,
        n_pairs=len(swap_results),
        interpretation=interp,
    )

    # Grade
    grade = _compute_grade(kappa, pos_bias["rate"])
    study_metrics = compute_study_metrics(pairs, swap_results)

    # Summary
    summary = (
        f"Judge: {judge_model} | "
        f"Grade: {grade} | "
        f"Cohen's K: {kappa:.2f} ({interp}) | "
        f"Position bias: {pos_bias['rate']:.0%} ({pos_bias['direction']}) | "
        f"Verbosity bias: r={verb_bias['correlation']:.2f} ({verb_bias['direction']})"
    )

    return CalibrationReport(
        bias=bias,
        irr=irr,
        study_metrics=study_metrics,
        swap_results=swap_results,
        grade=grade,
        summary=summary,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )


def _compute_grade(kappa: float, position_bias_rate: float) -> str:
    """Compute overall grade based on kappa and position bias."""
    if kappa > 0.8 and position_bias_rate < 0.10:
        return "A"
    if kappa > 0.6 and position_bias_rate < 0.20:
        return "B"
    if kappa > 0.4 and position_bias_rate < 0.30:
        return "C"
    if kappa > 0.2:
        return "D"
    return "F"


def print_report(report: CalibrationReport) -> None:
    """Print a terminal-friendly summary of the report."""
    print()
    print("=" * 60)
    print("  LLM JUDGE CALIBRATION REPORT")
    print("=" * 60)
    print()
    print(f"  Overall Grade:  {report.grade}")
    print(f"  Timestamp:      {report.timestamp}")
    print()
    print("  --- Inter-Rater Reliability ---")
    print(f"  Cohen's Kappa:     {report.irr.cohens_kappa:.3f} ({report.irr.interpretation})")
    print(f"  Percent Agreement: {report.irr.percent_agreement:.1%}")
    print(f"  Pairs Evaluated:   {report.irr.n_pairs}")
    print()
    print("  --- Bias Detection ---")
    print(f"  Position Bias:     {report.bias.position_bias_rate:.1%} ({report.bias.position_bias_direction})")
    print(f"  Verbosity Bias:    r={report.bias.verbosity_bias_correlation:.3f} ({report.bias.verbosity_bias_direction})")
    if report.bias.self_preference_rate is not None:
        print(f"  Self-Preference:   {report.bias.self_preference_rate:.1%}")
    if report.study_metrics is not None:
        print()
        print("  --- Study Metrics ---")
        print(f"  First-Position Win: {report.study_metrics.first_position_win_rate:.1%}")
        print(f"  Order Flip Rate:    {report.study_metrics.order_flip_rate:.1%}")
        if report.study_metrics.verbosity_win_rate_on_ties is not None:
            print(
                "  Longer Wins on Ties: "
                f"{report.study_metrics.verbosity_win_rate_on_ties:.1%}"
            )
        if report.study_metrics.judge_human_agreement is not None:
            print(
                "  Judge/Human Agree:  "
                f"{report.study_metrics.judge_human_agreement:.1%}"
            )
    print()
    print(f"  Summary: {report.summary}")
    print("=" * 60)
    print()


def to_json(report: CalibrationReport) -> str:
    """Serialize report to JSON."""
    return json.dumps(report.model_dump(), indent=2)
