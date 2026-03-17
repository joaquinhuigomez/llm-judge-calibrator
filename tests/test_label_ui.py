"""Tests for the local labeling UI data layer."""

from __future__ import annotations

import json

from calibrator.label_ui import LabelingStore, infer_config


def test_infer_config_for_pairwise_records():
    config = infer_config(
        [
            {
                "id": "pair-1",
                "prompt": "Question",
                "response_a": "A",
                "response_b": "B",
                "reference_answer": "Ref",
            }
        ]
    )

    assert config["suggested_label_field"] == "human_label"
    assert any(section["field"] == "response_a" for section in config["sections"])
    assert {choice["value"] for choice in config["choices"]} == {"A", "B", "tie"}


def test_labeling_store_persists_reviewed_records(tmp_path):
    dataset = tmp_path / "pairs.jsonl"
    dataset.write_text(
        json.dumps(
            {
                "id": "pair-1",
                "prompt": "Question",
                "response_a": "Answer A",
                "response_b": "Answer B",
                "human_label": "A",
                "label_reason": "Suggestion",
            }
        )
        + "\n"
    )
    output = tmp_path / "pairs.reviewed.jsonl"

    store = LabelingStore(str(dataset), output_path=str(output))
    stats_before = store.stats()
    assert stats_before["reviewed"] == 0

    store.save_review("pair-1", "B", "Human override")

    saved = [json.loads(line) for line in output.read_text().splitlines()]
    assert saved[0]["review_label"] == "B"
    assert saved[0]["review_reason"] == "Human override"
    assert saved[0]["review_status"] == "reviewed"

    store_reloaded = LabelingStore(str(dataset), output_path=str(output))
    item = store_reloaded.get_item(0)
    assert item["review_label"] == "B"
    assert item["review_reason"] == "Human override"


def test_labeling_store_ignores_stale_review_when_source_changes(tmp_path):
    dataset = tmp_path / "pairs.jsonl"
    dataset.write_text(
        json.dumps(
            {
                "id": "pair-1",
                "prompt": "Question v1",
                "response_a": "Answer A",
                "response_b": "Answer B",
                "reference_answer": "Ref",
            }
        )
        + "\n"
    )
    output = tmp_path / "pairs.reviewed.jsonl"

    store = LabelingStore(str(dataset), output_path=str(output))
    store.save_review("pair-1", "A", "Initial review")

    dataset.write_text(
        json.dumps(
            {
                "id": "pair-1",
                "prompt": "Question v2",
                "response_a": "Answer A updated",
                "response_b": "Answer B",
                "reference_answer": "Ref",
            }
        )
        + "\n"
    )

    reloaded = LabelingStore(str(dataset), output_path=str(output))
    item = reloaded.get_item(0)
    assert item.get("review_label") is None
    assert item.get("review_reason") is None
