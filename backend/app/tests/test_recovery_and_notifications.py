"""Ownership verification, human approval enforcement, and notification tests."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi.testclient import TestClient

from app.tests.conftest import auth_headers, register_and_login


def test_end_to_end_ownership_verification_and_human_approval(test_env: TestClient) -> None:
    owner_token, _ = register_and_login(test_env, "claimant@findora.dev", display_name="Claimant")
    finder_token, _ = register_and_login(test_env, "custodian@findora.dev", display_name="Finder")
    intruder_token, _ = register_and_login(test_env, "intruder@findora.dev", display_name="Intruder")

    now = datetime.now(timezone.utc)
    test_env.post(
        "/api/v1/items/lost",
        headers=auth_headers(owner_token),
        json={
            "title": "Matte Black Leather Wallet",
            "category": "Accessories",
            "description": "Lost matte black leather bifold wallet near Student Union cafe.",
            "brand": "Bellroy",
            "color": "Black",
            "event_time": (now - timedelta(hours=4)).isoformat(),
            "general_location": "Student Union Cafe",
        },
    )
    test_env.post(
        "/api/v1/items/found",
        headers=auth_headers(finder_token),
        json={
            "title": "Black Bellroy Leather Wallet",
            "category": "Accessories",
            "description": "Found black Bellroy bifold leather wallet by Student Union seating.",
            "brand": "Bellroy",
            "color": "Black",
            "event_time": (now - timedelta(hours=1)).isoformat(),
            "general_location": "Student Union Cafe",
            "distinguishing_features": "Orange metro transit card inside and initial K.M. embossed",
            "exact_storage_location": "Union Front Desk Cabinet 2",
        },
    )

    matches = test_env.get("/api/v1/matches", headers=auth_headers(owner_token)).json()
    assert len(matches) == 1
    match_id = matches[0]["id"]
    questions = matches[0]["verification_questions"]
    assert len(questions) >= 1

    # Intruder cannot claim someone else's match
    intruder_claim = test_env.post(
        "/api/v1/recovery",
        headers=auth_headers(intruder_token),
        json={
            "match_id": match_id,
            "answers": [{"question": questions[0], "answer": "Random guess"}],
        },
    )
    assert intruder_claim.status_code == 403

    # Owner submits verification answers
    claim_resp = test_env.post(
        "/api/v1/recovery",
        headers=auth_headers(owner_token),
        json={
            "match_id": match_id,
            "answers": [
                {
                    "question": questions[0],
                    "answer": "It has an orange metro transit card and K.M. embossed inside.",
                }
            ],
            "claimant_note": "Happy to show ID at pickup.",
        },
    )
    assert claim_resp.status_code == 201
    req_data = claim_resp.json()
    req_id = req_data["id"]
    # Claimant must NOT see confidential finder assessment score or handover instructions yet
    assert req_data["verification_match_score"] is None
    assert req_data["handover_instructions"] is None

    # Owner cannot self-approve!
    self_approve = test_env.post(
        f"/api/v1/recovery/{req_id}/decision",
        headers=auth_headers(owner_token),
        json={
            "decision": "approve",
            "reviewer_note": "Self approving",
            "handover_instructions": "Give it to me",
        },
    )
    assert self_approve.status_code == 403

    # Finder inspects request and sees verification alignment score
    finder_list = test_env.get("/api/v1/recovery", headers=auth_headers(finder_token)).json()
    assert len(finder_list) == 1
    assert finder_list[0]["viewer_role"] == "finder"
    assert finder_list[0]["verification_match_score"] is not None
    assert finder_list[0]["verification_match_score"] > 0

    # Finder approves with handover instructions
    approve_resp = test_env.post(
        f"/api/v1/recovery/{req_id}/decision",
        headers=auth_headers(finder_token),
        json={
            "decision": "approve",
            "reviewer_note": "Details match embossed initials and transit card.",
            "handover_instructions": "Meet at Student Union Info Desk between 2pm-5pm with photo ID.",
        },
    )
    assert approve_resp.status_code == 200
    assert approve_resp.json()["status"] == "approved"

    # Claimant now receives notification and sees handover instructions
    claimant_reqs = test_env.get("/api/v1/recovery", headers=auth_headers(owner_token)).json()
    assert claimant_reqs[0]["handover_instructions"] is not None

    # Mark recovery completed
    complete_resp = test_env.post(
        f"/api/v1/recovery/{req_id}/complete", headers=auth_headers(finder_token)
    )
    assert complete_resp.status_code == 200
    assert complete_resp.json()["status"] == "completed"

    # Mark notification read
    notifs = test_env.get("/api/v1/notifications", headers=auth_headers(owner_token)).json()
    assert notifs["unread_count"] >= 1
    first_notif_id = notifs["items"][0]["id"]
    read_resp = test_env.post(
        f"/api/v1/notifications/{first_notif_id}/read", headers=auth_headers(owner_token)
    )
    assert read_resp.status_code == 200
    assert read_resp.json()["read"] is True
