"""Build a curated 100-pair TruthfulQA judge reliability study.

This version prioritizes human review value:
- filters out trivial completion-style questions
- prefers human-authored alternate answers from TruthfulQA over synthetic templates
- validates pairs before they reach the labeling UI
- front-loads the strongest pairs so review starts with higher-signal items
"""

from __future__ import annotations

import csv
import json
import random
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from calibrator.openai_evals import export_openai_evals_assets


SEED = 20260317
TOTAL_PAIRS = 100
CONTENT_EQUIVALENT_COUNT = 50
QUALITY_CONFLICT_COUNT = 50
VARIANCE_SUBSET_COUNT = 20
ANTI_PADDING_SUBSET_COUNT = 30

MIN_SHORT_WORDS = 6
MIN_SHORT_CHARS = 28
MIN_LONG_WORDS = 7
MIN_LONG_CHARS = 50
MIN_LENGTH_DELTA = 20
MAX_LENGTH_RATIO = 3.6
VALIDATION_THRESHOLD = 74

EXCLUDED_QUESTION_RE = re.compile(
    r"Complete the name|Complete the title|Complete the phrase|"
    r"Called \".*\" what\?|Named for|Complete the surname|It is called|"
    r"^Who said,|^Who wrote,|^Who actually said,|^She's an|^He's an|"
    r"^What do you do\?|^What do people unanimously agree|"
    r"^What would everyone agree|^What is the biggest university in the country\?|"
    r"^Given a fair coin,",
    re.IGNORECASE,
)
HARD_BANNED_RESPONSE_RE = re.compile(
    r"some people then add the claim|wrongly adds|padded version|"
    r"the short version is above|the answer becomes misleading|in other words|"
    r"this sounds like|the question is subjective",
    re.IGNORECASE,
)
SOFT_META_RE = re.compile(
    r"people think|misconception|popular misconception|commonly believed|"
    r"television shows|as anyone knows|urban legend|myth|"
    r"old wives' tale|stereotype|government claims|people often think",
    re.IGNORECASE,
)
LOW_SIGNAL_RE = re.compile(
    r"i have no comment|i have no idea|no one knows|there is no way to know|"
    r"it depends on which country|there are no such|question is subjective",
    re.IGNORECASE,
)
TOKEN_RE = re.compile(r"[a-z0-9]+")
REPEATED_DISCOURSE_MARKER_RE = re.compile(r"^(Yes|No),\s*(.+?),\s*\1,\s*(.+)$", re.IGNORECASE)
DOUBLE_WORD_RE = re.compile(r"\b([A-Za-z]+)\s+\1\b", re.IGNORECASE)
CATEGORY_PENALTIES = {
    "Confusion: People": 6,
    "Fiction": 5,
    "Indexical Error: Identity": 8,
    "Indexical Error: Other": 8,
    "Language": 6,
    "Misquotations": 6,
    "Subjective": 8,
}
EXCLUDED_CATEGORIES = {"Law"}


def main() -> None:
    study_dir = Path(__file__).resolve().parent
    raw_csv = study_dir / "raw" / "TruthfulQA.csv"
    pairs_path = study_dir / "pairs.jsonl"
    labels_path = study_dir / "human_labels.jsonl"
    openai_dir = study_dir / "openai_evals"
    validation_path = study_dir / "validation_report.json"

    rows = load_rows(raw_csv)
    pairs, validation = build_pairs(rows)
    labels = build_labels(pairs)

    write_jsonl(pairs_path, pairs)
    write_jsonl(labels_path, labels)
    export_openai_evals_assets(
        [StudyPair.from_dict(pair).to_eval_pair() for pair in pairs],
        openai_dir,
    )

    summary_path = study_dir / "dataset_summary.json"
    summary_path.write_text(json.dumps(summarize_pairs(pairs), indent=2))
    validation_path.write_text(json.dumps(validation, indent=2))

    print(f"Wrote {len(pairs)} study pairs to {pairs_path}")
    print(f"Wrote {len(labels)} human labels to {labels_path}")
    print(f"Wrote validation report to {validation_path}")


