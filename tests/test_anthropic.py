"""Regression tests for Anthropic content block handling."""

from types import SimpleNamespace

import anthropic
import pytest

from safeharbor import llm


def mock_anthropic(monkeypatch, content, stop_reason="end_turn"):
    response = SimpleNamespace(
        content=content,
        stop_reason=stop_reason,
    )

    client = SimpleNamespace(
        messages=SimpleNamespace(
            create=lambda **kwargs: response
        )
    )

    monkeypatch.setattr(
        anthropic,
        "Anthropic",
        lambda *args, **kwargs: client
    )


@pytest.fixture(autouse=True)
def clear_llm_cache():
    llm._call.cache_clear()
    yield
    llm._call.cache_clear()


def test_thinking_block_is_skipped(monkeypatch):
    mock_anthropic(monkeypatch, [
        SimpleNamespace(type="thinking"),
        SimpleNamespace(type="text", text='{"field":'),
        SimpleNamespace(type="text", text='"age"}'),
    ])

    result = llm._call(
        "anthropic", "test-model", "test prompt"
    )

    assert result == '{"field":"age"}'


def test_truncated_response_rejected(monkeypatch):
    mock_anthropic(
        monkeypatch,
        [SimpleNamespace(type="text", text='{"field":')],
        stop_reason="max_tokens"
    )

    with pytest.raises(ValueError, match="truncated"):
        llm._call(
            "anthropic", "test-model", "test prompt"
        )


def test_empty_response_rejected(monkeypatch):
    mock_anthropic(monkeypatch, [
        SimpleNamespace(type="thinking"),
    ])

    with pytest.raises(ValueError, match="no text content"):
        llm._call(
            "anthropic", "test-model", "test prompt"
        )
