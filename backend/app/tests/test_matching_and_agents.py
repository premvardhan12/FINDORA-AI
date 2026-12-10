"""Hybrid AI matching engine, score validation guardrails, and agent workflow tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from fastapi.testclient import TestClient

from app.services.gemini_service import (
    GeminiItemAnalysisOutput,
    GeminiPairMatchOutput,
    GeminiService,
)
from app.tests.conftest import auth_headers, register_and_login


def test_mocked_gemini_hybrid_matching_and_guardrails(
    test_env: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Mock GeminiService cleanly without calling paid external APIs
    monkeypatch.setattr(GeminiService, "is_configured", property(lambda self: True))
    monkeypatch.setattr(
        GeminiService,
        "analyze_item",
        lambda self, **kwargs: GeminiItemAnalysisOutput(
            detected_object=str(kwargs.get("title")),
            visual_attributes=["matte finish", "wireless charging case"],
            dominant_colors=["Black"],
            brand_guess="Sony",
            condition_notes="Good condition",
            summary="Detected wireless earbuds case matching metadata.",
        ),
    )
    monkeypatch.setattr(
        GeminiService,
        "compare_items",
        lambda self, lost_public, found_public, lost_image=None, found_image=None: GeminiPairMatchOutput(
            visual_similarity="high",
            semantic_similarity="high",
            ai_raw_confidence=94,
            matching_characteristics=["Both describe black Sony wireless earbuds"],
            differences=["Minor phrasing variance"],
            reasoning="High visual and semantic overlap between lost and found reports.",
        ),
    )
    monkeypatch.setattr(
        GeminiService,
        "generate_verification_questions",
        lambda self, **kwargs: [
            "What sticker or mark is on the inside lid?",
            "Which ear tip size or accessory is attached?",
        ],
    )

    owner_token, _ = register_and_login(test_env, "owner@findora.dev", display_name="Owner")
    finder_token, _ = register_and_login(test_env, "finder2@findora.dev", display_name="Finder")

    now = datetime.now(timezone.utc)
    lost_resp = test_env.post(
        "/api/v1/items/lost",
        headers=auth_headers(owner_token),
        json={
            "title": "Sony Wireless Earbuds",
            "category": "Electronics",
            "description": "Lost matte black Sony WF-1000XM5 wireless earbuds charging case near library.",
            "brand": "Sony",
            "color": "Black",
            "event_time": (now - timedelta(hours=3)).isoformat(),
            "general_location": "Central Library 2nd Floor",
        },
    )
    assert lost_resp.status_code == 201

    found_resp = test_env.post(
        "/api/v1/items/found",
        headers=auth_headers(finder_token),
        json={
            "title": "Black Sony Earbuds Case",
            "category": "Electronics",
            "description": "Found matte black Sony wireless earbuds case by study tables.",
            "brand": "Sony",
            "color": "Black",
            "event_time": (now - timedelta(hours=1)).isoformat(),
            "general_location": "Central Library Reading Room",
            "distinguishing_features": "Tiny gold star sticker inside lid and green silicone ring",
            "exact_storage_location": "Library Lost & Found Locker 3",
        },
    )
    assert found_resp.status_code == 201

    matches_resp = test_env.get("/api/v1/matches", headers=auth_headers(owner_token))
    assert matches_resp.status_code == 200
    matches = matches_resp.json()
    assert len(matches) == 1
    m = matches[0]
    assert m["ai_mode"] == "gemini_hybrid"
    assert m["confidence_score"] >= 75
    assert m["match_status"] in ("strong_match", "potential_match")
    assert m["recommended_action"] == "request_owner_verification"
    assert len(m["verification_questions"]) == 2
    assert len(m["agent_trace"]) >= 2
    # Ensure confidential details did NOT leak into match reasoning or questions
    assert "gold star" not in m["reasoning"].lower()
    assert "locker 3" not in m["reasoning"].lower()

    # Owner received POTENTIAL_MATCH notification
    notifs = test_env.get("/api/v1/notifications", headers=auth_headers(owner_token)).json()
    assert notifs["unread_count"] >= 1
    assert any(n["type"] == "potential_match" for n in notifs["items"])


def test_application_caps_hallucinated_ai_score_on_category_mismatch(
    test_env: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Even if Gemini hallucinated 99% confidence, mismatched categories must cap score low
    monkeypatch.setattr(GeminiService, "is_configured", property(lambda self: True))
    monkeypatch.setattr(
        GeminiService,
        "compare_items",
        lambda self, *args, **kwargs: GeminiPairMatchOutput(
            visual_similarity="high",
            semantic_similarity="high",
            ai_raw_confidence=99,
            matching_characteristics=["Hallucinated match"],
            differences=[],
            reasoning="Overconfident AI output.",
        ),
    )

    u1, _ = register_and_login(test_env, "u1@findora.dev")
    u2, _ = register_and_login(test_env, "u2@findora.dev")
    now = datetime.now(timezone.utc)

    test_env.post(
        "/api/v1/items/lost",
        headers=auth_headers(u1),
        json={
            "title": "Brass House Keys",
            "category": "Keys",
            "description": "Set of three brass house keys lost near parking lot.",
            "color": "Yellow",
            "event_time": (now - timedelta(hours=2)).isoformat(),
            "general_location": "West Parking Garage",
        },
    )
    test_env.post(
        "/api/v1/items/found",
        headers=auth_headers(u2),
        json={
            "title": "Hardcover Calculus Textbook",
            "category": "Books",
            "description": "Found thick calculus textbook in blue cover.",
            "color": "Blue",
            "event_time": now.isoformat(),
            "general_location": "Chemistry Hall",
            "distinguishing_features": "Name written inside front page",
        },
    )

    matches = test_env.get("/api/v1/matches", headers=auth_headers(u1)).json()
    # Guardrail capped deterministic + validated AI below 35%, so no false positive persisted
    assert matches == []


def test_application_caps_hallucinated_ai_score_on_implausible_chronology(
    test_env: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(GeminiService, "is_configured", property(lambda self: True))
    monkeypatch.setattr(
        GeminiService,
        "compare_items",
        lambda self, *args, **kwargs: GeminiPairMatchOutput(
            visual_similarity="high",
            semantic_similarity="high",
            ai_raw_confidence=99,
            matching_characteristics=["Same category and color"],
            differences=[],
            reasoning="Hallucinated high score ignoring timeline.",
        ),
    )

    u1, _ = register_and_login(test_env, "chrono1@findora.dev")
    u2, _ = register_and_login(test_env, "chrono2@findora.dev")
    now = datetime.now(timezone.utc)

    test_env.post(
        "/api/v1/items/lost",
        headers=auth_headers(u1),
        json={
            "title": "Black Headphones",
            "category": "Electronics",
            "description": "Black over-ear wireless headphones lost near North Gate.",
            "color": "Black",
            "event_time": now.isoformat(),
            "general_location": "North Gate",
        },
    )
    # Found 10 days BEFORE item was reported lost -> implausible chronology
    test_env.post(
        "/api/v1/items/found",
        headers=auth_headers(u2),
        json={
            "title": "Black Headphones",
            "category": "Electronics",
            "description": "Black over-ear wireless headphones found near North Gate.",
            "color": "Black",
            "event_time": (now - timedelta(days=10)).isoformat(),
            "general_location": "North Gate",
            "distinguishing_features": "Scratch on left earcup",
        },
    )

    matches = test_env.get("/api/v1/matches", headers=auth_headers(u1)).json()
    assert matches == [] or matches[0]["confidence_score"] < 40

