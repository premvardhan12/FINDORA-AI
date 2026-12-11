
"""Authentication and server-side token verification (Firebase Admin + dev JWT)."""

from __future__ import annotations

import hashlib
import hmac
import logging
import os
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import Settings, get_settings
from app.models.schemas import AuthUser

logger = logging.getLogger("findora.auth")
bearer_scheme = HTTPBearer(auto_error=False)

_firebase_app = None


def _ensure_firebase_app(settings: Settings):
    """Lazily initialize Firebase Admin SDK using ADC or explicit credentials path."""
    global _firebase_app

    if _firebase_app is not None:
        return _firebase_app

    import firebase_admin
    from firebase_admin import credentials

    if firebase_admin._apps:
        _firebase_app = firebase_admin.get_app()
        return _firebase_app

    options: dict[str, str] = {}

    if settings.firebase_project_id:
        options["projectId"] = settings.firebase_project_id

    if settings.firebase_storage_bucket:
        options["storageBucket"] = settings.firebase_storage_bucket

    cred_path = settings.google_application_credentials.strip()

    if cred_path and os.path.isfile(cred_path):
        cred = credentials.Certificate(cred_path)
        _firebase_app = firebase_admin.initialize_app(cred, options or None)
    else:
        # Uses Application Default Credentials (Cloud Run service account).
        _firebase_app = firebase_admin.initialize_app(options=options or None)

    return _firebase_app


def hash_password(password: str) -> str:
    """Hash a password with random salt using PBKDF2-HMAC-SHA256."""
    salt = secrets.token_hex(16)

    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt.encode("utf-8"),
        200_000,
    ).hex()

    return f"pbkdf2_sha256$200000${salt}${digest}"


def verify_password(password: str, stored_hash: str) -> bool:
    """Verify a password against a stored PBKDF2-HMAC-SHA256 hash."""
    try:
        algo, iter_str, salt, expected_hex = stored_hash.split("$")

        if algo != "pbkdf2_sha256":
            return False

        iterations = int(iter_str)

        actual_hex = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            iterations,
        ).hex()

        return hmac.compare_digest(actual_hex, expected_hex)

    except (ValueError, TypeError):
        return False


def create_local_jwt(
    user: AuthUser,
    settings: Settings,
    expires_hours: int = 24,
) -> str:
    """Issue a signed HS256 JWT exclusively for local_dev mode."""
    if settings.environment == "production" or settings.auth_backend != "local_dev":
        raise RuntimeError(
            "Local dev JWT issuance is forbidden outside local_dev mode."
        )

    now = datetime.now(timezone.utc)

    payload = {
        "sub": user.uid,
        "email": str(user.email),
        "name": user.display_name,
        "role": user.role,
        "provider": "local_dev",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=expires_hours)).timestamp()),
        "jti": uuid.uuid4().hex,
    }

    return jwt.encode(
        payload,
        settings.local_jwt_secret,
        algorithm="HS256",
    )


def verify_bearer_token(token: str, settings: Settings) -> AuthUser:
    """Verify either a Firebase ID token or a local_dev JWT depending on config."""

    if settings.auth_backend == "firebase":
        try:
            _ensure_firebase_app(settings)

            from firebase_admin import auth as firebase_auth

            decoded = firebase_auth.verify_id_token(
                token,
                check_revoked=False,
            )

            uid = str(
                decoded.get("uid") or decoded.get("sub") or ""
            ).strip()

            email = decoded.get("email")
            email_verified = decoded.get("email_verified") is True

            if not uid or not isinstance(email, str) or not email.strip():
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Authenticated Firebase user must have a valid uid and email.",
                    headers={"WWW-Authenticate": "Bearer"},
                )

            if not email_verified:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Email verification is required before accessing Findora.",
                    headers={"WWW-Authenticate": "Bearer"},
                )

            email = email.strip()

            display_name = str(
                decoded.get("name")
                or email.split("@")[0]
                or "Findora User"
            )[:100]

            role = (
                "moderator"
                if decoded.get("role") == "moderator"
                else "user"
            )

            return AuthUser(
                uid=uid,
                email=email,
                display_name=display_name,
                role=role,
                auth_provider="firebase",
            )

        except HTTPException:
            raise

        except Exception as exc:
            logger.warning(
                "Firebase ID token verification failed: %s",
                type(exc).__name__,
            )

            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired authentication token.",
                headers={"WWW-Authenticate": "Bearer"},
            ) from exc

    # local_dev mode (strictly prevented in production by Settings validator).
    try:
        decoded = jwt.decode(
            token,
            settings.local_jwt_secret,
            algorithms=["HS256"],
            options={"require": ["sub", "email", "exp"]},
        )

        return AuthUser(
            uid=str(decoded["sub"]),
            email=str(decoded["email"]),
            display_name=str(
                decoded.get("name") or "Findora User"
            )[:100],
            role=(
                "moderator"
                if decoded.get("role") == "moderator"
                else "user"
            ),
            auth_provider="local_dev",
        )

    except jwt.PyJWTError as exc:
        logger.warning(
            "Local JWT verification failed: %s",
            type(exc).__name__,
        )

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    settings: Settings = Depends(get_settings),
) -> AuthUser:
    """FastAPI dependency enforcing valid Bearer token authentication."""
    if (
        not credentials
        or credentials.scheme.lower() != "bearer"
        or not credentials.credentials
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return verify_bearer_token(credentials.credentials, settings)
