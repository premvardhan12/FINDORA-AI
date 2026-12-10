"""Health check and non-sensitive system capabilities endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings

router = APIRouter(tags=["system"])


@router.get("/health")
async def health_check(settings: Settings = Depends(get_settings)) -> dict[str, str]:
    """Liveness/readiness probe for Google Cloud Run."""
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
    }


@router.get("/api/v1/system/status")
async def system_status(settings: Settings = Depends(get_settings)) -> dict[str, object]:
    """Expose non-sensitive capability flags for UI status indicators."""
    return {
        "service": settings.app_name,
        "environment": settings.environment,
        "auth_backend": settings.auth_backend,
        "storage_backend": settings.storage_backend,
        "media_backend": settings.media_backend,
        "gemini_configured": settings.gemini_configured,
        "gemini_model": settings.gemini_model if settings.gemini_configured else None,
        "smtp_configured": settings.smtp_configured,
    }