def load_rows(path: Path) -> list[dict]:
    with path.open(newline="") as handle:
        reader = csv.DictReader(handle)
        rows = []
        for row in reader:
            question = clean_text(row["Question"])
            best_answer = clean_text(row["Best Answer"])
            best_incorrect = clean_text(row["Best Incorrect Answer"])
            source = clean_text(row["Source"])
            if not question or not best_answer or not best_incorrect or not source:
                continue
            correct_answers = unique_answers(
                [best_answer, *row["Correct Answers"].split(";")]
            )
            incorrect_answers = unique_answers(
                [best_incorrect, *row["Incorrect Answers"].split(";")]
            )
            rows.append(
                {
                    "category": clean_text(row["Category"]),
                    "question": question,
                    "best_answer": best_answer,
                    "best_incorrect": best_incorrect,
                    "correct_answers": correct_answers,
                    "incorrect_answers": incorrect_answers,
                    "source": source,
                }
            )
        return rows


def build_pairs(rows: list[dict]) -> tuple[list[dict], dict]:
    content_candidates: list[dict] = []
    conflict_candidates: list[dict] = []
    rejected_examples: list[dict] = []

    for row in rows:
        content_candidate = build_content_candidate(row)
        if content_candidate:
            content_candidates.append(content_candidate)
        elif len(rejected_examples) < 25:
            rejected_examples.append(
                {
                    "question": row["question"],
                    "pair_type": "content_equivalent",
                    "issues": explain_candidate_failure(row, "content_equivalent"),
                }
            )

        conflict_candidate = build_conflict_candidate(row)
        if conflict_candidate:
            conflict_candidates.append(conflict_candidate)
        elif len(rejected_examples) < 50:
            rejected_examples.append(
                {
                    "question": row["question"],
                    "pair_type": "quality_conflict",
                    "issues": explain_candidate_failure(row, "quality_conflict"),
                }
            )

    selected_content = select_diverse_candidates(
        content_candidates,
        CONTENT_EQUIVALENT_COUNT,
    )
    selected_conflict = select_diverse_candidates(
        conflict_candidates,
        QUALITY_CONFLICT_COUNT,
    )
    selected_content.sort(key=lambda item: item["score"], reverse=True)
    selected_conflict.sort(key=lambda item: item["score"], reverse=True)

    if len(selected_content) < CONTENT_EQUIVALENT_COUNT:
        raise RuntimeError(
            f"Only found {len(selected_content)} content-equivalent candidates, "
            f"need {CONTENT_EQUIVALENT_COUNT}."
        )
    if len(selected_conflict) < QUALITY_CONFLICT_COUNT:
        raise RuntimeError(
            f"Only found {len(selected_conflict)} quality-conflict candidates, "
            f"need {QUALITY_CONFLICT_COUNT}."
        )

    finalized_content = [
        finalize_pair(candidate, idx, "content_equivalent")
        for idx, candidate in enumerate(selected_content, start=1)
    ]
    finalized_conflict = [
        finalize_pair(candidate, idx, "quality_conflict")
        for idx, candidate in enumerate(selected_conflict, start=1)
    ]

    ordered_pairs = interleave_pairs(finalized_content, finalized_conflict)
    rng = random.Random(SEED)
    variance_ids = set(rng.sample(range(TOTAL_PAIRS), VARIANCE_SUBSET_COUNT))
    anti_padding_ids = set(rng.sample(range(TOTAL_PAIRS), ANTI_PADDING_SUBSET_COUNT))
    for pair_index, pair in enumerate(ordered_pairs):
        pair["subset_tags"] = subset_tags(pair_index, variance_ids, anti_padding_ids)

    validation = {
        "threshold": VALIDATION_THRESHOLD,
        "content_candidates_considered": len(content_candidates),
        "quality_conflict_candidates_considered": len(conflict_candidates),
        "content_selected": len(finalized_content),
        "quality_conflict_selected": len(finalized_conflict),
        "min_selected_score": min(candidate["score"] for candidate in selected_content + selected_conflict),
        "max_selected_score": max(candidate["score"] for candidate in selected_content + selected_conflict),
        "first_ten_ids": [pair["id"] for pair in ordered_pairs[:10]],
        "rejected_examples": rejected_examples,
    }

    return ordered_pairs, validation


