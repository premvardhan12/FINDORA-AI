
"""Authentication endpoints (Firebase session sync + local_dev JWT auth)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.core.config import Settings, get_settings
from app.models.schemas import (
    AuthTokenResponse,
    AuthUser,
    LoginRequest,
    NotificationPreferences,
    RegisterRequest,
)
from app.security.auth import (
    create_local_jwt,
    get_current_user,
    hash_password,
    verify_password,
)
from app.security.rate_limit import get_client_ip, rate_limiter
from app.security.sanitizer import sanitize_text
from app.services.repository import DataRepository, get_repository, utc_now_iso

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
async def register_local_dev(
    payload: RegisterRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
    repo: DataRepository = Depends(get_repository),
) -> AuthTokenResponse:
    """Register a user in local_dev mode. In Firebase mode, client registers via Firebase SDK."""
    if settings.auth_backend != "local_dev" or settings.environment == "production":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Direct password registration is handled by Firebase Authentication in this environment.",
        )

    rate_limiter.check(f"auth:{get_client_ip(request)}", limit=20, window_seconds=60)

    email = str(payload.email).strip().lower()
    if repo.get_user_by_email(email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    uid = f"usr_{uuid.uuid4().hex[:16]}"
    clean_name = sanitize_text(payload.display_name, max_length=80) or "Findora User"
    user_record = {
        "uid": uid,
        "email": email,
        "display_name": clean_name,
        "password_hash": hash_password(payload.password),
        "role": "user",
        "notification_preferences": NotificationPreferences().model_dump(),
        "created_at": utc_now_iso(),
    }
    repo.upsert_user(uid, user_record)

    auth_user = AuthUser(
        uid=uid,
        email=email,
        display_name=clean_name,
        role="user",
        auth_provider="local_dev",
    )
    token = create_local_jwt(auth_user, settings)
    return AuthTokenResponse(access_token=token, user=auth_user)


@router.post("/login", response_model=AuthTokenResponse)
async def login_local_dev(
    payload: LoginRequest,
    request: Request,
    settings: Settings = Depends(get_settings),
    repo: DataRepository = Depends(get_repository),
) -> AuthTokenResponse:
    """Authenticate a user in local_dev mode and return a signed JWT."""
    if settings.auth_backend != "local_dev" or settings.environment == "production":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Direct password login is handled by Firebase Authentication in this environment.",
        )

    rate_limiter.check(f"auth:{get_client_ip(request)}", limit=25, window_seconds=60)

    email = str(payload.email).strip().lower()
    user_record = repo.get_user_by_email(email)
    if not user_record or not verify_password(
        payload.password, str(user_record.get("password_hash") or "")
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    auth_user = AuthUser(
        uid=str(user_record["uid"]),
        email=email,
        display_name=str(user_record.get("display_name") or "Findora User"),
        role="moderator" if user_record.get("role") == "moderator" else "user",
        auth_provider="local_dev",
    )
    token = create_local_jwt(auth_user, settings)
    return AuthTokenResponse(access_token=token, user=auth_user)


@router.get("/me")
async def get_profile(
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
) -> dict[str, object]:
    """Verify session and sync/return authenticated user profile & preferences."""
    existing = repo.get_user(current_user.uid)
    if not existing:
        existing = repo.upsert_user(
            current_user.uid,
            {
                "uid": current_user.uid,
                "email": str(current_user.email).lower(),
                "display_name": current_user.display_name,
                "role": current_user.role,
                "notification_preferences": NotificationPreferences().model_dump(),
                "created_at": utc_now_iso(),
            },
        )
    return {
        "uid": current_user.uid,
        "email": str(current_user.email),
        "display_name": existing.get("display_name") or current_user.display_name,
        "role": current_user.role,
        "auth_provider": current_user.auth_provider,
        "notification_preferences": existing.get("notification_preferences")
        or NotificationPreferences().model_dump(),
    }


@router.put("/preferences", response_model=NotificationPreferences)
async def update_preferences(
    prefs: NotificationPreferences,
    current_user: AuthUser = Depends(get_current_user),
    repo: DataRepository = Depends(get_repository),
) -> NotificationPreferences:
    """Update notification preferences for the authenticated user."""
    existing = repo.get_user(current_user.uid) or {
        "uid": current_user.uid,
        "email": str(current_user.email).lower(),
        "display_name": current_user.display_name,
        "role": current_user.role,
        "created_at": utc_now_iso(),
    }
    existing["notification_preferences"] = prefs.model_dump()
    repo.upsert_user(current_user.uid, existing)
    return prefs
