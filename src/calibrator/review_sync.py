"""Promote reviewed UI labels into canonical study assets."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from calibrator.models import EvalPair
from calibrator.openai_evals import export_openai_evals_assets


def load_jsonl_rows(path: str | Path) -> list[dict]:
    rows: list[dict] = []
    with Path(path).open() as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            rows.append(json.loads(line))
    return rows


def write_jsonl_rows(path: str | Path, rows: list[dict]) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")


def sync_reviewed_labels(
    pairs_path: str | Path,
    reviewed_path: str | Path,
    labels_path: str | Path | None = None,
    summary_path: str | Path | None = None,
    export_openai_evals_dir: str | Path | None = None,
    require_complete: bool = True,
) -> dict:
    pairs_file = Path(pairs_path)
    reviewed_file = Path(reviewed_path)
    labels_file = Path(labels_path) if labels_path else pairs_file.parent / "human_labels.jsonl"
    summary_file = Path(summary_path) if summary_path else pairs_file.parent / "human_review_summary.json"

    pairs = load_jsonl_rows(pairs_file)
    reviewed = load_jsonl_rows(reviewed_file)
    reviewed_by_id = {row["id"]: row for row in reviewed}

    updated_pairs: list[dict] = []
    labels: list[dict] = []
    transitions: Counter[tuple[str | None, str | None]] = Counter()
    by_pair_type: dict[str, Counter[str]] = defaultdict(Counter)
    missing_review_rows: list[str] = []
    incomplete_review_rows: list[str] = []

    for pair in pairs:
        pair_id = pair["id"]
        reviewed_row = reviewed_by_id.get(pair_id)
        if reviewed_row is None:
            missing_review_rows.append(pair_id)
            continue

        review_label = reviewed_row.get("review_label")
        review_reason = (reviewed_row.get("review_reason") or "").strip()
        if not review_label:
            incomplete_review_rows.append(pair_id)
            if require_complete:
                continue
            review_label = pair.get("human_label")
            review_reason = review_reason or (pair.get("label_reason") or "").strip()

        seed_label = pair.get("human_label")
        seed_reason = pair.get("label_reason")
        seed_preferred_side = pair.get("preferred_side")

        metadata = dict(pair.get("metadata") or {})
        metadata.setdefault("generated_human_label", seed_label)
        metadata.setdefault("generated_label_reason", seed_reason)
        metadata.setdefault("generated_preferred_side", seed_preferred_side)
        metadata["human_review_label"] = review_label
        metadata["human_review_reason"] = review_reason
        metadata["human_review_updated_at"] = reviewed_row.get("review_updated_at")
        metadata["human_review_overrode_seed_label"] = review_label != metadata.get("generated_human_label")

        tags = [
            tag
            for tag in pair.get("subset_tags", [])
            if not tag.startswith("human_label_") and tag != "human_review_override"
        ]
        tags.append(f"human_label_{review_label}")
        if metadata["human_review_overrode_seed_label"]:
            tags.append("human_review_override")
        tags = list(dict.fromkeys(tags))

        updated_pair = dict(pair)
        updated_pair["human_label"] = review_label
        updated_pair["label_reason"] = review_reason
        updated_pair["preferred_side"] = review_label
        updated_pair["subset_tags"] = tags
        updated_pair["metadata"] = metadata
        updated_pairs.append(updated_pair)

        labels.append(
            {
                "id": pair_id,
                "pair_type": pair.get("pair_type"),
                "human_label": review_label,
                "preferred_side": review_label,
                "label_reason": review_reason,
                "seed_human_label": metadata.get("generated_human_label"),
                "seed_preferred_side": metadata.get("generated_preferred_side"),
            }
        )

        transitions[(metadata.get("generated_human_label"), review_label)] += 1
        if pair.get("pair_type") and review_label:
            by_pair_type[pair["pair_type"]][review_label] += 1

    if require_complete and (missing_review_rows or incomplete_review_rows):
        raise ValueError(
            "Review sync requires a reviewed label for every pair. "
            f"Missing={len(missing_review_rows)}, incomplete={len(incomplete_review_rows)}."
        )

    if len(updated_pairs) != len(pairs):
        raise ValueError(
            f"Expected to sync {len(pairs)} pairs, but synced {len(updated_pairs)}."
        )

    write_jsonl_rows(pairs_file, updated_pairs)
    write_jsonl_rows(labels_file, labels)

    if export_openai_evals_dir:
        export_openai_evals_assets(
            [EvalPair.model_validate(pair) for pair in updated_pairs],
            export_openai_evals_dir,
        )

    summary = build_review_summary(updated_pairs, transitions, by_pair_type)
    summary_file.write_text(json.dumps(summary, indent=2))
    return summary


def build_review_summary(
    pairs: list[dict],
    transitions: Counter[tuple[str | None, str | None]],
    by_pair_type: dict[str, Counter[str]],
) -> dict:
    seed_counts: Counter[str] = Counter()
    human_counts: Counter[str] = Counter()
    override_count = 0

    for pair in pairs:
        metadata = pair.get("metadata") or {}
        if metadata.get("generated_human_label"):
            seed_counts[metadata["generated_human_label"]] += 1
        if pair.get("human_label"):
            human_counts[pair["human_label"]] += 1
        if metadata.get("human_review_overrode_seed_label"):
            override_count += 1

    transition_rows = [
        {"from": seed, "to": human, "count": count}
        for (seed, human), count in sorted(transitions.items())
    ]

    return {
        "total_pairs": len(pairs),
        "reviewed_pairs": sum(1 for pair in pairs if pair.get("human_label")),
        "agreement_rate_vs_seed": (
            (len(pairs) - override_count) / len(pairs) if pairs else 0.0
        ),
        "override_count": override_count,
        "seed_label_counts": dict(seed_counts),
        "human_label_counts": dict(human_counts),
        "human_label_counts_by_pair_type": {
            pair_type: dict(counter) for pair_type, counter in by_pair_type.items()
        },
        "label_transitions": transition_rows,
    }


def cli() -> None:
    parser = argparse.ArgumentParser(
        prog="sync-reviewed-labels",
        description="Promote reviewed UI labels into canonical study assets.",
    )
    parser.add_argument("pairs", help="Path to the canonical pairs.jsonl file")
    parser.add_argument("reviewed", help="Path to the reviewed JSONL file from the UI")
    parser.add_argument(
        "--labels",
        default=None,
        help="Optional path to write the synced human_labels.jsonl file",
    )
    parser.add_argument(
        "--summary",
        default=None,
        help="Optional path to write the review summary JSON file",
    )
    parser.add_argument(
        "--export-openai-evals",
        default=None,
        help="Optional directory to refresh the OpenAI Evals export after syncing",
    )
    parser.add_argument(
        "--allow-incomplete",
        action="store_true",
        help="Allow unsynced items and fall back to the existing human_label fields",
    )
    args = parser.parse_args()

    summary = sync_reviewed_labels(
        pairs_path=args.pairs,
        reviewed_path=args.reviewed,
        labels_path=args.labels,
        summary_path=args.summary,
        export_openai_evals_dir=args.export_openai_evals,
        require_complete=not args.allow_incomplete,
    )
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    cli()
