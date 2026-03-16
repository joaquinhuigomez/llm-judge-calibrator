"""Data models for LLM judge calibration."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class EvalPair(BaseModel):
    """A pair of responses to evaluate."""

    id: str
    prompt: str
    response_a: str
    response_b: str
    metadata: dict = Field(default_factory=dict)


class Judgment(BaseModel):
    """A single judgment from an LLM judge."""

    pair_id: str
    winner: Literal["A", "B", "tie"]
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


class CalibrationReport(BaseModel):
    """Full calibration report."""

    bias: BiasReport
    irr: IRRReport
    swap_results: list[SwapResult]
    grade: str  # A/B/C/D/F
    summary: str
    timestamp: str
