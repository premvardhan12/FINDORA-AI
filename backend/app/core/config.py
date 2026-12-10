"""Application settings and strict environment configuration validation."""

from __future__ import annotations

import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Central configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    environment: Literal["development", "test", "production"] = "development"
    app_name: str = "FINDORA AI"
    app_version: str = "1.0.0"
    host: str = "0.0.0.0"
    port: int = 8080

    # CORS allowlist (comma-separated origins)
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Pluggable backends: Firebase/Firestore/GCS in prod, local_dev only in dev/test
    auth_backend: Literal["firebase", "local_dev"] = "firebase"
    storage_backend: Literal["firestore", "local_dev"] = "firestore"
    media_backend: Literal["firebase_storage", "local_dev"] = "firebase_storage"

    # Local dev secret (only used when auth_backend == 'local_dev' in non-production)
    local_jwt_secret: str = Field(default_factory=lambda: secrets.token_urlsafe(48))

    # Google Gemini API (server-side only)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

    # Firebase Admin / Cloud Run ADC
    firebase_project_id: str = ""
    firebase_storage_bucket: str = ""
    google_application_credentials: str = ""

    # Upload & security bounds
    max_upload_mb: int = Field(default=5, ge=1, le=20)
    max_image_dimension: int = Field(default=2048, ge=256, le=4096)
    max_request_body_bytes: int = Field(default=8 * 1024 * 1024, ge=65536)
    rate_limit_requests_per_minute: int = Field(default=60, ge=5, le=1000)
    rate_limit_upload_per_minute: int = Field(default=15, ge=1, le=200)

    # Local persistence paths (non-production)
    local_data_dir: str = str(Path(__file__).resolve().parents[2] / "local_data")
    local_uploads_dir: str = str(Path(__file__).resolve().parents[2] / "local_uploads")

    # Optional email notifications (SMTP)
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""

    # Static frontend bundle path (used in unified Cloud Run container)
    frontend_dist_dir: str = str(Path(__file__).resolve().parents[3] / "frontend" / "dist")

    @field_validator("gemini_model")
    @classmethod
    def validate_gemini_model(cls, v: str) -> str:
        cleaned = v.strip()
        if not cleaned:
            return "gemini-2.5-flash"
        return cleaned

    @model_validator(mode="after")
    def enforce_production_security(self) -> "Settings":
        """Fail closed if insecure local_dev backends are selected in production."""
        if self.environment == "production":
            if self.auth_backend != "firebase":
                raise ValueError("Production requires auth_backend='firebase'.")
            if self.storage_backend != "firestore":
                raise ValueError("Production requires storage_backend='firestore'.")
            if self.media_backend != "firebase_storage":
                raise ValueError("Production requires media_backend='firebase_storage'.")
            if "*" in self.cors_origins_list:
                raise ValueError("Wildcard CORS origins are forbidden in production.")
        return self

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024

    @property
    def gemini_configured(self) -> bool:
        return bool(self.gemini_api_key.strip())

    @property
    def smtp_configured(self) -> bool:
        return bool(
            self.smtp_host.strip()
            and self.smtp_user.strip()
            and self.smtp_password.strip()
            and self.smtp_from.strip()
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
