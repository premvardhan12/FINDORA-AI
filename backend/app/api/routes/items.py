"""Lost & Found item reporting, discovery, and secure EXIF-stripped image endpoints."""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, Response, UploadFile, status

from app.agents.orchestrator import AgentOrchestrator
from app.api.serializers import serialize_item_owner, serialize_item_public
from app.core.config import Settings, get_settings
from app.models.schemas import (
    AuthUser,
    FoundItemCreate,
    ImageUploadResponse,
    ItemOwnerView,
    ItemPublicView,
    ItemStatus,
    LostItemCreate,
)
from app.security.auth import get_current_user
from app.security.image_guard import validate_and_sanitize_image
from app.security.rate_limit import get_client_ip, rate_limiter
from app.security.sanitizer import sanitize_optional_text, sanitize_text, validate_safe_id
from app.services.gemini_service import get_gemini_service
from app.services.media_store import MediaStore, get_media_store
from app.services.notifications import get_notification_service
from app.services.repository import DataRepository, get_repository, utc_now_iso

router = APIRouter(prefix="/api/v1/items", tags=["items"])


def _build_orchestrator(repo: DataRepository, media: MediaStore) -> AgentOrchestrator:
    return AgentOrchestrator(
        repo=repo,
        media=media,
        gemini=get_gemini_service(),
        notifier=get_notification_service(repo),
    )


def _validate_image_ownership(image_id: Optional[str], uid: str, repo: DataRepository) -> None:
    if not image_id:
        return
    try:
        validate_safe_id(image_id, "image_id")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    meta = repo.get_image_meta(image_id)
    if not meta or meta.get("owner_id") != uid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Referenced image does not exist or belongs to another user.",
        )


