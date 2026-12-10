"""AI Matching Center endpoints and controlled agent orchestration triggers."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.agents.orchestrator import AgentOrchestrator
from app.api.serializers import serialize_match
from app.core.config import Settings, get_settings
from app.models.schemas import AuthUser, MatchRunResponse, MatchSummaryResponse
from app.security.auth import get_current_user
from app.security.rate_limit import rate_limiter
from app.security.sanitizer import validate_safe_id
from app.services.gemini_service import get_gemini_service
from app.services.media_store import MediaStore, get_media_store
from app.services.notifications import get_notification_service
from app.services.repository import DataRepository, get_repository

router = APIRouter(prefix="/api/v1/matches", tags=["matches"])


@router.get("", response_model=list[MatchSummaryResponse])
async def list_my_matches(
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
) -> list[MatchSummaryResponse]:
    """List AI matches involving the authenticated user's lost or found reports."""
    matches = repo.list_matches_for_user(current_user.uid)
    responses: list[MatchSummaryResponse] = []
    for m in matches:
        lost_item = repo.get_item(str(m["lost_item_id"]))
        found_item = repo.get_item(str(m["found_item_id"]))
        responses.append(
            serialize_match(m, viewer_uid=current_user.uid, lost_item=lost_item, found_item=found_item)
        )
    return responses


@router.post("/scan", response_model=MatchRunResponse)
async def run_match_scan(
    request: Request,
    item_id: str | None = None,
    current_user: AuthUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    repo: DataRepository = Depends(get_repository),
    media: MediaStore = Depends(get_media_store),
) -> MatchRunResponse:
    """Trigger controlled multi-agent matching across the user's active reports."""
    rate_limiter.check(
        f"match_scan:{current_user.uid}",
        limit=20,
        window_seconds=60,
    )
    gemini = get_gemini_service()
    orchestrator = AgentOrchestrator(
        repo=repo,
        media=media,
        gemini=gemini,
        notifier=get_notification_service(repo),
    )

    if item_id:
        try:
            validate_safe_id(item_id, "item_id")
        except ValueError as exc:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
        item = repo.get_item(item_id)
        if not item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found.")
        if item.get("reporter_id") != current_user.uid:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You can only initiate scans for your own reports.",
            )
        source_items = [item]
    else:
        source_items = [
            i
            for i in repo.list_items(reporter_id=current_user.uid)
            if i.get("status") in ("active", "matched")
        ]

    aggregated: dict[str, dict] = {}
    for src in source_items:
        for m in orchestrator.run_matching_for_item(src):
            aggregated[m["id"]] = m

    serialized: list[MatchSummaryResponse] = []
    for m in sorted(
        aggregated.values(), key=lambda r: int(r.get("confidence_score") or 0), reverse=True
    ):
        lost_item = repo.get_item(str(m["lost_item_id"]))
        found_item = repo.get_item(str(m["found_item_id"]))
        serialized.append(
            serialize_match(m, viewer_uid=current_user.uid, lost_item=lost_item, found_item=found_item)
        )

    return MatchRunResponse(
        evaluated_pairs=len(serialized),
        matches=serialized,
        ai_mode="gemini_hybrid" if gemini.is_configured else "deterministic_only",
    )


@router.get("/{match_id}", response_model=MatchSummaryResponse)
async def get_match_detail(
    match_id: str,
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
) -> MatchSummaryResponse:
    try:
        validate_safe_id(match_id, "match_id")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    m = repo.get_match(match_id)
    if not m:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match not found.")
    if (
        m.get("lost_reporter_id") != current_user.uid
        and m.get("found_reporter_id") != current_user.uid
        and current_user.role != "moderator"
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not authorized to access this match.",
        )

    lost_item = repo.get_item(str(m["lost_item_id"]))
    found_item = repo.get_item(str(m["found_item_id"]))
    return serialize_match(
        m, viewer_uid=current_user.uid, lost_item=lost_item, found_item=found_item
    )
