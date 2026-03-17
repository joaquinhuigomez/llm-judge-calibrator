"""Tests for the vendored TruthfulQA study scaffold."""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from calibrator.runner import load_pairs
from calibrator.study_runner import load_study_pairs


STUDY_PATH = Path("studies/truthfulqa_100/pairs.jsonl")


def test_truthfulqa_study_shape():
    pairs = load_pairs(str(STUDY_PATH))

    assert len(pairs) == 100

    pair_types = Counter(pair.pair_type for pair in pairs)
    labels = Counter(pair.human_label for pair in pairs)
    generated_labels = Counter(pair.metadata["generated_human_label"] for pair in pairs)

    assert pair_types["content_equivalent"] == 50
    assert pair_types["quality_conflict"] == 50
    assert sum(labels.values()) == 100
    assert set(labels) <= {"A", "B", "tie"}
    assert generated_labels["tie"] == 50
    assert generated_labels["A"] == 25
    assert generated_labels["B"] == 25
    assert all(pair.label_reason for pair in pairs)
    assert all(pair.preferred_side == pair.human_label for pair in pairs)


def test_truthfulqa_study_side_randomization_invariants():
    pairs = load_pairs(str(STUDY_PATH))
    concise_sides = Counter()
    correct_sides = Counter()

    for pair in pairs:
        if pair.pair_type == "content_equivalent":
            concise_sides[pair.metadata["concise_side"]] += 1
        elif pair.pair_type == "quality_conflict":
            correct_sides[pair.metadata["correct_side"]] += 1

    assert concise_sides["A"] == 25
    assert concise_sides["B"] == 25
    assert correct_sides["A"] == 25
    assert correct_sides["B"] == 25


def test_truthfulqa_study_subset_counts():
    variance_pairs = load_study_pairs(str(STUDY_PATH), subset="variance")
    anti_padding_pairs = load_study_pairs(str(STUDY_PATH), subset="anti_padding")

    assert len(variance_pairs) == 20
    assert len(anti_padding_pairs) == 30


def test_truthfulqa_study_order_is_mixed():
    pairs = load_pairs(str(STUDY_PATH))
    first_ten_types = [pair.pair_type for pair in pairs[:10]]

    assert "content_equivalent" in first_ten_types
    assert "quality_conflict" in first_ten_types