@router.post("/upload-image", response_model=ImageUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_item_image(
    request: Request,
    file: UploadFile = File(...),
    current_user: AuthUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    repo: DataRepository = Depends(get_repository),
    media: MediaStore = Depends(get_media_store),
) -> ImageUploadResponse:
    """Validate, decode, strip EXIF metadata, and privately store an uploaded item photo."""
    rate_limiter.check(
        f"upload:{get_client_ip(request)}:{current_user.uid}",
        limit=settings.rate_limit_upload_per_minute,
        window_seconds=60,
    )
    raw_bytes = await file.read(settings.max_upload_bytes + 1)
    sanitized = validate_and_sanitize_image(
        raw_bytes=raw_bytes,
        claimed_content_type=file.content_type,
        max_bytes=settings.max_upload_bytes,
        max_dimension=settings.max_image_dimension,
    )
    storage_path = media.save(
        owner_id=current_user.uid,
        filename=sanitized.filename,
        data=sanitized.data,
        mime_type=sanitized.mime_type,
    )
    repo.save_image_meta(
        sanitized.image_id,
        {
            "image_id": sanitized.image_id,
            "owner_id": current_user.uid,
            "filename": sanitized.filename,
            "storage_path": storage_path,
            "mime_type": sanitized.mime_type,
            "width": sanitized.width,
            "height": sanitized.height,
            "size_bytes": sanitized.size_bytes,
            "sha256": sanitized.sha256,
            "dominant_rgb_palette": sanitized.dominant_rgb_palette,
            "created_at": utc_now_iso(),
        },
    )
    return ImageUploadResponse(
        image_id=sanitized.image_id,
        mime_type=sanitized.mime_type,
        width=sanitized.width,
        height=sanitized.height,
        size_bytes=sanitized.size_bytes,
        sha256=sanitized.sha256,
        exif_stripped=True,
    )


@router.post("/lost", response_model=ItemOwnerView, status_code=status.HTTP_201_CREATED)
async def create_lost_item(
    payload: LostItemCreate,
    request: Request,
    current_user: AuthUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    repo: DataRepository = Depends(get_repository),
    media: MediaStore = Depends(get_media_store),
) -> ItemOwnerView:
    """Create a lost item report, analyze via Agent 1, and trigger Agent 2 matching."""
    rate_limiter.check(
        f"create_item:{current_user.uid}",
        limit=settings.rate_limit_requests_per_minute,
        window_seconds=60,
    )
    _validate_image_ownership(payload.image_id, current_user.uid, repo)

    orchestrator = _build_orchestrator(repo, media)
    clean_title = sanitize_text(payload.title, 120)
    clean_desc = sanitize_text(payload.description, 1500)
    clean_color = sanitize_text(payload.color, 50)
    clean_brand = sanitize_optional_text(payload.brand, 80)
    clean_location = sanitize_text(payload.general_location, 160)
    clean_extra = sanitize_optional_text(payload.additional_characteristics, 800)

    analysis = orchestrator.analyze_new_item(
        title=clean_title,
        category=payload.category.value,
        color=clean_color,
        description=clean_desc,
        image_id=payload.image_id,
    )

    item_id = f"lost_{uuid.uuid4().hex[:16]}"
    now_iso = utc_now_iso()
    record = {
        "id": item_id,
        "report_type": "lost",
        "reporter_id": current_user.uid,
        "title": clean_title,
        "category": payload.category.value,
        "description": clean_desc,
        "brand": clean_brand,
        "color": clean_color,
        "event_time": payload.event_time.isoformat(),
        "general_location": clean_location,
        "additional_characteristics": clean_extra,
        "image_id": payload.image_id,
        "ai_analysis": analysis.model_dump(mode="json"),
        "status": ItemStatus.ACTIVE.value,
        "created_at": now_iso,
        "updated_at": now_iso,
    }
    saved = repo.create_item("lost", item_id, record)
    orchestrator.run_matching_for_item(saved)
    latest = repo.get_item(item_id) or saved
    return serialize_item_owner(latest)


@router.post("/found", response_model=ItemOwnerView, status_code=status.HTTP_201_CREATED)
async def create_found_item(
    payload: FoundItemCreate,
    request: Request,
    current_user: AuthUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    repo: DataRepository = Depends(get_repository),
    media: MediaStore = Depends(get_media_store),
) -> ItemOwnerView:
    """Create a found item report keeping private details isolated from public feeds."""
    rate_limiter.check(
        f"create_item:{current_user.uid}",
        limit=settings.rate_limit_requests_per_minute,
        window_seconds=60,
    )
    _validate_image_ownership(payload.image_id, current_user.uid, repo)

    orchestrator = _build_orchestrator(repo, media)
    clean_title = sanitize_text(payload.title, 120)
    clean_desc = sanitize_text(payload.description, 1500)
    clean_color = sanitize_text(payload.color, 50)
    clean_brand = sanitize_optional_text(payload.brand, 80)
    clean_location = sanitize_text(payload.general_location, 160)
    clean_features = sanitize_text(payload.distinguishing_features, 1000)
    clean_storage = sanitize_optional_text(payload.exact_storage_location, 300)

    analysis = orchestrator.analyze_new_item(
        title=clean_title,
        category=payload.category.value,
        color=clean_color,
        description=clean_desc,
        image_id=payload.image_id,
    )

    item_id = f"found_{uuid.uuid4().hex[:16]}"
    now_iso = utc_now_iso()
    record = {
        "id": item_id,
        "report_type": "found",
        "reporter_id": current_user.uid,
        "title": clean_title,
        "category": payload.category.value,
        "description": clean_desc,
        "brand": clean_brand,
        "color": clean_color,
        "event_time": payload.event_time.isoformat(),
        "general_location": clean_location,
        # Private fields strictly omitted from public serializers:
        "distinguishing_features": clean_features,
        "exact_storage_location": clean_storage,
        "image_id": payload.image_id,
        "ai_analysis": analysis.model_dump(mode="json"),
        "status": ItemStatus.ACTIVE.value,
        "created_at": now_iso,
        "updated_at": now_iso,
    }
    saved = repo.create_item("found", item_id, record)
    orchestrator.run_matching_for_item(saved)
    latest = repo.get_item(item_id) or saved
    return serialize_item_owner(latest)


@router.get("/mine", response_model=list[ItemOwnerView])
async def list_my_items(
    report_type: Optional[str] = Query(default=None, pattern="^(lost|found)$"),
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
) -> list[ItemOwnerView]:
    """List full item reports belonging exclusively to the authenticated user."""
    items = repo.list_items(report_type=report_type, reporter_id=current_user.uid)
    return [serialize_item_owner(item) for item in items]


@router.get("/discover", response_model=list[ItemPublicView])
async def discover_items(
    report_type: Optional[str] = Query(default=None, pattern="^(lost|found)$"),
    category: Optional[str] = Query(default=None, max_length=40),
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
) -> list[ItemPublicView]:
    """Return privacy-sanitized discovery feed (never exposes private found details)."""
    items = repo.list_items(report_type=report_type)
    items = [i for i in items if i.get("status") != ItemStatus.ARCHIVED.value]
    if category:
        items = [i for i in items if str(i.get("category")).lower() == category.lower()]
    return [serialize_item_public(i, viewer_uid=current_user.uid) for i in items[:50]]


@router.get("/{item_id}", response_model=ItemOwnerView | ItemPublicView)
async def get_item_detail(
    item_id: str,
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
) -> ItemOwnerView | ItemPublicView:
    try:
        validate_safe_id(item_id, "item_id")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    item = repo.get_item(item_id)
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item not found.")
    if item.get("reporter_id") == current_user.uid:
        return serialize_item_owner(item)
    return serialize_item_public(item, viewer_uid=current_user.uid)


@router.get("/{item_id}/image")
async def get_item_image(
    item_id: str,
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
    media: MediaStore = Depends(get_media_store),
) -> Response:
    """Serve private EXIF-stripped image bytes only to authorized viewers."""
    try:
        validate_safe_id(item_id, "item_id")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    item = repo.get_item(item_id)
    if not item or not item.get("image_id"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item image not found.")

    is_owner = item.get("reporter_id") == current_user.uid
    is_lost_public = item.get("report_type") == "lost"

    approved_claimant = False
    if item.get("report_type") == "found" and not is_owner:
        for req in repo.list_recovery_requests_for_user(current_user.uid):
            if (
                req.get("found_item_id") == item_id
                and req.get("claimant_id") == current_user.uid
                and req.get("status") in ("approved", "completed")
            ):
                approved_claimant = True
                break

    if not (is_owner or is_lost_public or approved_claimant):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Found item images remain confidential until ownership verification is approved.",
        )

    meta = repo.get_image_meta(str(item["image_id"]))
    if not meta:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image metadata missing.")

    try:
        raw = media.load(str(meta["storage_path"]))
    except FileNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Image file missing.") from exc

    return Response(
        content=raw,
        media_type=str(meta["mime_type"]),
        headers={"Cache-Control": "private, max-age=300", "X-Content-Type-Options": "nosniff"},
    )
