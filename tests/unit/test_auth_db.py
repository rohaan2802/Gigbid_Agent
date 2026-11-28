"""Harsh auth + SQLite registration tests."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest
from fastapi import HTTPException


@pytest.fixture()
def isolated_db(monkeypatch):
    """Point apps.api.db at a fresh temp SQLite file and reset auth state."""
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    db_path = Path(path)

    import apps.api.db as db
    import apps.api.auth as auth

    monkeypatch.setattr(db, "DB_PATH", db_path)
    auth.USERS.clear()
    auth._TOKENS.clear()
    db.init_db()
    auth.ensure_auth_ready()
    yield db_path
    try:
        db_path.unlink(missing_ok=True)
    except OSError:
        pass


def test_seeded_builtin_users(isolated_db):
    import apps.api.auth as auth
    from apps.api.db import list_users

    emails = {u["email"] for u in list_users()}
    assert "reviewer@gigbid.local" in emails
    assert "i222327@nu.edu.pk" in emails
    assert auth._resolve_user("reviewer@gigbid.local")


def test_register_persists_and_login(isolated_db):
    from apps.api.auth import login, register_user
    from apps.api.db import get_user_by_email

    token = register_user("harsh@test.local", "Secret123!", display_name="Harsh")
    assert "access_token" in token
    row = get_user_by_email("harsh@test.local")
    assert row is not None
    assert row["display_name"] == "Harsh"
    assert login("harsh@test.local", "Secret123!")["access_token"]


def test_duplicate_register_409(isolated_db):
    from apps.api.auth import register_user

    register_user("dup@test.local", "pass")
    with pytest.raises(HTTPException) as exc:
        register_user("dup@test.local", "other")
    assert exc.value.status_code == 409
    assert "already exists" in str(exc.value.detail).lower()


def test_duplicate_default_student_email(isolated_db):
    from apps.api.auth import register_user

    with pytest.raises(HTTPException) as exc:
        register_user("i222327@nu.edu.pk", "anything")
    assert exc.value.status_code == 409


def test_case_insensitive_email(isolated_db):
    from apps.api.auth import register_user

    register_user("CaseUser@Test.Local", "p")
    with pytest.raises(HTTPException) as exc:
        register_user("caseuser@test.local", "p2")
    assert exc.value.status_code == 409


def test_empty_email_or_password_400(isolated_db):
    from apps.api.auth import register_user

    with pytest.raises(HTTPException) as exc:
        register_user("", "x")
    assert exc.value.status_code == 400
    with pytest.raises(HTTPException) as exc2:
        register_user("a@b.c", "")
    assert exc2.value.status_code == 400


def test_bad_login_401(isolated_db):
    from apps.api.auth import login

    with pytest.raises(HTTPException) as exc:
        login("nobody@test.local", "nope")
    assert exc.value.status_code == 401


def test_wrong_password_401(isolated_db):
    from apps.api.auth import login, register_user

    register_user("wp@test.local", "right")
    with pytest.raises(HTTPException) as exc:
        login("wp@test.local", "wrong")
    assert exc.value.status_code == 401
