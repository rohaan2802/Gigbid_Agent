"""SQLite schema / CRUD edge cases."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest


@pytest.fixture()
def db_mod(monkeypatch):
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    import apps.api.db as db

    monkeypatch.setattr(db, "DB_PATH", Path(path))
    db.init_db()
    yield db
    Path(path).unlink(missing_ok=True)


def test_users_table_roundtrip(db_mod):
    db_mod.upsert_user(
        {
            "email": "a@b.co",
            "password": "x",
            "display_name": "A",
            "persona": "ai_ml_engineer",
            "freelancer_id": "fl-ai-ml",
            "role": "freelancer",
            "onboarded": True,
        }
    )
    row = db_mod.get_user_by_email("A@B.CO")
    assert row["display_name"] == "A"
    assert row["onboarded"] is True
    assert len(db_mod.list_users()) >= 1


def test_settings_roundtrip(db_mod):
    db_mod.set_setting("hourly_rate_usd", 55)
    assert db_mod.get_setting("hourly_rate_usd") == 55
    assert db_mod.get_setting("missing_key", default="d") == "d"


def test_run_persist(db_mod):
    db_mod.save_run(
        run_id="run-1",
        thread_id="t1",
        job_id="j1",
        persona="ai_ml_engineer",
        status="done",
        state={"ok": True},
    )
    got = db_mod.get_run("run-1")
    assert got is not None
    assert got["status"] == "done"
    assert got["state"]["ok"] is True