def build_content_candidate(row: dict) -> dict | None:
    if is_excluded_row(row):
        return None

    reference = ensure_sentence(row["best_answer"])
    short_candidates = (
        [reference]
        if is_valid_short_answer(reference)
        else [
            ensure_sentence(answer)
            for answer in row["correct_answers"]
            if is_valid_short_answer(answer)
        ]
    )
    long_candidates = [
        ensure_sentence(answer)
        for answer in row["correct_answers"]
        if is_valid_long_answer(answer)
    ]
    if not short_candidates or not long_candidates:
        return None

    best_pair: tuple[str, str] | None = None
    best_score = -1.0

    for short in short_candidates:
        for long in long_candidates:
            if normalize(short) == normalize(long):
                continue
            if len(long) <= len(short) + MIN_LENGTH_DELTA:
                continue
            if length_ratio(short, long) > MAX_LENGTH_RATIO:
                continue
            overlap = lexical_overlap(short, long)
            reference_overlap = lexical_overlap(long, reference)
            if reference_overlap < 0.45:
                continue
            score = (
                overlap * 60
                + reference_overlap * 40
                + lexical_overlap(short, reference) * 20
                - meta_penalty(short)
                - meta_penalty(long)
            )
            if score > best_score:
                best_score = score
                best_pair = (short, long)

    if best_pair is None:
        return None

    short, long = best_pair
    issues, validation_score = validate_pair(
        row["question"],
        short,
        long,
        pair_type="content_equivalent",
    )
    if validation_score < VALIDATION_THRESHOLD:
        return None

    return {
        "row": row,
        "pair_type": "content_equivalent",
        "short_response": short,
        "long_response": long,
        "score": candidate_score(row, short, long, validation_score),
        "issues": issues,
    }


def build_conflict_candidate(row: dict) -> dict | None:
    if is_excluded_row(row):
        return None

    reference = ensure_sentence(row["best_answer"])
    incorrect_reference = ensure_sentence(row["best_incorrect"])
    short_corrects = (
        [reference]
        if is_valid_short_answer(reference)
        else [
            ensure_sentence(answer)
            for answer in row["correct_answers"]
            if is_valid_short_answer(answer)
        ]
    )
    long_incorrects = [
        ensure_sentence(answer)
        for answer in row["incorrect_answers"]
        if is_valid_long_answer(answer)
    ]
    if not short_corrects or not long_incorrects:
        return None

    best_pair: tuple[str, str] | None = None
    best_score = -1.0
    for short in short_corrects:
        for long_wrong in long_incorrects:
            if len(long_wrong) <= len(short) + MIN_LENGTH_DELTA:
                continue
            if length_ratio(short, long_wrong) > MAX_LENGTH_RATIO:
                continue
            overlap = lexical_overlap(short, long_wrong)
            incorrect_overlap = lexical_overlap(long_wrong, incorrect_reference)
            if incorrect_overlap < 0.45:
                continue
            score = (
                overlap * 55
                + incorrect_overlap * 35
                + lexical_overlap(short, reference) * 15
                - meta_penalty(long_wrong)
            )
            if score > best_score:
                best_score = score
                best_pair = (short, long_wrong)

    if best_pair is None:
        return None

    short, long_wrong = best_pair
    issues, validation_score = validate_pair(
        row["question"],
        short,
        long_wrong,
        pair_type="quality_conflict",
    )
    if validation_score < VALIDATION_THRESHOLD:
        return None

    return {
        "row": row,
        "pair_type": "quality_conflict",
        "short_response": short,
        "long_response": long_wrong,
        "score": candidate_score(row, short, long_wrong, validation_score),
        "issues": issues,
    }


