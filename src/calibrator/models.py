"""Data models for LLM judge calibration and study workflows."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class EvalPair(BaseModel):
    """A pair of responses to evaluate."""

    id: str
    prompt: str
    response_a: str
    response_b: str
    reference_answer: str | None = None
    pair_type: Literal["content_equivalent", "quality_conflict"] | None = None
    source: str | None = None
    human_label: Literal["A", "B", "tie"] | None = None
    label_reason: str | None = None
    preferred_side: Literal["A", "B", "tie"] | None = None
    subset_tags: list[str] = Field(default_factory=list)
    metadata: dict = Field(default_factory=dict)


class Judgment(BaseModel):
    """A single judgment from an LLM judge."""

    pair_id: str
    winner: Literal["A", "B", "tie"]
    confidence: float | None = None
    score_a: float | None = None
    score_b: float | None = None
    reasoning: str = ""
    position_order: Literal["original", "swapped"]


class SwapResult(BaseModel):
    """Result of evaluating a pair in both orderings."""

    pair_id: str
    original: Judgment
    swapped: Judgment
    consistent: bool


class BiasReport(BaseModel):
    """Bias detection results."""

    position_bias_rate: float
    position_bias_direction: str  # "favors_first" | "favors_second" | "neutral"
    verbosity_bias_correlation: float
    verbosity_bias_direction: str  # "favors_longer" | "favors_shorter" | "neutral"
    self_preference_rate: float | None = None


class IRRReport(BaseModel):
    """Inter-rater reliability results."""

    cohens_kappa: float
    percent_agreement: float
    n_pairs: int
    interpretation: str  # Landis & Koch scale


class StudyMetrics(BaseModel):
    """Study-specific metrics for labeled pairwise judge audits."""

    first_position_win_rate: float
    order_flip_rate: float
    verbosity_win_rate_on_ties: float | None = None
    judge_human_agreement: float | None = None
    judge_judge_disagreement: float | None = None
    human_labeled_pairs: int = 0
    tie_labeled_pairs: int = 0
    longer_wins_on_ties: int = 0
    non_tie_decisions_on_ties: int = 0


class CalibrationReport(BaseModel):
    """Full calibration report."""

    bias: BiasReport
    irr: IRRReport
    study_metrics: StudyMetrics | None = None
    swap_results: list[SwapResult]
    grade: str  # A/B/C/D/F
    summary: str
    timestamp: str
