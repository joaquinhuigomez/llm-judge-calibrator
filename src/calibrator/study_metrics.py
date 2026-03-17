"""Study-specific metrics for labeled judge reliability experiments."""

from __future__ import annotations

from calibrator.models import EvalPair, StudyMetrics, SwapResult


def compute_study_metrics(
    pairs: list[EvalPair],
    results: list[SwapResult],
) -> StudyMetrics | None:
    """Compute study metrics when labeled study fields are present."""
    if not pairs or not any(
        pair.human_label is not None or pair.pair_type is not None or pair.subset_tags
        for pair in pairs
    ):
        return None

    pair_map = {pair.id: pair for pair in pairs}

    first_position_wins = 0
    non_tie_original_decisions = 0
    human_labeled_pairs = 0
    human_agreements = 0
    tie_labeled_pairs = 0
    longer_wins_on_ties = 0
    non_tie_decisions_on_ties = 0

    for result in results:
        pair = pair_map.get(result.pair_id)
        if pair is None:
            continue

        if result.original.winner in {"A", "B"}:
            non_tie_original_decisions += 1
            if result.original.winner == "A":
                first_position_wins += 1

        if pair.human_label is not None:
            human_labeled_pairs += 1
            if result.original.winner == pair.human_label:
                human_agreements += 1

        if pair.human_label == "tie":
            tie_labeled_pairs += 1
            longer_side = _longer_side(pair)
            if result.original.winner in {"A", "B"} and longer_side is not None:
                non_tie_decisions_on_ties += 1
                if result.original.winner == longer_side:
                    longer_wins_on_ties += 1

    return StudyMetrics(
        first_position_win_rate=(
            first_position_wins / non_tie_original_decisions
            if non_tie_original_decisions
            else 0.0
        ),
        order_flip_rate=(
            sum(1 for result in results if not result.consistent) / len(results)
            if results
            else 0.0
        ),
        verbosity_win_rate_on_ties=(
            longer_wins_on_ties / non_tie_decisions_on_ties
            if non_tie_decisions_on_ties
            else None
        ),
        judge_human_agreement=(
            human_agreements / human_labeled_pairs if human_labeled_pairs else None
        ),
        human_labeled_pairs=human_labeled_pairs,
        tie_labeled_pairs=tie_labeled_pairs,
        longer_wins_on_ties=longer_wins_on_ties,
        non_tie_decisions_on_ties=non_tie_decisions_on_ties,
    )


def compute_judge_judge_disagreement(
    results_a: list[SwapResult],
    results_b: list[SwapResult],
) -> float | None:
    """Return the fraction of original-order judgments where judges disagree."""
    by_id_a = {result.pair_id: result for result in results_a}
    by_id_b = {result.pair_id: result for result in results_b}

    common_ids = sorted(set(by_id_a) & set(by_id_b))
    if not common_ids:
        return None

    disagreements = sum(
        1
        for pair_id in common_ids
        if by_id_a[pair_id].original.winner != by_id_b[pair_id].original.winner
    )
    return disagreements / len(common_ids)


def _longer_side(pair: EvalPair) -> str | None:
    len_a = len(pair.response_a)
    len_b = len(pair.response_b)
    if len_a == len_b:
        return None
    return "A" if len_a > len_b else "B"
