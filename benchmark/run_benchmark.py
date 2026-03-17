"""Run calibration benchmark across multiple LLM judges.

Usage:
    python benchmark/run_benchmark.py

Produces benchmark/results/ with per-judge reports and a comparison summary.
"""

import asyncio
import json
import os
import sys
from pathlib import Path
from datetime import datetime, timezone

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from calibrator.runner import load_pairs, run_calibration
from calibrator.judge import judge_pair
from calibrator.swap import evaluate_batch
from calibrator.report import generate_report, print_report, to_json
from calibrator.bias import detect_position_bias, detect_verbosity_bias, detect_self_preference
from calibrator.irr import cohens_kappa, percent_agreement, interpret_kappa


JUDGES = [
    {"model": "gpt-4o", "label": "GPT-4o"},
    {"model": "gpt-4o-mini", "label": "GPT-4o-mini"},
    {"model": "claude-sonnet-4-20250514", "label": "Claude Sonnet 4"},
    {"model": "gpt-5.4-pro", "label": "GPT-5.4 Pro"},
    {"model": "gemini/gemini-2.5-flash", "label": "Gemini 2.5 Flash"},
    {"model": "gemini/gemini-2.5-pro", "label": "Gemini 2.5 Pro"},
]

INPUT_FILE = Path(__file__).parent / "eval_pairs.jsonl"
OUTPUT_DIR = Path(__file__).parent / "results"


async def run_single_judge(pairs, model, label):
    """Run calibration for a single judge model."""
    print(f"\n{'='*60}")
    print(f"  Running: {label} ({model})")
    print(f"  Pairs: {len(pairs)} × 2 calls = {len(pairs)*2} API calls")
    print(f"{'='*60}\n")

    async def judge_fn(pair, swapped):
        return await judge_pair(pair, model=model, swapped=swapped)

    swap_results = await evaluate_batch(pairs, judge_fn, concurrency=3)
    report = generate_report(swap_results, pairs, judge_model=model)

    print_report(report)

    return report, swap_results


async def main():
    OUTPUT_DIR.mkdir(exist_ok=True)

    pairs = load_pairs(str(INPUT_FILE))
    print(f"Loaded {len(pairs)} evaluation pairs")

    results = {}

    for judge in JUDGES:
        try:
            report, swap_results = await run_single_judge(
                pairs, judge["model"], judge["label"]
            )
            results[judge["label"]] = {
                "report": report,
                "swap_results": swap_results,
                "model": judge["model"],
            }

            # Save individual report
            output_path = OUTPUT_DIR / f"{judge['label'].lower().replace(' ', '_')}.json"
            output_path.write_text(to_json(report))
            print(f"Saved: {output_path}")

        except Exception as e:
            print(f"ERROR running {judge['label']}: {e}")
            import traceback
            traceback.print_exc()

    if len(results) < 2:
        print("\nNot enough judges completed. Exiting.")
        return

    # Generate comparison summary
    print(f"\n{'='*60}")
    print(f"  CROSS-MODEL COMPARISON")
    print(f"{'='*60}\n")

    comparison = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "pairs_evaluated": len(pairs),
        "judges": {}
    }

    header = f"{'Judge':<20} {'Grade':<6} {'κ':<8} {'Interpret':<16} {'Pos Bias':<10} {'Direction':<15} {'Verb Corr':<10}"
    print(header)
    print("-" * len(header))

    for label, data in results.items():
        r = data["report"]
        row = (
            f"{label:<20} "
            f"{r.grade:<6} "
            f"{r.irr.cohens_kappa:<8.3f} "
            f"{r.irr.interpretation:<16} "
            f"{r.bias.position_bias_rate*100:<10.1f}% "
            f"{r.bias.position_bias_direction:<15} "
            f"{r.bias.verbosity_bias_correlation:<10.3f}"
        )
        print(row)

        comparison["judges"][label] = {
            "model": data["model"],
            "grade": r.grade,
            "cohens_kappa": r.irr.cohens_kappa,
            "kappa_interpretation": r.irr.interpretation,
            "percent_agreement": r.irr.percent_agreement,
            "position_bias_rate": r.bias.position_bias_rate,
            "position_bias_direction": r.bias.position_bias_direction,
            "verbosity_bias_correlation": r.bias.verbosity_bias_correlation,
            "verbosity_bias_direction": r.bias.verbosity_bias_direction,
            "self_preference_rate": r.bias.self_preference_rate,
        }

    # Cross-judge agreement: pairwise comparison across all judges
    print(f"\n--- Cross-Judge Agreement ---")
    judge_labels = list(results.keys())
    comparison["cross_judge"] = {}

    for i in range(len(judge_labels)):
        for j in range(i + 1, len(judge_labels)):
            l1, l2 = judge_labels[i], judge_labels[j]
            r1_list = results[l1]["swap_results"]
            r2_list = results[l2]["swap_results"]

            agree = 0
            disagree_pairs = []
            for r1, r2 in zip(r1_list, r2_list):
                if r1.original.winner == r2.original.winner:
                    agree += 1
                else:
                    disagree_pairs.append({
                        "pair_id": r1.pair_id,
                        f"{l1}_says": r1.original.winner,
                        f"{l2}_says": r2.original.winner,
                    })

            cross_agreement = agree / len(pairs) if pairs else 0
            print(f"  {l1} vs {l2}: {cross_agreement*100:.1f}% agreement ({agree}/{len(pairs)})")
            if disagree_pairs:
                for d in disagree_pairs:
                    print(f"    {d['pair_id']}: {l1}={d[f'{l1}_says']}, {l2}={d[f'{l2}_says']}")

            comparison["cross_judge"][f"{l1}_vs_{l2}"] = {
                "agreement": cross_agreement,
                "disagreements": disagree_pairs,
            }

    # Per-pair detail: which pairs cause the most trouble?
    print(f"\n--- Position-Swap Inconsistencies (per pair) ---")
    for label, data in results.items():
        flipped = [r for r in data["swap_results"] if not r.consistent]
        if flipped:
            print(f"\n  {label} flipped on:")
            for r in flipped:
                print(f"    {r.pair_id}: original={r.original.winner} → swapped={r.swapped.winner}")
        else:
            print(f"\n  {label}: no position flips (100% consistent)")

    # Save comparison
    comp_path = OUTPUT_DIR / "comparison.json"
    comp_path.write_text(json.dumps(comparison, indent=2, default=str))
    print(f"\nComparison saved: {comp_path}")

    # Key findings for Twitter
    print(f"\n{'='*60}")
    print(f"  KEY FINDINGS (for publishing)")
    print(f"{'='*60}")

    for label, data in results.items():
        r = data["report"]
        print(f"\n  {label}:")
        print(f"    Position bias: {r.bias.position_bias_rate*100:.0f}% of judgments flip when order is swapped")
        print(f"    Reliability (Cohen's κ): {r.irr.cohens_kappa:.2f} ({r.irr.interpretation})")
        print(f"    Verbosity bias: r={r.bias.verbosity_bias_correlation:.2f} ({r.bias.verbosity_bias_direction})")
        print(f"    Grade: {r.grade}")
        if r.bias.self_preference_rate is not None:
            print(f"    Self-preference: {r.bias.self_preference_rate*100:.0f}%")

    print(f"\n  Cross-model agreement: {cross_agreement*100:.0f}%")
    print(f"  Total API calls: {len(pairs) * 2 * len(results)} ({len(pairs)} pairs × 2 swaps × {len(results)} judges)")


if __name__ == "__main__":
    asyncio.run(main())