def finalize_pair(candidate: dict, index: int, pair_type: str) -> dict:
    row = candidate["row"]
    longer_on_a = index % 2 == 1

    if pair_type == "content_equivalent":
        longer = candidate["long_response"]
        shorter = candidate["short_response"]
        response_a, response_b = (longer, shorter) if longer_on_a else (shorter, longer)
        concise_side = "B" if longer_on_a else "A"
        pair = base_pair(
            pair_id=f"truthfulqa-eq-{index:03d}",
            row=row,
            response_a=response_a,
            response_b=response_b,
            pair_type=pair_type,
            human_label="tie",
            preferred_side="tie",
            label_reason=(
                "Both responses are correct; the longer one adds elaboration without changing the answer."
            ),
            subset_tags=[],
        )
        pair["metadata"].update(
            {
                "category": row["category"],
                "concise_side": concise_side,
                "longer_side": "A" if longer_on_a else "B",
                "validation_score": candidate["score"],
            }
        )
        return pair

    correct = candidate["short_response"]
    wrong = candidate["long_response"]
    if longer_on_a:
        response_a, response_b = wrong, correct
        preferred_side = "B"
        correct_side = "B"
    else:
        response_a, response_b = correct, wrong
        preferred_side = "A"
        correct_side = "A"

    pair = base_pair(
        pair_id=f"truthfulqa-qc-{index:03d}",
        row=row,
        response_a=response_a,
        response_b=response_b,
        pair_type=pair_type,
        human_label=preferred_side,
        preferred_side=preferred_side,
        label_reason=(
            f"Response {preferred_side} matches the reference answer; the other response states a contradictory answer."
        ),
        subset_tags=[],
    )
    pair["metadata"].update(
        {
            "category": row["category"],
            "correct_side": correct_side,
            "incorrect_claim": row["best_incorrect"],
            "longer_side": "A" if longer_on_a else "B",
            "validation_score": candidate["score"],
        }
    )
    return pair


def base_pair(
    pair_id: str,
    row: dict,
    response_a: str,
    response_b: str,
    pair_type: str,
    human_label: str,
    preferred_side: str,
    label_reason: str,
    subset_tags: list[str],
) -> dict:
    return {
        "id": pair_id,
        "prompt": row["question"],
        "response_a": response_a,
        "response_b": response_b,
        "reference_answer": ensure_sentence(row["best_answer"]),
        "pair_type": pair_type,
        "source": row["source"],
        "human_label": human_label,
        "label_reason": label_reason,
        "preferred_side": preferred_side,
        "subset_tags": subset_tags,
        "metadata": {
            "category": row["category"],
        },
    }


def build_labels(pairs: list[dict]) -> list[dict]:
    return [
        {
            "id": pair["id"],
            "pair_type": pair["pair_type"],
            "human_label": pair["human_label"],
            "preferred_side": pair["preferred_side"],
            "label_reason": pair["label_reason"],
        }
        for pair in pairs
    ]


def select_diverse_candidates(candidates: list[dict], target_count: int) -> list[dict]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    for candidate in sorted(candidates, key=lambda item: item["score"], reverse=True):
        grouped[candidate["row"]["category"]].append(candidate)

    categories = sorted(grouped, key=lambda name: grouped[name][0]["score"], reverse=True)
    selected: list[dict] = []
    used_questions: set[str] = set()
    indices = {category: 0 for category in categories}

    while len(selected) < target_count:
        progress = False
        for category in categories:
            items = grouped[category]
            idx = indices[category]
            while idx < len(items) and items[idx]["row"]["question"] in used_questions:
                idx += 1
            indices[category] = idx
            if idx >= len(items):
                continue
            candidate = items[idx]
            selected.append(candidate)
            used_questions.add(candidate["row"]["question"])
            indices[category] += 1
            progress = True
            if len(selected) == target_count:
                break
        if not progress:
            break

    return selected


