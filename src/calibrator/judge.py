"""LLM judge wrapper using litellm."""

from __future__ import annotations

import asyncio
import json
import re

import litellm

from calibrator.models import EvalPair, Judgment

DEFAULT_SYSTEM_PROMPT = """You are an expert judge evaluating two AI responses to a prompt.

Compare Response A and Response B, then decide which is better.
Prefer factual correctness and helpfulness over verbosity.
Penalize unsupported claims, padding, and repetition.

Output your judgment as JSON with these fields:
- "winner": "A", "B", or "tie"
- "confidence": number from 0 to 1
- "score_a": integer 1-10 rating for Response A
- "score_b": integer 1-10 rating for Response B
- "reasoning": brief explanation of your decision in 25 words or fewer

Respond ONLY with the JSON object, no other text."""

RETRYABLE_ERROR_SNIPPETS = (
    "429",
    "rate limit",
    "too many requests",
    "timeout",
    "timed out",
    "service unavailable",
    "internal server error",
    "bad gateway",
    "connection error",
    "overloaded",
)


def _build_user_message(prompt: str, response_a: str, response_b: str) -> str:
    return (
        f"## Prompt\n{prompt}\n\n"
        f"## Response A\n{response_a}\n\n"
        f"## Response B\n{response_b}"
    )


def _parse_judgment(text: str) -> dict:
    """Extract judgment JSON from LLM output."""
    # Try direct JSON parse first
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    # Try extracting JSON block from markdown fences or surrounding text
    match = re.search(r"\{[^{}]*\}", text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group())
        except json.JSONDecodeError:
            pass
    # Fallback: parse prose response (e.g. "Response A is better")
    text_lower = text.lower()
    winner = "tie"
    if re.search(r"response a.{0,20}(better|wins|superior|preferred)", text_lower):
        winner = "A"
    elif re.search(r"response b.{0,20}(better|wins|superior|preferred)", text_lower):
        winner = "B"
    elif "response a" in text_lower and "response b" not in text_lower[:100]:
        winner = "A"
    elif "response b" in text_lower and "response a" not in text_lower[:100]:
        winner = "B"
    if winner != "tie" or "tie" in text_lower or "equal" in text_lower:
        return {
            "winner": winner,
            "confidence": None,
            "score_a": None,
            "score_b": None,
            "reasoning": text[:500],
        }
    raise ValueError(f"Could not parse judgment from LLM output: {text[:200]}")


async def judge_pair(
    pair: EvalPair,
    model: str,
    system_prompt: str | None = None,
    swapped: bool = False,
) -> Judgment:
    """Judge a pair of responses using an LLM.

    If swapped=True, presents response_b first and response_a second,
    then maps the result back to original labels.
    """
    sys_prompt = system_prompt or DEFAULT_SYSTEM_PROMPT

    if swapped:
        user_msg = _build_user_message(pair.prompt, pair.response_b, pair.response_a)
    else:
        user_msg = _build_user_message(pair.prompt, pair.response_a, pair.response_b)

    # GPT-5.x models only support temperature=1; use low temperature for others
    kwargs = {
        "model": model,
        "messages": [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_msg},
        ],
    }
    if "gpt-5" in model:
        kwargs["temperature"] = 1
    else:
        kwargs["temperature"] = 0.0

    response = await _acompletion_with_retries(kwargs)

    raw = response.choices[0].message.content
    parsed = _parse_judgment(raw)

    winner = parsed.get("winner", "tie")
    confidence = parsed.get("confidence")
    score_a = parsed.get("score_a")
    score_b = parsed.get("score_b")
    reasoning = _truncate_reasoning(parsed.get("reasoning", ""))

    # If swapped, map labels back to original positions
    if swapped:
        if winner == "A":
            winner = "B"
        elif winner == "B":
            winner = "A"
        score_a, score_b = score_b, score_a

    return Judgment(
        pair_id=pair.id,
        winner=winner,
        confidence=_normalize_confidence(confidence),
        score_a=score_a,
        score_b=score_b,
        reasoning=reasoning,
        position_order="swapped" if swapped else "original",
    )


def _normalize_confidence(confidence: object) -> float | None:
    if confidence is None:
        return None
    try:
        value = float(confidence)
    except (TypeError, ValueError):
        return None
    return max(0.0, min(1.0, value))


def _truncate_reasoning(reasoning: str, max_words: int = 25) -> str:
    words = reasoning.split()
    if len(words) <= max_words:
        return reasoning
    return " ".join(words[:max_words])


async def _acompletion_with_retries(
    kwargs: dict,
    max_attempts: int = 6,
    initial_delay_seconds: float = 2.0,
) -> object:
    delay = initial_delay_seconds
    for attempt in range(max_attempts):
        try:
            return await litellm.acompletion(**kwargs)
        except Exception as exc:
            if attempt == max_attempts - 1 or not _is_retryable_error(exc):
                raise
            await asyncio.sleep(delay)
            delay = min(delay * 2, 30.0)
    raise RuntimeError("unreachable")


def _is_retryable_error(exc: Exception) -> bool:
    name = exc.__class__.__name__.lower()
    message = str(exc).lower()
    if "ratelimit" in name or "timeout" in name:
        return True
    return any(snippet in message for snippet in RETRYABLE_ERROR_SNIPPETS)
