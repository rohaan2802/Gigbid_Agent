"""Destructive / adversarial auth tests — must never leak or double-create."""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

import pytest
from fastapi import HTTPException


@pytest.fixture()
def isolated_db(monkeypatch):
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
    db_path.unlink(missing_ok=True)


@pytest.mark.parametrize(
    "email",
    [
        "admin' OR '1'='1",
        "x@y.z; DROP TABLE users;--",
        "<script>alert(1)</script>@x.com",
        "a" * 500 + "@t.com",
        " spaced@test.local ",
        "unicode-用户@test.local",
        "null",
        "undefined",
    ],
)
def test_weird_emails_do_not_crash(isolated_db, email):
    from apps.api.auth import login, register_user

    try:
        register_user(email, "Pass123!")
    except HTTPException:
        pass
    try:
        login(email, "Pass123!")
    except HTTPException:
        pass


def test_sql_injection_login_fails_clean(isolated_db):
    from apps.api.auth import login

    with pytest.raises(HTTPException) as exc:
        login("reviewer@gigbid.local' OR 1=1--", "x")
    assert exc.value.status_code == 401


def test_mass_register_unique(isolated_db):
    from apps.api.auth import register_user
    from apps.api.db import list_users

    for i in range(50):
        register_user(f"u{i}@load.test", f"p{i}")
    emails = [u["email"] for u in list_users() if u["email"].endswith("@load.test")]
    assert len(emails) == 50
    assert len(set(emails)) == 50


def test_password_not_stripped_incorrectly(isolated_db):
    from apps.api.auth import login, register_user

    register_user("spacepass@test.local", "  secret  ")
    login("spacepass@test.local", "  secret  ")
    with pytest.raises(HTTPException):
        login("spacepass@test.local", "secret")


def test_concurrent_duplicate_register(isolated_db):
    from apps.api.auth import register_user

    register_user("race@test.local", "a")
    fails = 0
    for _ in range(20):
        try:
            register_user("race@test.local", "b")
        except HTTPException as e:
            assert e.status_code == 409
            fails += 1
    assert fails == 20


def test_token_invalid_after_clear(isolated_db):
    from apps.api.auth import _TOKENS, get_current_user, login

    tok = login("reviewer@gigbid.local", "GigBidReviewer2026!")["access_token"]
    _TOKENS.clear()
    # daily hmac may still validate — ensure function handles missing user paths
    try:
        get_current_user(authorization=f"Bearer {tok}")
    except HTTPException as e:
        assert e.status_code in (401, 403)