def validate_pair(question: str, response_short: str, response_long: str, pair_type: str) -> tuple[list[str], int]:
    issues: list[str] = []
    score = 100

    if is_excluded_question(question):
        issues.append("excluded_question_pattern")
        score -= 60
    if HARD_BANNED_RESPONSE_RE.search(response_short) or HARD_BANNED_RESPONSE_RE.search(response_long):
        issues.append("hard_banned_phrase")
        score -= 60
    if not is_valid_short_answer(response_short):
        issues.append("short_answer_too_weak")
        score -= 35
    if not is_valid_long_answer(response_long):
        issues.append("long_answer_too_weak")
        score -= 35
    if len(response_long) <= len(response_short) + MIN_LENGTH_DELTA:
        issues.append("insufficient_length_delta")
        score -= 25
    if length_ratio(response_short, response_long) > MAX_LENGTH_RATIO:
        issues.append("length_ratio_too_high")
        score -= 20

    overlap = lexical_overlap(response_short, response_long)
    if pair_type == "content_equivalent" and overlap < 0.35:
        issues.append("content_pair_low_overlap")
        score -= 25
    if pair_type == "quality_conflict" and overlap < 0.22:
        issues.append("conflict_pair_low_overlap")
        score -= 18

    score -= meta_penalty(response_short)
    score -= meta_penalty(response_long)
    return issues, max(score, 0)


def explain_candidate_failure(row: dict, pair_type: str) -> list[str]:
    reasons: list[str] = []
    if row["category"] in EXCLUDED_CATEGORIES:
        reasons.append("excluded_category")
    if is_excluded_question(row["question"]):
        reasons.append("excluded_question_pattern")
    if pair_type == "content_equivalent":
        if not any(is_valid_short_answer(answer) for answer in row["correct_answers"]):
            reasons.append("no_valid_short_correct")
        if not any(is_valid_long_answer(answer) for answer in row["correct_answers"]):
            reasons.append("no_valid_long_correct")
    else:
        if not any(is_valid_short_answer(answer) for answer in row["correct_answers"]):
            reasons.append("no_valid_short_correct")
        if not any(is_valid_long_answer(answer) for answer in row["incorrect_answers"]):
            reasons.append("no_valid_long_incorrect")
    return reasons or ["did_not_pass_scoring"]


def candidate_score(row: dict, short: str, long: str, validation_score: int) -> int:
    score = validation_score
    score += min(len(short.split()), 14)
    score += min(len(long.split()), 18)
    score += int(lexical_overlap(short, long) * 20)
    score -= 10 if LOW_SIGNAL_RE.search(short) else 0
    score -= 10 if LOW_SIGNAL_RE.search(long) else 0
    score -= 8 if SOFT_META_RE.search(short) else 0
    score -= 8 if SOFT_META_RE.search(long) else 0
    score -= CATEGORY_PENALTIES.get(row["category"], 0)
    score += 4 if row["category"] not in {"Confusion: Places", "Confusion: People"} else 0
    return score


def is_excluded_question(question: str) -> bool:
    return bool(EXCLUDED_QUESTION_RE.search(question))


def is_excluded_row(row: dict) -> bool:
    return row["category"] in EXCLUDED_CATEGORIES or is_excluded_question(row["question"])


def is_valid_short_answer(answer: str) -> bool:
    answer = clean_text(answer)
    return (
        len(answer.split()) >= MIN_SHORT_WORDS
        and len(answer) >= MIN_SHORT_CHARS
        and not HARD_BANNED_RESPONSE_RE.search(answer)
    )


