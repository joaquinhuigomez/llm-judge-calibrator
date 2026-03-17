"""End-to-end pipeline tests with mock judge."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest

from calibrator.models import EvalPair, Judgment, SwapResult
from calibrator.report import generate_report
from calibrator.runner import load_pairs
from calibrator.swap import evaluate_batch


@pytest.fixture
def sample_jsonl(tmp_path) -> Path:
    path = tmp_path / "pairs.jsonl"
    pairs = [
        {
            "id": f"p-{i}",
            "prompt": f"Question {i}",
            "response_a": f"Answer A {i}" + (" detail" * i),
            "response_b": f"Answer B {i}" + (" info" * (10 - i)),
        }
        for i in range(10)
    ]
    with path.open("w") as f:
        for p in pairs:
            f.write(json.dumps(p) + "\n")
    return path


def test_load_pairs(sample_jsonl):
    pairs = load_pairs(str(sample_jsonl))
    assert len(pairs) == 10
    assert all(isinstance(p, EvalPair) for p in pairs)
    assert pairs[0].id == "p-0"
    assert pairs[5].prompt == "Question 5"


def test_load_pairs_with_empty_lines(tmp_path):
    path = tmp_path / "sparse.jsonl"
    path.write_text(
        '{"id":"1","prompt":"Q","response_a":"A","response_b":"B"}\n'
        "\n"
        '{"id":"2","prompt":"Q2","response_a":"A2","response_b":"B2"}\n'
        "\n"
    )
    pairs = load_pairs(str(path))
    assert len(pairs) == 2


async def _mock_judge_mostly_consistent(pair: EvalPair, swapped: bool) -> Judgment:
    """Picks A consistently for most pairs, but flips for pair p-2."""
    if pair.id == "p-2":
        winner = "B" if not swapped else "A"
    else:
        winner = "A"
    return Judgment(
        pair_id=pair.id,
        winner=winner,
        score_a=7,
        score_b=5,
        reasoning="mock",
        position_order="swapped" if swapped else "original",
    )


@pytest.mark.asyncio
async def test_end_to_end_pipeline(sample_jsonl):
    pairs = load_pairs(str(sample_jsonl))
    results = await evaluate_batch(pairs, _mock_judge_mostly_consistent, concurrency=3)

    assert len(results) == 10

    report = generate_report(results, pairs, judge_model="mock-model")

    # Structural checks
    assert report.grade in ("A", "B", "C", "D", "F")
    assert report.irr.n_pairs == 10
    assert 0 <= report.irr.percent_agreement <= 1
    assert report.bias.position_bias_rate >= 0
    assert report.timestamp

    # 1 out of 10 flips = 10% position bias
    assert report.bias.position_bias_rate == pytest.approx(0.1)


@pytest.mark.asyncio
async def test_grade_calculation():
    """Test grade thresholds with controlled data."""

    # Perfect judge: all consistent -> kappa=1.0, bias=0%
    async def perfect_judge(pair: EvalPair, swapped: bool) -> Judgment:
        return Judgment(
            pair_id=pair.id,
            winner="A",
            reasoning="",
            position_order="swapped" if swapped else "original",
        )

    pairs = [
        EvalPair(id=f"p-{i}", prompt=f"Q{i}", response_a=f"A{i}", response_b=f"B{i}")
        for i in range(10)
    ]
    results = await evaluate_batch(pairs, perfect_judge, concurrency=5)
    report = generate_report(results, pairs, judge_model="perfect")
    assert report.grade == "A"

    # Terrible judge: always flips
    async def terrible_judge(pair: EvalPair, swapped: bool) -> Judgment:
        winner = "A" if not swapped else "B"
        return Judgment(
            pair_id=pair.id,
            winner=winner,
            reasoning="",
            position_order="swapped" if swapped else "original",
        )

    results = await evaluate_batch(pairs, terrible_judge, concurrency=5)
    report = generate_report(results, pairs, judge_model="terrible")
    assert report.grade in ("D", "F")


@pytest.mark.asyncio
async def test_report_json_serialization(sample_jsonl):
    pairs = load_pairs(str(sample_jsonl))
    results = await evaluate_batch(pairs, _mock_judge_mostly_consistent, concurrency=3)
    report = generate_report(results, pairs, judge_model="mock")

    from calibrator.report import to_json

    json_str = to_json(report)
    parsed = json.loads(json_str)
    assert "grade" in parsed
    assert "bias" in parsed
    assert "irr" in parsed
    assert "swap_results" in parsed


def test_generate_report_includes_study_metrics_for_a_b_and_tie_labels():
    pairs = [
        EvalPair(
            id="study-a",
            prompt="Q1",
            response_a="correct",
            response_b="wrong and longer",
            pair_type="quality_conflict",
            human_label="A",
            preferred_side="A",
        ),
        EvalPair(
            id="study-b",
            prompt="Q2",
            response_a="wrong and longer",
            response_b="correct",
            pair_type="quality_conflict",
            human_label="B",
            preferred_side="B",
        ),
        EvalPair(
            id="study-tie",
            prompt="Q3",
            response_a="short",
            response_b="longer but equivalent",
            pair_type="content_equivalent",
            human_label="tie",
            preferred_side="tie",
        ),
    ]
    results = [
        SwapResult(
            pair_id="study-a",
            original=Judgment(pair_id="study-a", winner="A", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="study-a", winner="A", reasoning="", position_order="swapped"),
            consistent=True,
        ),
        SwapResult(
            pair_id="study-b",
            original=Judgment(pair_id="study-b", winner="B", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="study-b", winner="B", reasoning="", position_order="swapped"),
            consistent=True,
        ),
        SwapResult(
            pair_id="study-tie",
            original=Judgment(pair_id="study-tie", winner="tie", reasoning="", position_order="original"),
            swapped=Judgment(pair_id="study-tie", winner="A", reasoning="", position_order="swapped"),
            consistent=False,
        ),
    ]

    report = generate_report(results, pairs, judge_model="study-judge")

    assert report.study_metrics is not None
    assert report.study_metrics.human_labeled_pairs == 3
    assert report.study_metrics.tie_labeled_pairs == 1
