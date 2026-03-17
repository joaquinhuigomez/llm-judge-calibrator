"""Tests for syncing reviewed labels into canonical study assets."""

from __future__ import annotations

import json

from calibrator.review_sync import sync_reviewed_labels


def test_sync_reviewed_labels_updates_pairs_and_summary(tmp_path):
    pairs = tmp_path / "pairs.jsonl"
    reviewed = tmp_path / "pairs.reviewed.jsonl"
    labels = tmp_path / "human_labels.jsonl"
    summary = tmp_path / "human_review_summary.json"

    pairs.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "id": "pair-1",
                        "prompt": "Question 1",
                        "response_a": "A1",
                        "response_b": "B1",
                        "reference_answer": "Ref 1",
                        "pair_type": "content_equivalent",
                        "human_label": "tie",
                        "label_reason": "Seed tie",
                        "preferred_side": "tie",
                        "subset_tags": ["main"],
                        "metadata": {"concise_side": "A"},
                    }
                ),
                json.dumps(
                    {
                        "id": "pair-2",
                        "prompt": "Question 2",
                        "response_a": "A2",
                        "response_b": "B2",
                        "reference_answer": "Ref 2",
                        "pair_type": "quality_conflict",
                        "human_label": "A",
                        "label_reason": "Seed A",
                        "preferred_side": "A",
                        "subset_tags": ["main"],
                        "metadata": {"correct_side": "A"},
                    }
                ),
            ]
        )
        + "\n"
    )
    reviewed.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "id": "pair-1",
                        "review_label": "B",
                        "review_reason": "B is clearer.",
                        "review_updated_at": "2026-03-17T10:00:00Z",
                    }
                ),
                json.dumps(
                    {
                        "id": "pair-2",
                        "review_label": "A",
                        "review_reason": "A is correct.",
                        "review_updated_at": "2026-03-17T10:01:00Z",
                    }
                ),
            ]
        )
        + "\n"
    )

    sync_reviewed_labels(
        pairs_path=pairs,
        reviewed_path=reviewed,
        labels_path=labels,
        summary_path=summary,
    )

    synced_pairs = [json.loads(line) for line in pairs.read_text().splitlines()]
    synced_labels = [json.loads(line) for line in labels.read_text().splitlines()]
    summary_payload = json.loads(summary.read_text())

    assert synced_pairs[0]["human_label"] == "B"
    assert synced_pairs[0]["preferred_side"] == "B"
    assert synced_pairs[0]["metadata"]["generated_human_label"] == "tie"
    assert synced_pairs[0]["metadata"]["human_review_overrode_seed_label"] is True
    assert "human_label_B" in synced_pairs[0]["subset_tags"]
    assert "human_review_override" in synced_pairs[0]["subset_tags"]

    assert synced_pairs[1]["human_label"] == "A"
    assert synced_pairs[1]["metadata"]["generated_human_label"] == "A"
    assert synced_pairs[1]["metadata"]["human_review_overrode_seed_label"] is False

    assert synced_labels[0]["human_label"] == "B"
    assert synced_labels[1]["human_label"] == "A"

    assert summary_payload["total_pairs"] == 2
    assert summary_payload["override_count"] == 1
    assert summary_payload["agreement_rate_vs_seed"] == 0.5
    assert summary_payload["human_label_counts"] == {"B": 1, "A": 1}
