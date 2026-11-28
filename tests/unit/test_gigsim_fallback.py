"""Marketplace works even when GigSim HTTP is down (local STORE fallback)."""

from __future__ import annotations

import pytest


@pytest.mark.asyncio
async def test_search_falls_back_to_local_store(monkeypatch):
    from agent.adapters.gigsim_adapter import GigSimAdapter

    mp = GigSimAdapter(base_url="http://127.0.0.1:9")  # nothing listening
    jobs = await mp.search_jobs("", limit=10)
    assert isinstance(jobs, list)
    assert len(jobs) >= 1
    assert "job_id" in jobs[0] or "title" in jobs[0]


@pytest.mark.asyncio
async def test_get_job_local(monkeypatch):
    from agent.adapters.gigsim_adapter import GigSimAdapter

    mp = GigSimAdapter(base_url="http://127.0.0.1:9")
    jobs = await mp.search_jobs("", limit=1)
    jid = jobs[0].get("job_id") or jobs[0].get("id")
    assert jid
    detail = await mp.get_job(jid)
    assert detail.get("job") or detail.get("title")
