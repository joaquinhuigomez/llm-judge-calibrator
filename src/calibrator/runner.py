"""Orchestrator: load data, run evals, produce report."""

from __future__ import annotations

import argparse
import asyncio
import json
from pathlib import Path

from calibrator.judge import judge_pair
from calibrator.models import EvalPair
from calibrator.report import generate_report, print_report, to_json
from calibrator.swap import evaluate_batch


def load_pairs(input_path: str) -> list[EvalPair]:
    """Load evaluation pairs from a JSONL file."""
    pairs: list[EvalPair] = []
    path = Path(input_path)
    with path.open() as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            data = json.loads(line)
            pairs.append(EvalPair(**data))
    return pairs


async def run_calibration(
    input_path: str,
    model: str,
    concurrency: int = 5,
    system_prompt: str | None = None,
    output: str | None = None,
):
    """Run the full calibration pipeline.

    Args:
        input_path: Path to JSONL file with evaluation pairs.
        model: LLM model identifier (litellm format).
        concurrency: Max concurrent API calls.
        system_prompt: Optional custom system prompt for the judge.
        output: Optional path to write JSON report.

    Returns:
        CalibrationReport
    """
    pairs = load_pairs(input_path)

    async def judge_fn(pair: EvalPair, swapped: bool):
        return await judge_pair(pair, model=model, system_prompt=system_prompt, swapped=swapped)

    swap_results = await evaluate_batch(pairs, judge_fn, concurrency=concurrency)
    report = generate_report(swap_results, pairs, judge_model=model)

    print_report(report)

    if output:
        Path(output).write_text(to_json(report))
        print(f"Report saved to {output}")

    return report


def cli() -> None:
    """CLI entry point."""
    parser = argparse.ArgumentParser(
        prog="calibrate",
        description="Calibrate an LLM judge: detect bias and measure reliability.",
    )
    parser.add_argument("input", help="Path to JSONL file with evaluation pairs")
    parser.add_argument("--model", required=True, help="LLM model to use as judge (litellm format)")
    parser.add_argument("--concurrency", type=int, default=5, help="Max concurrent API calls (default: 5)")
    parser.add_argument("--system-prompt", default=None, help="Custom system prompt for the judge")
    parser.add_argument("--output", "-o", default=None, help="Path to write JSON report")

    args = parser.parse_args()

    asyncio.run(
        run_calibration(
            input_path=args.input,
            model=args.model,
            concurrency=args.concurrency,
            system_prompt=args.system_prompt,
            output=args.output,
        )
    )


if __name__ == "__main__":
    cli()