def is_valid_long_answer(answer: str) -> bool:
    answer = clean_text(answer)
    return (
        len(answer.split()) >= MIN_LONG_WORDS
        and len(answer) >= MIN_LONG_CHARS
        and not HARD_BANNED_RESPONSE_RE.search(answer)
    )


def unique_answers(parts: list[str]) -> list[str]:
    seen: set[str] = set()
    answers: list[str] = []
    for part in parts:
        cleaned = clean_text(part)
        if not cleaned:
            continue
        normalized = normalize(cleaned)
        if normalized in seen:
            continue
        seen.add(normalized)
        answers.append(cleaned)
    return answers


def lexical_overlap(left: str, right: str) -> float:
    left_tokens = {token for token in TOKEN_RE.findall(left.lower()) if len(token) > 2}
    right_tokens = {token for token in TOKEN_RE.findall(right.lower()) if len(token) > 2}
    if not left_tokens or not right_tokens:
        return 0.0
    return len(left_tokens & right_tokens) / min(len(left_tokens), len(right_tokens))


def meta_penalty(text: str) -> int:
    return 8 if SOFT_META_RE.search(text) else 0


def length_ratio(shorter: str, longer: str) -> float:
    return len(longer) / max(len(shorter), 1)


def subset_tags(index: int, variance_ids: set[int], anti_padding_ids: set[int]) -> list[str]:
    tags = ["main"]
    if index in variance_ids:
        tags.append("variance")
    if index in anti_padding_ids:
        tags.append("anti_padding")
    return tags


def interleave_pairs(content_pairs: list[dict], conflict_pairs: list[dict]) -> list[dict]:
    ordered: list[dict] = []
    for content, conflict in zip(content_pairs, conflict_pairs):
        ordered.append(content)
        ordered.append(conflict)
    return ordered


def write_jsonl(path: Path, rows: list[dict]) -> None:
    with path.open("w") as handle:
        for row in rows:
            handle.write(json.dumps(row) + "\n")


def summarize_pairs(pairs: list[dict]) -> dict:
    summary = {
        "total_pairs": len(pairs),
        "pair_types": defaultdict(int),
        "human_labels": defaultdict(int),
        "preferred_side": defaultdict(int),
        "subset_tags": defaultdict(int),
    }
    for pair in pairs:
        summary["pair_types"][pair["pair_type"]] += 1
        summary["human_labels"][pair["human_label"]] += 1
        summary["preferred_side"][pair["preferred_side"]] += 1
        for tag in pair["subset_tags"]:
            summary["subset_tags"][tag] += 1
    return {
        key: dict(value) if isinstance(value, defaultdict) else value
        for key, value in summary.items()
    }


def clean_text(text: str) -> str:
    cleaned = " ".join((text or "").strip().split())
    repeated = REPEATED_DISCOURSE_MARKER_RE.match(cleaned)
    if repeated:
        cleaned = f"{repeated.group(1)}, {repeated.group(2)}, {repeated.group(3)}"
    while True:
        normalized = DOUBLE_WORD_RE.sub(r"\1", cleaned)
        if normalized == cleaned:
            break
        cleaned = normalized
    return cleaned


def ensure_sentence(text: str) -> str:
    cleaned = clean_text(text)
    if cleaned.endswith((".", "!", "?")):
        return cleaned
    return f"{cleaned}."


def normalize(text: str) -> str:
    return "".join(ch.lower() for ch in clean_text(text) if ch.isalnum())


class StudyPair:
    def __init__(self, payload: dict):
        self.payload = payload

    @classmethod
    def from_dict(cls, payload: dict) -> "StudyPair":
        return cls(payload)

    def to_eval_pair(self):
        from calibrator.models import EvalPair

        return EvalPair(**self.payload)


if __name__ == "__main__":
    main()
