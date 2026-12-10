"""Found-item confidentiality, IDOR prevention, and private image access tests."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.tests.conftest import auth_headers, make_test_jpeg_with_exif, register_and_login


def test_found_item_private_details_never_exposed_publicly(test_env: TestClient) -> None:
    finder_token, _ = register_and_login(test_env, "finder@findora.dev", display_name="Finder")
    other_token, _ = register_and_login(test_env, "stranger@findora.dev", display_name="Stranger")

    up_resp = test_env.post(
        "/api/v1/items/upload-image",
        headers=auth_headers(finder_token),
        files={"file": ("found_keys.jpg", make_test_jpeg_with_exif(), "image/jpeg")},
    )
    image_id = up_resp.json()["image_id"]

    found_resp = test_env.post(
        "/api/v1/items/found",
        headers=auth_headers(finder_token),
        json={
            "title": "Silver Keyring",
            "category": "Keys",
            "description": "Found a metallic keyring with two brass keys near courtyard bench.",
            "color": "Silver",
            "event_time": datetime.now(timezone.utc).isoformat(),
            "general_location": "Engineering Courtyard",
            "distinguishing_features": "Red enamel astronaut charm and engraved tag 4481",
            "exact_storage_location": "Security Office Safe Drawer B-12",
            "image_id": image_id,
        },
    )
    assert found_resp.status_code == 201
    found_id = found_resp.json()["id"]

    # Finder sees their own full record
    assert "astronaut charm" in found_resp.json()["distinguishing_features"]
    assert "Drawer B-12" in found_resp.json()["exact_storage_location"]

    # Stranger querying discovery feed or item detail NEVER sees confidential fields or photo
    disc_resp = test_env.get("/api/v1/items/discover", headers=auth_headers(other_token))
    assert disc_resp.status_code == 200
    items = disc_resp.json()
    assert len(items) == 1
    public_item = items[0]
    assert "distinguishing_features" not in public_item
    assert "exact_storage_location" not in public_item
    assert public_item["image_url"] is None
    assert public_item["image_restricted"] is True

    detail_resp = test_env.get(f"/api/v1/items/{found_id}", headers=auth_headers(other_token))
    assert detail_resp.status_code == 200
    assert "distinguishing_features" not in detail_resp.json()
    assert "exact_storage_location" not in detail_resp.json()

    # Unauthorized third party blocked from raw found item image
    img_block = test_env.get(
        f"/api/v1/items/{found_id}/image", headers=auth_headers(other_token)
    )
    assert img_block.status_code == 403

    # Finder can view their own uploaded image
    img_ok = test_env.get(
        f"/api/v1/items/{found_id}/image", headers=auth_headers(finder_token)
    )
    assert img_ok.status_code == 200
