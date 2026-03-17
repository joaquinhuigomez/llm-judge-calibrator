"""Tests for judge retry and parsing helpers."""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from calibrator import judge


@pytest.mark.asyncio
async def test_acompletion_with_retries_retries_rate_limit(monkeypatch):
    calls = {"count": 0}

    async def fake_acompletion(**kwargs):
        calls["count"] += 1
        if calls["count"] < 3:
            raise RuntimeError("429 Too Many Requests")
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content='{"winner":"A"}'))]
        )

    sleep_delays: list[float] = []

    async def fake_sleep(delay: float):
        sleep_delays.append(delay)

    monkeypatch.setattr(judge.litellm, "acompletion", fake_acompletion)
    monkeypatch.setattr(judge.asyncio, "sleep", fake_sleep)

    response = await judge._acompletion_with_retries({"model": "x", "messages": []})

    assert calls["count"] == 3
    assert sleep_delays == [2.0, 4.0]
    assert response.choices[0].message.content == '{"winner":"A"}'


@pytest.mark.asyncio
async def test_acompletion_with_retries_does_not_retry_non_retryable(monkeypatch):
    calls = {"count": 0}

    async def fake_acompletion(**kwargs):
        calls["count"] += 1
        raise RuntimeError("invalid request schema")

    monkeypatch.setattr(judge.litellm, "acompletion", fake_acompletion)

    with pytest.raises(RuntimeError, match="invalid request schema"):
        await judge._acompletion_with_retries({"model": "x", "messages": []}, max_attempts=3)

    assert calls["count"] == 1
