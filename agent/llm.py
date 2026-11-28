"""LLM client with automatic failover: OpenRouter → Gemini → offline (caller heuristics)."""

from __future__ import annotations

import json
import logging
import os
import re
from typing import Any

import httpx

log = logging.getLogger("gigbid.llm")

OPENROUTER_URL = os.getenv("OPENROUTER_BASE_URL", "https://openrouter.ai/api/v1")
DEFAULT_OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "qwen/qwen-2.5-7b-instruct")
DEFAULT_GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

# Last successful / attempted provider (for UI / debug)
_LAST_PROVIDER: str | None = None


class LLMUnavailable(RuntimeError):
    """Both cloud providers failed or no keys — use offline heuristics."""


def last_provider() -> str | None:
    return _LAST_PROVIDER


def has_llm_key() -> bool:
    return bool(_openrouter_key() or _gemini_key())


def _openrouter_key() -> str:
    return (os.getenv("OPENROUTER_API_KEY") or "").strip()


def _gemini_key() -> str:
    return (os.getenv("GEMINI_API_KEY") or "").strip()


def resolve_model(explicit: str | None = None) -> str:
    """UI Settings dropdown → SQLite setting → env → default (OpenRouter id)."""
    if explicit:
        return explicit
    try:
        from apps.api.db import get_setting

        saved = get_setting("llm_model")
        if saved:
            return str(saved)
    except Exception:  # noqa: BLE001
        pass
    return os.getenv("OPENROUTER_MODEL", DEFAULT_OPENROUTER_MODEL)


def _is_rate_or_transient(exc: BaseException, status: int | None = None) -> bool:
    code = status
    if code is None and isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
    if code in {408, 429, 500, 502, 503, 504}:
        return True
    msg = str(exc).lower()
    needles = (
        "rate",
        "quota",
        "limit",
        "timeout",
        "temporar",
        "unavailable",
        "overloaded",
        "resource_exhausted",
        "connect",
        "network",
    )
    return any(n in msg for n in needles)


def _provider_order() -> list[str]:
    """Default: OpenRouter then Gemini. Override with LLM_PRIMARY=gemini|openrouter."""
    primary = (os.getenv("LLM_PRIMARY") or "openrouter").strip().lower()
    if primary.startswith("gem"):
        order = ["gemini", "openrouter"]
    else:
        order = ["openrouter", "gemini"]
    # Only keep providers that have keys
    out: list[str] = []
    for name in order:
        if name == "openrouter" and _openrouter_key():
            out.append(name)
        elif name == "gemini" and _gemini_key():
            out.append(name)
    return out


async def _chat_openrouter(
    messages: list[dict[str, str]],
    *,
    model: str | None,
    temperature: float,
    max_tokens: int,
) -> str:
    api_key = _openrouter_key()
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY not set")
    payload = {
        "model": resolve_model(model),
        "messages": messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
    }
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://gigbid.local",
        "X-Title": "GigBid",
    }
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(f"{OPENROUTER_URL}/chat/completions", json=payload, headers=headers)
        if resp.status_code >= 400:
            raise httpx.HTTPStatusError(
                f"OpenRouter HTTP {resp.status_code}: {resp.text[:300]}",
                request=resp.request,
                response=resp,
            )
        data = resp.json()
        return data["choices"][0]["message"]["content"]


def _messages_to_gemini(messages: list[dict[str, str]]) -> tuple[str | None, list[dict[str, Any]]]:
    system_bits: list[str] = []
    contents: list[dict[str, Any]] = []
    for m in messages:
        role = (m.get("role") or "user").lower()
        text = m.get("content") or ""
        if role == "system":
            system_bits.append(text)
            continue
        g_role = "model" if role == "assistant" else "user"
        contents.append({"role": g_role, "parts": [{"text": text}]})
    if not contents:
        contents = [{"role": "user", "parts": [{"text": "Hello"}]}]
    system = "\n\n".join(system_bits) if system_bits else None
    return system, contents


async def _chat_gemini(
    messages: list[dict[str, str]],
    *,
    temperature: float,
    max_tokens: int,
) -> str:
    api_key = _gemini_key()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set")
    model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
    system, contents = _messages_to_gemini(messages)
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )
    body: dict[str, Any] = {
        "contents": contents,
        "generationConfig": {
            "temperature": temperature,
            "maxOutputTokens": max_tokens,
        },
    }
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(url, json=body)
        if resp.status_code >= 400:
            raise httpx.HTTPStatusError(
                f"Gemini HTTP {resp.status_code}: {resp.text[:300]}",
                request=resp.request,
                response=resp,
            )
        data = resp.json()
        candidates = data.get("candidates") or []
        if not candidates:
            raise RuntimeError(f"Gemini empty response: {data!r}"[:400])
        parts = (((candidates[0] or {}).get("content") or {}).get("parts")) or []
        text = "".join(p.get("text") or "" for p in parts if isinstance(p, dict))
        if not text.strip():
            raise RuntimeError("Gemini returned no text")
        return text


async def chat(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    temperature: float = 0.2,
    max_tokens: int = 1200,
) -> str:
    """Try OpenRouter then Gemini. Raises LLMUnavailable if both fail / no keys."""
    global _LAST_PROVIDER
    order = _provider_order()
    if not order:
        _LAST_PROVIDER = "offline"
        raise LLMUnavailable("No OPENROUTER_API_KEY or GEMINI_API_KEY set")

    errors: list[str] = []
    for name in order:
        try:
            if name == "openrouter":
                text = await _chat_openrouter(
                    messages, model=model, temperature=temperature, max_tokens=max_tokens
                )
            else:
                text = await _chat_gemini(
                    messages, temperature=temperature, max_tokens=max_tokens
                )
            _LAST_PROVIDER = name
            log.info("llm ok via %s", name)
            return text
        except Exception as exc:  # noqa: BLE001
            status = None
            if isinstance(exc, httpx.HTTPStatusError):
                status = exc.response.status_code
            errors.append(f"{name}: {exc}")
            log.warning(
                "llm provider %s failed (status=%s, transient=%s): %s",
                name,
                status,
                _is_rate_or_transient(exc, status),
                exc,
            )
            continue

    _LAST_PROVIDER = "offline"
    raise LLMUnavailable("All LLM providers failed → offline. " + " | ".join(errors)[:500])


def chat_sync(messages: list[dict[str, str]], **kwargs: Any) -> str:
    """Sync wrapper — same failover chain."""
    import asyncio

    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        loop = None
    if loop and loop.is_running():
        # Avoid nest issues: run in a fresh loop in a thread if needed
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
            return pool.submit(
                lambda: asyncio.run(
                    chat(
                        messages,
                        model=kwargs.get("model"),
                        temperature=kwargs.get("temperature", 0.2),
                        max_tokens=kwargs.get("max_tokens", 1200),
                    )
                )
            ).result()
    return asyncio.run(
        chat(
            messages,
            model=kwargs.get("model"),
            temperature=kwargs.get("temperature", 0.2),
            max_tokens=kwargs.get("max_tokens", 1200),
        )
    )


def extract_json(text: str) -> Any:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{[\s\S]*\}|\[[\s\S]*\]", text)
    if match:
        return json.loads(match.group(0))
    raise ValueError("No JSON found in model output")


def load_prompt(name: str) -> str:
    path = os.path.join(os.path.dirname(__file__), "prompts", f"{name}.md")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return f.read()
    return f"You are the {name} node for GigBid."
