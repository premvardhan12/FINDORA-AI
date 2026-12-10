"""FastAPI application factory, security middleware, and unified SPA serving."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api.routes import auth, dashboard, health, items, matches, notifications, recovery
from app.core.config import Settings, get_settings
from app.core.logging import configure_logging

configure_logging()
logger = logging.getLogger("findora.app")


def create_app(settings_override: Settings | None = None) -> FastAPI:
    """Create and configure the FINDORA AI FastAPI application."""
    settings = settings_override or get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        docs_url="/api/docs" if settings.environment != "production" else None,
        redoc_url=None,
    )

    # Strict CORS allowlist
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    @app.middleware("http")
    async def security_and_size_guard(request: Request, call_next):
        content_length = request.headers.get("content-length")
        if content_length:
            try:
                if int(content_length) > settings.max_request_body_bytes:
                    return JSONResponse(
                        status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                        content={"detail": "Request payload exceeds maximum permitted size."},
                    )
            except ValueError:
                return JSONResponse(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    content={"detail": "Invalid Content-Length header."},
                )

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        if settings.environment == "production":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )
        return response

    @app.exception_handler(Exception)
    async def safe_unhandled_exception_handler(_request: Request, exc: Exception):
        logger.error("Unhandled exception: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={"detail": "An internal server error occurred. Please try again."},
        )

    # Register API routers
    app.include_router(health.router)
    app.include_router(auth.router)
    app.include_router(items.router)
    app.include_router(matches.router)
    app.include_router(recovery.router)
    app.include_router(notifications.router)
    app.include_router(dashboard.router)

    # Serve compiled React SPA in Cloud Run / production container when dist exists
    dist_path = Path(settings.frontend_dist_dir)
    if dist_path.is_dir():
        assets_dir = dist_path / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        async def spa_fallback(full_path: str):
            if full_path.startswith("api/") or full_path == "health":
                return JSONResponse(
                    status_code=status.HTTP_404_NOT_FOUND,
                    content={"detail": "Not found."},
                )
            candidate = (dist_path / full_path).resolve()
            if (
                full_path
                and str(candidate).startswith(str(dist_path.resolve()))
                and candidate.is_file()
            ):
                return FileResponse(str(candidate))
            index_file = dist_path / "index.html"
            if index_file.is_file():
                return FileResponse(str(index_file))
            return JSONResponse(
                status_code=status.HTTP_404_NOT_FOUND,
                content={"detail": "Frontend bundle not found."},
            )

    return app


app = create_app()
