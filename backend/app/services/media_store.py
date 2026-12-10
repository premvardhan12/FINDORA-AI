"""Private image storage backed by Firebase Storage or local sandbox disk."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Protocol

from app.core.config import Settings, get_settings
from app.security.auth import _ensure_firebase_app
from app.security.sanitizer import validate_safe_id


class MediaStore(Protocol):
    def save(self, owner_id: str, filename: str, data: bytes, mime_type: str) -> str: ...
    def load(self, storage_path: str) -> bytes: ...


class LocalPrivateMediaStore:
    """Stores EXIF-stripped images inside an isolated directory with traversal protection."""

    def __init__(self, base_dir: str) -> None:
        self._base = Path(base_dir).resolve()
        self._base.mkdir(parents=True, exist_ok=True)

    def save(self, owner_id: str, filename: str, data: bytes, mime_type: str) -> str:
        safe_owner = validate_safe_id(owner_id, "owner_id")
        clean_name = os.path.basename(filename)
        owner_dir = (self._base / safe_owner).resolve()
        if not str(owner_dir).startswith(str(self._base)):
            raise ValueError("Invalid media path.")
        owner_dir.mkdir(parents=True, exist_ok=True)
        target = (owner_dir / clean_name).resolve()
        if not str(target).startswith(str(owner_dir)):
            raise ValueError("Path traversal blocked.")
        target.write_bytes(data)
        return f"{safe_owner}/{clean_name}"

    def load(self, storage_path: str) -> bytes:
        target = (self._base / storage_path).resolve()
        if not str(target).startswith(str(self._base)) or not target.is_file():
            raise FileNotFoundError("Stored media object not found.")
        return target.read_bytes()


class FirebaseStorageMediaStore:
    """Stores private EXIF-stripped images in Firebase Storage bucket."""

    def __init__(self, settings: Settings) -> None:
        _ensure_firebase_app(settings)
        from firebase_admin import storage

        bucket_name = settings.firebase_storage_bucket.strip() or None
        self._bucket = storage.bucket(bucket_name)

    def save(self, owner_id: str, filename: str, data: bytes, mime_type: str) -> str:
        safe_owner = validate_safe_id(owner_id, "owner_id")
        clean_name = os.path.basename(filename)
        blob_path = f"items/{safe_owner}/{clean_name}"
        blob = self._bucket.blob(blob_path)
        blob.upload_from_string(data, content_type=mime_type)
        return blob_path

    def load(self, storage_path: str) -> bytes:
        if not storage_path.startswith("items/") or ".." in storage_path:
            raise ValueError("Invalid storage object key.")
        blob = self._bucket.blob(storage_path)
        if not blob.exists():
            raise FileNotFoundError("Stored media object not found.")
        return blob.download_as_bytes()


@lru_cache(maxsize=1)
def get_media_store() -> MediaStore:
    settings = get_settings()
    if settings.media_backend == "firebase_storage":
        return FirebaseStorageMediaStore(settings)
    return LocalPrivateMediaStore(settings.local_uploads_dir)
