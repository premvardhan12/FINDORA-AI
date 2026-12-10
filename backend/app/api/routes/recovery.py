"""Ownership verification & recovery request workflow with mandatory human approval."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, status

from app.agents.orchestrator import AgentOrchestrator
from app.api.serializers import serialize_recovery
from app.models.schemas import (
    AuthUser,
    ItemStatus,
    NotificationType,
    RecoveryDecisionRequest,
    RecoveryRequestCreate,
    RecoveryRequestView,
    VerificationStatus,
    WorkflowState,
)
from app.security.auth import get_current_user
from app.security.sanitizer import sanitize_optional_text, sanitize_text, validate_safe_id
from app.services.gemini_service import get_gemini_service
from app.services.media_store import MediaStore, get_media_store
from app.services.notifications import get_notification_service
from app.services.repository import DataRepository, get_repository, utc_now_iso

router = APIRouter(prefix="/api/v1/recovery", tags=["recovery"])


@router.get("", response_model=list[RecoveryRequestView])
async def list_recovery_requests(
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
) -> list[RecoveryRequestView]:
    """List recovery requests where current user is either claimant or finder."""
    records = repo.list_recovery_requests_for_user(current_user.uid)
    return [serialize_recovery(r, viewer_uid=current_user.uid) for r in records]


@router.post("", response_model=RecoveryRequestView, status_code=status.HTTP_201_CREATED)
async def create_recovery_request(
    payload: RecoveryRequestCreate,
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
    media: MediaStore = Depends(get_media_store),
) -> RecoveryRequestView:
    """Owner initiates recovery by answering private verification questions."""
    try:
        validate_safe_id(payload.match_id, "match_id")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    match = repo.get_match(payload.match_id)
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found.")

    if match.get("lost_reporter_id") != current_user.uid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the lost-item owner can initiate an ownership recovery request.",
        )

    existing_active = repo.find_active_recovery_for_match(
        payload.match_id, current_user.uid
    )
    if existing_active:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An active recovery request already exists for this match.",
        )

    lost_item = repo.get_item(str(match["lost_item_id"]))
    found_item = repo.get_item(str(match["found_item_id"]))
    if not lost_item or not found_item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Linked items missing.")

    cleaned_answers = [
        {
            "question": sanitize_text(a.question, 300),
            "answer": sanitize_text(a.answer, 500),
        }
        for a in payload.answers
    ]
    clean_note = sanitize_optional_text(payload.claimant_note, 500)

    notifier = get_notification_service(repo)
    orchestrator = AgentOrchestrator(
        repo=repo,
        media=media,
        gemini=get_gemini_service(),
        notifier=notifier,
    )
    assessment_score, assessment_summary = orchestrator.assess_claim_answers(
        found_item=found_item,
        qa_pairs=cleaned_answers,
    )

    req_id = f"rec_{uuid.uuid4().hex[:16]}"
    now_iso = utc_now_iso()
    record = {
        "id": req_id,
        "match_id": match["id"],
        "lost_item_id": lost_item["id"],
        "found_item_id": found_item["id"],
        "claimant_id": current_user.uid,
        "finder_id": found_item["reporter_id"],
        "item_title": lost_item["title"],
        "status": VerificationStatus.PENDING_REVIEW.value,
        "workflow_state": WorkflowState.UNDER_FINDER_REVIEW.value,
        "questions": list(match.get("verification_questions") or [a["question"] for a in cleaned_answers]),
        "answers": cleaned_answers,
        "claimant_note": clean_note,
        "verification_match_score": assessment_score,
        "ai_verification_assessment": assessment_summary,
        "reviewer_note": None,
        "handover_instructions": None,
        "created_at": now_iso,
        "updated_at": now_iso,
    }
    saved = repo.create_recovery_request(req_id, record)

    step = orchestrator.coordinator_step(
        WorkflowState.UNDER_FINDER_REVIEW,
        f"Claimant submitted verification answers; awaiting human finder review ({req_id}).",
    )
    trace = list(match.get("agent_trace") or [])
    trace.append(step)
    repo.upsert_match(
        match["id"],
        {
            **match,
            "verification_status": VerificationStatus.PENDING_REVIEW.value,
            "workflow_state": WorkflowState.UNDER_FINDER_REVIEW.value,
            "agent_trace": trace,
            "updated_at": now_iso,
        },
    )
    repo.update_item(lost_item["id"], {"status": ItemStatus.VERIFICATION_PENDING.value})
    repo.update_item(found_item["id"], {"status": ItemStatus.VERIFICATION_PENDING.value})

    notifier.send(
        user_id=str(found_item["reporter_id"]),
        notif_type=NotificationType.RECOVERY_REQUESTED,
        title="New Ownership Verification Request",
        message=(
            f"A potential owner submitted verification answers for '{found_item['title']}'. "
            "Review their answers privately in Recovery Requests to approve or reject."
        ),
        related_id=req_id,
    )

    return serialize_recovery(saved, viewer_uid=current_user.uid)


@router.post("/{request_id}/decision", response_model=RecoveryRequestView)
async def decide_recovery_request(
    request_id: str,
    payload: RecoveryDecisionRequest,
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
    media: MediaStore = Depends(get_media_store),
) -> RecoveryRequestView:
    """Human-in-the-loop approval or rejection by the finder (or authorized moderator)."""
    try:
        validate_safe_id(request_id, "request_id")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    req = repo.get_recovery_request(request_id)
    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Recovery request not found."
        )

    is_finder = req.get("finder_id") == current_user.uid
    is_moderator = current_user.role == "moderator"
    if not (is_finder or is_moderator):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the finder or an authorized moderator can approve or reject recovery.",
        )

    if req.get("status") != VerificationStatus.PENDING_REVIEW.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Recovery request has already been decided.",
        )

    clean_note = sanitize_text(payload.reviewer_note, 500)
    clean_handover = sanitize_optional_text(payload.handover_instructions, 600)

    if payload.decision == "approve":
        new_status = VerificationStatus.APPROVED
        new_wf = WorkflowState.APPROVED_FOR_HANDOVER
        notif_type = NotificationType.RECOVERY_APPROVED
        notif_title = "Ownership Verification Approved"
        notif_msg = (
            f"Your recovery request for '{req['item_title']}' was approved by the finder. "
            "Check Recovery Requests for safe handover instructions."
        )
    else:
        new_status = VerificationStatus.REJECTED
        new_wf = WorkflowState.REJECTED
        clean_handover = None
        notif_type = NotificationType.RECOVERY_REJECTED
        notif_title = "Ownership Verification Not Approved"
        notif_msg = (
            f"The finder could not confirm ownership for '{req['item_title']}' based on the supplied details."
        )

    updated = repo.update_recovery_request(
        request_id,
        {
            "status": new_status.value,
            "workflow_state": new_wf.value,
            "reviewer_note": clean_note,
            "handover_instructions": clean_handover,
        },
    )
    match = repo.get_match(str(req["match_id"]))
    notifier = get_notification_service(repo)
    orchestrator = AgentOrchestrator(
        repo=repo, media=media, gemini=get_gemini_service(), notifier=notifier
    )

    if match:
        trace = list(match.get("agent_trace") or [])
        trace.append(
            orchestrator.coordinator_step(
                new_wf,
                f"Human reviewer decided '{payload.decision}' for recovery {request_id}.",
            )
        )
        repo.upsert_match(
            match["id"],
            {
                **match,
                "verification_status": new_status.value,
                "workflow_state": new_wf.value,
                "agent_trace": trace,
                "updated_at": utc_now_iso(),
            },
        )

    if payload.decision == "reject":
        repo.update_item(str(req["lost_item_id"]), {"status": ItemStatus.ACTIVE.value})
        repo.update_item(str(req["found_item_id"]), {"status": ItemStatus.ACTIVE.value})

    notifier.send(
        user_id=str(req["claimant_id"]),
        notif_type=notif_type,
        title=notif_title,
        message=notif_msg,
        related_id=request_id,
    )

    assert updated is not None
    return serialize_recovery(updated, viewer_uid=current_user.uid)


@router.post("/{request_id}/complete", response_model=RecoveryRequestView)
async def complete_recovery(
    request_id: str,
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
    media: MediaStore = Depends(get_media_store),
) -> RecoveryRequestView:
    """Confirm physical handover and mark both reports as RECOVERED."""
    try:
        validate_safe_id(request_id, "request_id")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    req = repo.get_recovery_request(request_id)
    if not req:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Recovery request not found."
        )

    if req.get("finder_id") != current_user.uid and req.get("claimant_id") != current_user.uid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the involved finder or claimant can mark recovery complete.",
        )

    if req.get("status") != VerificationStatus.APPROVED.value:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Recovery must be approved before marking handover complete.",
        )

    updated = repo.update_recovery_request(
        request_id,
        {
            "status": VerificationStatus.COMPLETED.value,
            "workflow_state": WorkflowState.RECOVERED.value,
        },
    )
    repo.update_item(str(req["lost_item_id"]), {"status": ItemStatus.RECOVERED.value})
    repo.update_item(str(req["found_item_id"]), {"status": ItemStatus.RECOVERED.value})

    match = repo.get_match(str(req["match_id"]))
    notifier = get_notification_service(repo)
    orchestrator = AgentOrchestrator(
        repo=repo, media=media, gemini=get_gemini_service(), notifier=notifier
    )
    if match:
        trace = list(match.get("agent_trace") or [])
        trace.append(
            orchestrator.coordinator_step(
                WorkflowState.RECOVERED,
                f"Handover confirmed; item '{req['item_title']}' marked recovered.",
            )
        )
        repo.upsert_match(
            match["id"],
            {
                **match,
                "verification_status": VerificationStatus.COMPLETED.value,
                "workflow_state": WorkflowState.RECOVERED.value,
                "agent_trace": trace,
                "updated_at": utc_now_iso(),
            },
        )

    for target_uid in {str(req["claimant_id"]), str(req["finder_id"])}:
        notifier.send(
            user_id=target_uid,
            notif_type=NotificationType.RECOVERY_COMPLETED,
            title="Item Recovery Completed",
            message=f"Handover for '{req['item_title']}' is confirmed and archived as Recovered.",
            related_id=request_id,
        )

    assert updated is not None
    return serialize_recovery(updated, viewer_uid=current_user.uid)
