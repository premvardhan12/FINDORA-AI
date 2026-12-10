"""Input sanitization, file validation, and EXIF metadata stripping tests."""

from __future__ import annotations

import io
from datetime import datetime, timezone

from fastapi.testclient import TestClient
from PIL import Image

from app.tests.conftest import auth_headers, make_test_jpeg_with_exif, register_and_login


def test_image_upload_rejects_executable_and_svg(test_env: TestClient) -> None:
    token, _ = register_and_login(test_env, "uploader@findora.dev")

    exe_resp = test_env.post(
        "/api/v1/items/upload-image",
        headers=auth_headers(token),
        files={"file": ("malware.png", b"MZ\x90\x00\x03\x00\x00\x00", "image/png")},
    )
    assert exe_resp.status_code == 415

    svg_resp = test_env.post(
        "/api/v1/items/upload-image",
        headers=auth_headers(token),
        files={
            "file": (
                "evil.svg",
                b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>',
                "image/svg+xml",
            )
        },
    )
    assert svg_resp.status_code == 415


def test_valid_image_upload_strips_exif_metadata(test_env: TestClient) -> None:
    token, _ = register_and_login(test_env, "exifuser@findora.dev")
    raw_with_exif = make_test_jpeg_with_exif()

    with Image.open(io.BytesIO(raw_with_exif)) as original:
        assert len(original.getexif()) > 0

    up_resp = test_env.post(
        "/api/v1/items/upload-image",
        headers=auth_headers(token),
        files={"file": ("phone.jpg", raw_with_exif, "image/jpeg")},
    )
    assert up_resp.status_code == 201, up_resp.text
    image_id = up_resp.json()["image_id"]
    assert up_resp.json()["exif_stripped"] is True

    # Attach to a lost item and retrieve via authorized endpoint
    create_resp = test_env.post(
        "/api/v1/items/lost",
        headers=auth_headers(token),
        json={
            "title": "Black Phone",
            "category": "Electronics",
            "description": "Lost smartphone in matte black protective bumper case.",
            "brand": "Pixel",
            "color": "Black",
            "event_time": datetime.now(timezone.utc).isoformat(),
            "general_location": "Science Atrium",
            "image_id": image_id,
        },
    )
    assert create_resp.status_code == 201
    item_id = create_resp.json()["id"]

    img_resp = test_env.get(f"/api/v1/items/{item_id}/image", headers=auth_headers(token))
    assert img_resp.status_code == 200
    assert b"SecretCameraMake" not in img_resp.content
    assert b"SecretModelX" not in img_resp.content
    with Image.open(io.BytesIO(img_resp.content)) as clean_img:
        assert len(clean_img.getexif()) == 0


def test_xss_tags_sanitized_and_bad_ids_blocked(test_env: TestClient) -> None:
    token, _ = register_and_login(test_env, "xss@findora.dev")
    resp = test_env.post(
        "/api/v1/items/lost",
        headers=auth_headers(token),
        json={
            "title": "<script>alert(1)</script>Navy Backpack",
            "category": "Bags",
            "description": "<img src=x onerror=alert(1)>Canvas backpack with laptop sleeve.",
            "color": "Blue",
            "event_time": datetime.now(timezone.utc).isoformat(),
            "general_location": "North Library",
        },
    )
    assert resp.status_code == 201
    data = resp.json()
    assert "<script>" not in data["title"]
    assert "<img" not in data["description"]
    assert "Navy Backpack" in data["title"]

    # Path traversal blocked
    trav = test_env.get("/api/v1/items/..%2Fetc%2Fpasswd", headers=auth_headers(token))
    assert trav.status_code in (400, 404)
