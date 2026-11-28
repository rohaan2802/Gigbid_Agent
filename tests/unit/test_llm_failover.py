"""Provider order + failover helpers (no live network)."""

from __future__ import annotations

import agent.llm as llm


def test_provider_order_openrouter_first(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("GEMINI_API_KEY", "gem-test")
    monkeypatch.delenv("LLM_PRIMARY", raising=False)
    assert llm._provider_order() == ["openrouter", "gemini"]


def test_provider_order_gemini_primary(monkeypatch):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-or-test")
    monkeypatch.setenv("GEMINI_API_KEY", "gem-test")
    monkeypatch.setenv("LLM_PRIMARY", "gemini")
    assert llm._provider_order() == ["gemini", "openrouter"]


def test_provider_order_only_gemini(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "gem-test")
    assert llm._provider_order() == ["gemini"]


def test_provider_order_none(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert llm._provider_order() == []


def test_rate_detection():
    assert llm._is_rate_or_transient(RuntimeError("RESOURCE_EXHAUSTED quota"), None)
    assert llm._is_rate_or_transient(RuntimeError("ok"), 429)
    assert not llm._is_rate_or_transient(RuntimeError("invalid api key"), 401)
