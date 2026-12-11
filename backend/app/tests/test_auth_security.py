
"""Authentication, authorization, and production guardrail security tests."""

from __future__ import annotations

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.security.auth import verify_bearer_token
from app.tests.conftest import auth_headers, register_and_login


@pytest.mark.parametrize(
    "method,path",
    [
        ("GET", "/api/v1/auth/me"),
        ("GET", "/api/v1/items/mine"),
        ("GET", "/api/v1/items/discover"),
        ("GET", "/api/v1/matches"),
        ("POST", "/api/v1/matches/scan"),
        ("GET", "/api/v1/recovery"),
        ("GET", "/api/v1/notifications"),
        ("GET", "/api/v1/dashboard/analytics"),
    ],
)
def test_protected_endpoints_reject_unauthenticated_requests(
    test_env: TestClient, method: str, path: str
) -> None:
    resp = test_env.request(method, path)
    assert resp.status_code == 401


def test_register_login_and_invalid_credentials(test_env: TestClient) -> None:
    token, user = register_and_login(
        test_env, "alice@findora.dev", "Sup3rSecr3t!1", "Alice"
    )
    assert user["email"] == "alice@findora.dev"

    dup = test_env.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@findora.dev",
            "password": "Sup3rSecr3t!1",
            "display_name": "Alice2",
        },
    )
    assert dup.status_code == 409

    bad_login = test_env.post(
        "/api/v1/auth/login",
        json={"email": "alice@findora.dev", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    good_login = test_env.post(
        "/api/v1/auth/login",
        json={"email": "alice@findora.dev", "password": "Sup3rSecr3t!1"},
    )
    assert good_login.status_code == 200

    me = test_env.get(
        "/api/v1/auth/me",
        headers=auth_headers(token),
    )
    assert me.status_code == 200
    assert me.json()["uid"] == user["uid"]


def test_tampered_jwt_rejected(test_env: TestClient) -> None:
    resp = test_env.get(
        "/api/v1/auth/me",
        headers={"Authorization": "Bearer invalid.jwt.token"},
    )
    assert resp.status_code == 401


def test_production_forbids_local_dev_backends() -> None:
    with pytest.raises(ValueError, match="auth_backend='firebase'"):
        Settings(
            environment="production",
            auth_backend="local_dev",
            storage_backend="firestore",
            media_backend="firebase_storage",
        )


def test_firebase_id_token_verification_mocked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import firebase_admin.auth as fb_auth

    monkeypatch.setattr(
        "app.security.auth._ensure_firebase_app",
        lambda _s: object(),
    )
    monkeypatch.setattr(
        fb_auth,
        "verify_id_token",
        lambda token, check_revoked=False: {
            "uid": "fb_uid_999",
            "email": "verified@campus.edu",
            "email_verified": True,
            "name": "Firebase User",
        },
    )

    prod_settings = Settings(
        environment="production",
        auth_backend="firebase",
        storage_backend="firestore",
        media_backend="firebase_storage",
        cors_origins="https://findora.example.com",
    )

    user = verify_bearer_token("mock-firebase-id-token", prod_settings)

    assert user.uid == "fb_uid_999"
    assert user.email == "verified@campus.edu"
    assert user.auth_provider == "firebase"


def test_firebase_unverified_email_rejected(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import firebase_admin.auth as fb_auth

    monkeypatch.setattr(
        "app.security.auth._ensure_firebase_app",
        lambda _s: object(),
    )
    monkeypatch.setattr(
        fb_auth,
        "verify_id_token",
        lambda token, check_revoked=False: {
            "uid": "fb_uid_unverified",
            "email": "unverified@campus.edu",
            "email_verified": False,
        },
    )

    prod_settings = Settings(
        environment="production",
        auth_backend="firebase",
        storage_backend="firestore",
        media_backend="firebase_storage",
        cors_origins="https://findora.example.com",
    )

    with pytest.raises(HTTPException) as exc_info:
        verify_bearer_token("mock-unverified-token", prod_settings)

    assert exc_info.value.status_code == 401
    assert "Email verification is required" in exc_info.value.detail
