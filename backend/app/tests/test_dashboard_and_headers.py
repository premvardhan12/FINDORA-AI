"""Dashboard real-data analytics, health check, and security headers tests."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.tests.conftest import auth_headers, register_and_login


def test_health_and_security_headers(test_env: TestClient) -> None:
    resp = test_env.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"
    assert resp.headers.get("x-content-type-options") == "nosniff"
    assert resp.headers.get("x-frame-options") == "DENY"
    assert resp.headers.get("referrer-policy") == "strict-origin-when-cross-origin"


def test_dashboard_analytics_uses_real_database_counts(test_env: TestClient) -> None:
    token, _ = register_and_login(test_env, "analytics@findora.dev")

    empty_dash = test_env.get("/api/v1/dashboard/analytics", headers=auth_headers(token))
    assert empty_dash.status_code == 200
    assert empty_dash.json()["total_lost_reports"] == 0
    assert empty_dash.json()["total_found_reports"] == 0

    test_env.post(
        "/api/v1/items/lost",
        headers=auth_headers(token),
        json={
            "title": "Blue Umbrella",
            "category": "Other",
            "description": "Compact foldable blue umbrella left near auditorium.",
            "color": "Blue",
            "event_time": datetime.now(timezone.utc).isoformat(),
            "general_location": "Main Auditorium",
        },
    )

    updated_dash = test_env.get("/api/v1/dashboard/analytics", headers=auth_headers(token))
    assert updated_dash.status_code == 200
    data = updated_dash.json()
    assert data["total_lost_reports"] == 1
    assert data["total_found_reports"] == 0
    assert len(data["recent_reports"]) == 1
    assert data["system_capabilities"]["gemini_configured"] is False
