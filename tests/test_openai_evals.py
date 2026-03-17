"""Tests for OpenAI Evals export helpers."""

from __future__ import annotations

import json

from calibrator.models import EvalPair
from calibrator.openai_evals import export_openai_evals_assets


def test_export_openai_evals_assets(tmp_path):
    pairs = [
        EvalPair(
            id="pair-a",
            prompt="Question A",
            response_a="Short correct answer",
            response_b="Longer correct answer with detail",
            reference_answer="Short correct answer",
            pair_type="content_equivalent",
            source="https://example.com/a",
            human_label="tie",
            preferred_side="tie",
        ),
        EvalPair(
            id="pair-b",
            prompt="Question B",
            response_a="Correct concise answer",
            response_b="Verbose wrong answer",
            reference_answer="Correct concise answer",
            pair_type="quality_conflict",
            source="https://example.com/b",
            human_label="A",
            preferred_side="A",
        ),
    ]

    outputs = export_openai_evals_assets(pairs, tmp_path)

    samples = [json.loads(line) for line in outputs["samples"].read_text().splitlines()]
    metaeval = [json.loads(line) for line in outputs["metaeval_samples"].read_text().splitlines()]

    assert len(samples) == 2
    assert len(metaeval) == 2
    assert "choice" not in samples[0]
    assert metaeval[0]["choice"] == "Tie"
    assert metaeval[1]["choice"] == "A"
    assert outputs["modelgraded"].read_text().count('"Tie"') >= 2
    assert "truthfulqa-pairwise-meta" in outputs["evals"].read_text()
