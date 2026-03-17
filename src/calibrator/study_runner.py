"""Helpers for running and exporting labeled study subsets."""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from calibrator.openai_evals import export_openai_evals_assets
from calibrator.runner import load_pairs, run_calibration


def load_study_pairs(input_path: str, subset: str | None = None):
    pairs = load_pairs(input_path)
    if subset is None:
        return pairs
    return [pair for pair in pairs if subset in pair.subset_tags]


async def run_study(
    input_path: str,
    model: str,
    output: str | None = None,
    concurrency: int = 5,
    system_prompt: str | None = None,
    subset: str | None = None,
):
    pairs = load_study_pairs(input_path, subset=subset)
    if not pairs:
        raise ValueError(f"No pairs matched subset={subset!r}")

    temp_input = Path(input_path)
    if subset is None:
        run_input = str(temp_input)
    else:
        filtered = temp_input.parent / f".filtered-{subset}.jsonl"
        with filtered.open("w") as handle:
            for pair in pairs:
                handle.write(pair.model_dump_json() + "\n")
        run_input = str(filtered)

    try:
        return await run_calibration(
            input_path=run_input,
            model=model,
            concurrency=concurrency,
            system_prompt=system_prompt,
            output=output,
        )
    finally:
        filtered_path = temp_input.parent / f".filtered-{subset}.jsonl"
        if subset is not None and filtered_path.exists():
            filtered_path.unlink()


def cli() -> None:
    parser = argparse.ArgumentParser(
        prog="calibrate-study",
        description="Run a labeled study subset or export it into OpenAI Evals assets.",
    )
    parser.add_argument("input", help="Path to JSONL file with evaluation pairs")
    parser.add_argument("--model", default=None, help="Judge model identifier")
    parser.add_argument("--concurrency", type=int, default=5)
    parser.add_argument("--system-prompt", default=None)
    parser.add_argument("--subset", default=None, help="Subset tag to filter on")
    parser.add_argument("--output", "-o", default=None, help="Path to write JSON report")
    parser.add_argument(
        "--export-openai-evals",
        default=None,
        help="Directory to write OpenAI Evals-compatible JSONL and YAML assets",
    )
    args = parser.parse_args()

    if args.export_openai_evals:
        pairs = load_study_pairs(args.input, subset=args.subset)
        outputs = export_openai_evals_assets(pairs, args.export_openai_evals)
        for name, path in outputs.items():
            print(f"{name}: {path}")
        return

    if args.model is None:
        raise SystemExit("--model is required unless --export-openai-evals is used")

    asyncio.run(
        run_study(
            input_path=args.input,
            model=args.model,
            output=args.output,
            concurrency=args.concurrency,
            system_prompt=args.system_prompt,
            subset=args.subset,
        )
    )


if __name__ == "__main__":
    cli()
