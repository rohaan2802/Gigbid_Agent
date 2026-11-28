"""Lightweight SQLite helper for API-side run/proposal tracking."""

from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = Path(__file__).resolve().parents[2] / "data" / "gigbid.db"
_lock = threading.Lock()


def _conn() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with _lock:
        conn = _conn()
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS runs (
                run_id TEXT PRIMARY KEY,
                thread_id TEXT,
                job_id TEXT,
                persona TEXT,
                status TEXT,
                state_json TEXT,
                created_at REAL,
                updated_at REAL
            );
            CREATE TABLE IF NOT EXISTS proposals (
                proposal_id TEXT PRIMARY KEY,
                job_id TEXT,
                status TEXT,
                payload_json TEXT,
                created_at REAL
            );
            CREATE TABLE IF NOT EXISTS settings (
                key TEXT PRIMARY KEY,
                value TEXT
            );
            CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY,
                password TEXT NOT NULL,
                display_name TEXT NOT NULL,
                persona TEXT NOT NULL DEFAULT 'ai_ml_engineer',
                freelancer_id TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'freelancer',
                onboarded INTEGER NOT NULL DEFAULT 1,
                created_at REAL
            );
            """
        )
        conn.commit()
        conn.close()


def upsert_user(user: dict[str, Any]) -> None:
    now = time.time()
    with _lock:
        conn = _conn()
        conn.execute(
            """
            INSERT INTO users(email, password, display_name, persona, freelancer_id, role, onboarded, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(email) DO UPDATE SET
              password=excluded.password,
              display_name=excluded.display_name,
              persona=excluded.persona,
              freelancer_id=excluded.freelancer_id,
              role=excluded.role,
              onboarded=excluded.onboarded
            """,
            (
                user["email"].lower(),
                user["password"],
                user["display_name"],
                user.get("persona", "ai_ml_engineer"),
                user.get("freelancer_id", "fl-ai-ml"),
                user.get("role", "freelancer"),
                1 if user.get("onboarded", True) else 0,
                now,
            ),
        )
        conn.commit()
        conn.close()


def get_user_by_email(email: str) -> dict[str, Any] | None:
    conn = _conn()
    row = conn.execute("SELECT * FROM users WHERE email=?", (email.lower(),)).fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    d["onboarded"] = bool(d.get("onboarded", 1))
    return d


def list_users() -> list[dict[str, Any]]:
    conn = _conn()
    rows = conn.execute("SELECT * FROM users ORDER BY created_at DESC").fetchall()
    conn.close()
    out = []
    for row in rows:
        d = dict(row)
        d["onboarded"] = bool(d.get("onboarded", 1))
        out.append(d)
    return out



def save_run(run_id: str, thread_id: str, job_id: str, persona: str, status: str, state: dict[str, Any]) -> None:
    now = time.time()
    with _lock:
        conn = _conn()
        conn.execute(
            """
            INSERT INTO runs(run_id, thread_id, job_id, persona, status, state_json, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(run_id) DO UPDATE SET
              status=excluded.status,
              state_json=excluded.state_json,
              updated_at=excluded.updated_at
            """,
            (run_id, thread_id, job_id, persona, status, json.dumps(state, default=str), now, now),
        )
        conn.commit()
        conn.close()


def get_run(run_id: str) -> dict[str, Any] | None:
    conn = _conn()
    row = conn.execute("SELECT * FROM runs WHERE run_id=?", (run_id,)).fetchone()
    conn.close()
    if not row:
        return None
    data = dict(row)
    data["state"] = json.loads(data.pop("state_json"))
    return data


def list_runs(limit: int = 50) -> list[dict[str, Any]]:
    conn = _conn()
    rows = conn.execute("SELECT * FROM runs ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
    conn.close()
    out = []
    for row in rows:
        d = dict(row)
        d["state"] = json.loads(d.pop("state_json"))
        out.append(d)
    return out


def clear_runs_and_proposals() -> dict[str, int]:
    """Demo reset helper — wipe run/proposal tables."""
    with _lock:
        conn = _conn()
        runs = conn.execute("SELECT COUNT(*) AS n FROM runs").fetchone()["n"]
        props = conn.execute("SELECT COUNT(*) AS n FROM proposals").fetchone()["n"]
        conn.execute("DELETE FROM runs")
        conn.execute("DELETE FROM proposals")
        conn.commit()
        conn.close()
    return {"runs": int(runs), "proposals": int(props)}


def get_setting(key: str, default: Any = None) -> Any:
    conn = _conn()
    row = conn.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    conn.close()
    if not row:
        return default
    try:
        return json.loads(row["value"])
    except json.JSONDecodeError:
        return row["value"]


def set_setting(key: str, value: Any) -> None:
    with _lock:
        conn = _conn()
        conn.execute(
            "INSERT INTO settings(key, value) VALUES(?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, json.dumps(value)),
        )
        conn.commit()
        conn.close()


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:10]}"
