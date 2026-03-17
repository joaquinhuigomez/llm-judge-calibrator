"""Run calibration for new judges only, merge with existing results.

Usage:
    python benchmark/run_new_judges.py
"""

import asyncio
import json
import sys
from pathlib import Path
from datetime import datetime, timezone

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from calibrator.runner import load_pairs
from calibrator.judge import judge_pair
from calibrator.swap import evaluate_batch
from calibrator.report import generate_report, print_report, to_json

INPUT_FILE = Path(__file__).parent / "eval_pairs.jsonl"
OUTPUT_DIR = Path(__file__).parent / "results"

# Only run new judges
NEW_JUDGES = [
    {"model": "gemini/gemini-2.5-flash", "label": "Gemini 2.5 Flash"},
]


async def run_single_judge(pairs, model, label):
    print(f"\n{'='*60}")
    print(f"  Running: {label} ({model})")
    print(f"  Pairs: {len(pairs)} x 2 calls = {len(pairs)*2} API calls")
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

    # Load existing comparison
    comp_path = OUTPUT_DIR / "comparison.json"
    if comp_path.exists():
        existing = json.loads(comp_path.read_text())
        print(f"Loaded existing comparison with {len(existing.get('judges', {}))} judges")
    else:
        existing = {"judges": {}, "cross_judge": {}}

    # Load existing swap results for cross-judge comparison
    existing_results = {}
    for label, judge_data in existing.get("judges", {}).items():
        report_path = OUTPUT_DIR / f"{label.lower().replace(' ', '_')}.json"
        if report_path.exists():
            report_json = json.loads(report_path.read_text())
            # We need the swap_results for cross-judge comparison
            if "swap_results" in report_json:
                from calibrator.models import SwapResult, Judgment
                swap_results = []
                for sr in report_json["swap_results"]:
                    swap_results.append(SwapResult(
                        pair_id=sr["pair_id"],
                        original=Judgment(**sr["original"]),
                        swapped=Judgment(**sr["swapped"]),
                        consistent=sr["consistent"],
                    ))
                existing_results[label] = {
                    "swap_results": swap_results,
                    "model": judge_data["model"],
                }

    new_results = {}
    for judge in NEW_JUDGES:
        try:
            report, swap_results = await run_single_judge(
                pairs, judge["model"], judge["label"]
            )
            new_results[judge["label"]] = {
                "report": report,
                "swap_results": swap_results,
                "model": judge["model"],
            }
            output_path = OUTPUT_DIR / f"{judge['label'].lower().replace(' ', '_').replace('.', '')}.json"
            output_path.write_text(to_json(report))
            print(f"Saved: {output_path}")
        except Exception as e:
            print(f"ERROR running {judge['label']}: {e}")
            import traceback
            traceback.print_exc()

    if not new_results:
        print("No new judges completed.")
        return

    # Merge all results for cross-judge comparison
    all_results = {}
    for label, data in existing_results.items():
        all_results[label] = data
    for label, data in new_results.items():
        all_results[label] = {
            "swap_results": data["swap_results"],
            "model": data["model"],
        }

    # Update comparison
    comparison = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "pairs_evaluated": len(pairs),
        "judges": {},
        "cross_judge": {},
    }

    # Add all judge stats
    for label, data in new_results.items():
        r = data["report"]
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

    # Merge existing judge stats
    for label, judge_data in existing.get("judges", {}).items():
        comparison["judges"][label] = judge_data

    # Pairwise cross-judge agreement for ALL judges
    print(f"\n{'='*60}")
    print(f"  CROSS-MODEL COMPARISON (ALL {len(all_results)} JUDGES)")
    print(f"{'='*60}\n")

    header = f"{'Judge':<20} {'Grade':<6} {'Pos Bias':<12} {'Direction':<15}"
    print(header)
    print("-" * len(header))
    for label, judge_data in comparison["judges"].items():
        print(f"{label:<20} {judge_data['grade']:<6} {judge_data['position_bias_rate']*100:<12.1f}% {judge_data['position_bias_direction']:<15}")

    print(f"\n--- Cross-Judge Agreement ---")
    judge_labels = list(all_results.keys())
    for i in range(len(judge_labels)):
        for j in range(i + 1, len(judge_labels)):
            l1, l2 = judge_labels[i], judge_labels[j]
            r1_list = all_results[l1]["swap_results"]
            r2_list = all_results[l2]["swap_results"]
            agree = sum(1 for r1, r2 in zip(r1_list, r2_list) if r1.original.winner == r2.original.winner)
            cross = agree / len(pairs)
            print(f"  {l1} vs {l2}: {cross*100:.1f}% ({agree}/{len(pairs)})")
            comparison["cross_judge"][f"{l1}_vs_{l2}"] = {"agreement": cross}

    # Merge existing cross-judge data
    for key, val in existing.get("cross_judge", {}).items():
        if key not in comparison["cross_judge"]:
            comparison["cross_judge"][key] = val

    # Per-pair flips for new judges
    print(f"\n--- Position-Swap Inconsistencies (new judges) ---")
    for label, data in new_results.items():
        flipped = [r for r in data["swap_results"] if not r.consistent]
        if flipped:
            print(f"\n  {label} flipped on:")
            for r in flipped:
                print(f"    {r.pair_id}: original={r.original.winner} -> swapped={r.swapped.winner}")
        else:
            print(f"\n  {label}: no position flips (100% consistent)")

    comp_path.write_text(json.dumps(comparison, indent=2, default=str))
    print(f"\nComparison saved: {comp_path}")

    # Cost summary
    total_calls = len(pairs) * 2 * len(new_results)
    print(f"\n  New API calls: {total_calls} ({len(pairs)} pairs x 2 swaps x {len(new_results)} judges)")


if __name__ == "__main__":
    asyncio.run(main())
