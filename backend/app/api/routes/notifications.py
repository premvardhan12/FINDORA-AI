"""In-app notification inbox and read-state management endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from app.models.schemas import AuthUser, NotificationListResponse, NotificationView
from app.security.auth import get_current_user
from app.security.sanitizer import validate_safe_id
from app.services.repository import DataRepository, get_repository

router = APIRouter(prefix="/api/v1/notifications", tags=["notifications"])


@router.get("", response_model=NotificationListResponse)
async def list_notifications(
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
) -> NotificationListResponse:
    items = repo.list_notifications_for_user(current_user.uid)
    unread = sum(1 for n in items if not n.get("read", False))
    return NotificationListResponse(
        unread_count=unread,
        items=[NotificationView.model_validate(n) for n in items],
    )


@router.post("/{notification_id}/read", response_model=NotificationView)
async def mark_notification_read(
    notification_id: str,
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
) -> NotificationView:
    try:
        validate_safe_id(notification_id, "notification_id")
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    existing = repo.get_notification(notification_id)
    if not existing:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found.")
    if existing.get("user_id") != current_user.uid:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Cannot modify another user's notification.",
        )

    updated = repo.update_notification(notification_id, {"read": True})
    assert updated is not None
    return NotificationView.model_validate(updated)


@router.post("/read-all")
async def mark_all_notifications_read(
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
) -> dict[str, int]:
    items = repo.list_notifications_for_user(current_user.uid)
    updated_count = 0
    for n in items:
        if not n.get("read", False):
            repo.update_notification(n["id"], {"read": True})
            updated_count += 1
    return {"marked_read": updated_count}
