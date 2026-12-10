"""Shared privacy-preserving response serializers for items, matches, and recovery."""

from __future__ import annotations

from typing import Any, Optional

from app.models.schemas import (
    AgentExecutionStep,
    AIImageAnalysis,
    ItemOwnerView,
    ItemPublicView,
    MatchSummaryResponse,
    RecoveryRequestView,
    VerificationAnswerItem,
    VerificationStatus,
    WorkflowState,
)


def serialize_item_public(
    item: dict[str, Any],
    viewer_uid: Optional[str],
    allow_found_image: bool = False,
) -> ItemPublicView:
    """Serialize item safely, hiding confidential found-item fields and raw photos."""
    is_mine = bool(viewer_uid and item.get("reporter_id") == viewer_uid)
    is_found = item.get("report_type") == "found"
    has_image = bool(item.get("image_id"))

    if has_image and (is_mine or not is_found or allow_found_image):
        image_url = f"/api/v1/items/{item['id']}/image"
        image_restricted = False
    else:
        image_url = None
        image_restricted = has_image and is_found and not is_mine

    ai_raw = item.get("ai_analysis") or {}
    ai_summary = ai_raw.get("summary")
    ai_attrs = list(ai_raw.get("visual_attributes") or [])[:5]

    return ItemPublicView(
        id=item["id"],
        report_type=item["report_type"],
        title=item["title"],
        category=item["category"],
        description=item["description"],
        brand=item.get("brand"),
        color=item["color"],
        event_time=item["event_time"],
        general_location=item["general_location"],
        status=item["status"],
        created_at=item["created_at"],
        is_mine=is_mine,
        image_url=image_url,
        image_restricted=image_restricted,
        ai_summary=ai_summary,
        ai_attributes=ai_attrs,
    )


def serialize_item_owner(item: dict[str, Any]) -> ItemOwnerView:
    """Serialize full item details exclusively for the owning reporter."""
    base = serialize_item_public(item, viewer_uid=item.get("reporter_id"), allow_found_image=True)
    ai_raw = item.get("ai_analysis")
    return ItemOwnerView(
        **base.model_dump(),
        additional_characteristics=item.get("additional_characteristics"),
        distinguishing_features=item.get("distinguishing_features"),
        exact_storage_location=item.get("exact_storage_location"),
        ai_analysis=AIImageAnalysis.model_validate(ai_raw) if ai_raw else None,
    )


def serialize_match(
    match: dict[str, Any],
    viewer_uid: str,
    lost_item: Optional[dict[str, Any]] = None,
    found_item: Optional[dict[str, Any]] = None,
) -> MatchSummaryResponse:
    """Serialize match record scoped to owner or finder without leaking private found fields."""
    if match.get("lost_reporter_id") == viewer_uid:
        viewer_role = "owner"
    elif match.get("found_reporter_id") == viewer_uid:
        viewer_role = "finder"
    else:
        viewer_role = "unknown"

    allow_found_img = match.get("verification_status") in ("approved", "completed")
    steps = [AgentExecutionStep.model_validate(s) for s in (match.get("agent_trace") or [])]

    return MatchSummaryResponse(
        id=match["id"],
        lost_item_id=match["lost_item_id"],
        found_item_id=match["found_item_id"],
        match_status=match["match_status"],
        item_category=match["item_category"],
        visual_similarity=match["visual_similarity"],
        description_similarity=match["description_similarity"],
        location_proximity=match["location_proximity"],
        time_proximity=match["time_proximity"],
        deterministic_score=int(match["deterministic_score"]),
        ai_raw_score=match.get("ai_raw_score"),
        confidence_score=int(match["confidence_score"]),
        ai_mode=match["ai_mode"],
        matching_characteristics=list(match.get("matching_characteristics") or []),
        differences=list(match.get("differences") or []),
        reasoning=match["reasoning"],
        recommended_action=match["recommended_action"],
        verification_questions=list(match.get("verification_questions") or []),
        verification_status=VerificationStatus(match.get("verification_status") or "unrequested"),
        workflow_state=WorkflowState(match.get("workflow_state") or "candidate_matches_evaluated"),
        agent_trace=steps,
        lost_item=serialize_item_public(lost_item, viewer_uid) if lost_item else None,
        found_item=(
            serialize_item_public(found_item, viewer_uid, allow_found_image=allow_found_img)
            if found_item
            else None
        ),
        viewer_role=viewer_role,
        created_at=match["created_at"],
        updated_at=match["updated_at"],
    )


def serialize_recovery(req: dict[str, Any], viewer_uid: str) -> RecoveryRequestView:
    """Serialize recovery request scoped to claimant or finder."""
    is_finder = req.get("finder_id") == viewer_uid
    viewer_role = "finder" if is_finder else "claimant"
    status_val = VerificationStatus(req.get("status") or "pending_review")

    # Handover instructions are ONLY revealed once the finder approves or completes recovery
    can_see_handover = status_val in (
        VerificationStatus.APPROVED,
        VerificationStatus.COMPLETED,
    )

    return RecoveryRequestView(
        id=req["id"],
        match_id=req["match_id"],
        lost_item_id=req["lost_item_id"],
        found_item_id=req["found_item_id"],
        item_title=req["item_title"],
        viewer_role=viewer_role,
        status=status_val,
        workflow_state=WorkflowState(req.get("workflow_state") or "under_finder_review"),
        questions=list(req.get("questions") or []),
        answers=[VerificationAnswerItem.model_validate(a) for a in (req.get("answers") or [])],
        claimant_note=req.get("claimant_note"),
        verification_match_score=req.get("verification_match_score") if is_finder else None,
        ai_verification_assessment=req.get("ai_verification_assessment") if is_finder else None,
        reviewer_note=req.get("reviewer_note"),
        handover_instructions=req.get("handover_instructions") if can_see_handover else None,
        created_at=req["created_at"],
        updated_at=req["updated_at"],
    )
