"""Cross-judge comparison helpers for study reports."""

from __future__ import annotations

import json
from pathlib import Path

from calibrator.models import CalibrationReport
from calibrator.study_metrics import compute_judge_judge_disagreement


def load_report(path: str | Path) -> CalibrationReport:
    data = json.loads(Path(path).read_text())
    return CalibrationReport.model_validate(data)


def compare_report_paths(path_a: str | Path, path_b: str | Path) -> float | None:
    report_a = load_report(path_a)
    report_b = load_report(path_b)
    return compute_judge_judge_disagreement(report_a.swap_results, report_b.swap_results)
