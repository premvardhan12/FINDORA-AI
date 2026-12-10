"""Shared pytest fixtures for FINDORA AI backend tests."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Generator

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import Settings, get_settings
from app.main import create_app
from app.security.rate_limit import rate_limiter
from app.services.media_store import LocalPrivateMediaStore, get_media_store
from app.services.repository import SqliteDevRepository, get_repository


@pytest.fixture()
def test_env(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Generator[TestClient, None, None]:
    """Provide an isolated FastAPI TestClient backed by a fresh SQLite DB and upload dir."""
    rate_limiter.reset()
    db_path = tmp_path / "test_findora.sqlite3"
    uploads_dir = tmp_path / "uploads"

    settings = Settings(
        environment="test",
        auth_backend="local_dev",
        storage_backend="local_dev",
        media_backend="local_dev",
        local_jwt_secret="test-only-super-secret-key-at-least-32-bytes-long",
        gemini_api_key="",
        gemini_model="gemini-2.5-flash",
        local_data_dir=str(tmp_path),
        local_uploads_dir=str(uploads_dir),
        rate_limit_requests_per_minute=200,
        rate_limit_upload_per_minute=50,
    )
    repo = SqliteDevRepository(str(db_path))
    media = LocalPrivateMediaStore(str(uploads_dir))

    app = create_app(settings_override=settings)
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[get_repository] = lambda: repo
    app.dependency_overrides[get_media_store] = lambda: media

    with TestClient(app) as client:
        yield client

    app.dependency_overrides.clear()
    rate_limiter.reset()


def register_and_login(
    client: TestClient,
    email: str,
    password: str = "Str0ngPass!2026",
    display_name: str = "Test User",
) -> tuple[str, dict]:
    resp = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": password, "display_name": display_name},
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return data["access_token"], data["user"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def make_test_jpeg_with_exif(color: tuple[int, int, int] = (20, 20, 25)) -> bytes:
    """Create a real JPEG containing EXIF GPS/Camera metadata to test EXIF stripping."""
    img = Image.new("RGB", (320, 240), color=color)
    exif = Image.Exif()
    exif[0x010F] = "SecretCameraMake"  # Make
    exif[0x0110] = "SecretModelX"      # Model
    exif[0x0131] = "GPS-Tag-Test"
    buf = io.BytesIO()
    img.save(buf, format="JPEG", exif=exif.tobytes())
    return buf.getvalue()
