"""Data persistence layer supporting Cloud Firestore and local SQLite dev store."""

from __future__ import annotations

import json
import os
import sqlite3
import threading
from datetime import datetime, timezone
from functools import lru_cache
from typing import Any, Optional, Protocol

from app.core.config import Settings, get_settings
from app.security.auth import _ensure_firebase_app


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class DataRepository(Protocol):
    """Protocol implemented by both FirestoreRepository and SqliteDevRepository."""

    def get_user_by_email(self, email: str) -> Optional[dict[str, Any]]: ...
    def get_user(self, uid: str) -> Optional[dict[str, Any]]: ...
    def upsert_user(self, uid: str, data: dict[str, Any]) -> dict[str, Any]: ...

    def save_image_meta(self, image_id: str, data: dict[str, Any]) -> dict[str, Any]: ...
    def get_image_meta(self, image_id: str) -> Optional[dict[str, Any]]: ...

    def create_item(self, report_type: str, item_id: str, data: dict[str, Any]) -> dict[str, Any]: ...
    def get_item(self, item_id: str) -> Optional[dict[str, Any]]: ...
    def update_item(self, item_id: str, patch: dict[str, Any]) -> Optional[dict[str, Any]]: ...
    def list_items(
        self,
        report_type: Optional[str] = None,
        reporter_id: Optional[str] = None,
        status_filter: Optional[str] = None,
    ) -> list[dict[str, Any]]: ...

    def upsert_match(self, match_id: str, data: dict[str, Any]) -> dict[str, Any]: ...
    def get_match(self, match_id: str) -> Optional[dict[str, Any]]: ...
    def find_match_by_pair(self, lost_item_id: str, found_item_id: str) -> Optional[dict[str, Any]]: ...
    def list_matches_for_user(self, uid: str) -> list[dict[str, Any]]: ...
    def list_all_matches(self) -> list[dict[str, Any]]: ...

    def create_recovery_request(self, req_id: str, data: dict[str, Any]) -> dict[str, Any]: ...
    def get_recovery_request(self, req_id: str) -> Optional[dict[str, Any]]: ...
    def update_recovery_request(self, req_id: str, patch: dict[str, Any]) -> Optional[dict[str, Any]]: ...
    def list_recovery_requests_for_user(self, uid: str) -> list[dict[str, Any]]: ...
    def find_active_recovery_for_match(self, match_id: str, claimant_id: str) -> Optional[dict[str, Any]]: ...

    def create_notification(self, notif_id: str, data: dict[str, Any]) -> dict[str, Any]: ...
    def list_notifications_for_user(self, uid: str) -> list[dict[str, Any]]: ...
    def get_notification(self, notif_id: str) -> Optional[dict[str, Any]]: ...
    def update_notification(self, notif_id: str, patch: dict[str, Any]) -> Optional[dict[str, Any]]: ...


class SqliteDevRepository:
    """Thread-safe local SQLite repository for non-production development & testing."""

    def __init__(self, db_path: str) -> None:
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._db_path = db_path
        self._lock = threading.Lock()
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self._db_path, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_schema(self) -> None:
        with self._lock, self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS records (
                    collection TEXT NOT NULL,
                    doc_id TEXT NOT NULL,
                    secondary_key TEXT,
                    payload TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    PRIMARY KEY (collection, doc_id)
                );
                CREATE INDEX IF NOT EXISTS idx_records_col_sec
                    ON records(collection, secondary_key);
                """
            )

    def _put(
        self,
        collection: str,
        doc_id: str,
        data: dict[str, Any],
        secondary_key: Optional[str] = None,
    ) -> dict[str, Any]:
        payload_str = json.dumps(data, default=str)
        created = str(data.get("created_at") or utc_now_iso())
        with self._lock, self._connect() as conn:
            conn.execute(
                """
                INSERT INTO records (collection, doc_id, secondary_key, payload, created_at)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(collection, doc_id) DO UPDATE SET
                    secondary_key=excluded.secondary_key,
                    payload=excluded.payload
                """,
                (collection, doc_id, secondary_key, payload_str, created),
            )
        return dict(data)

    def _get(self, collection: str, doc_id: str) -> Optional[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT payload FROM records WHERE collection = ? AND doc_id = ?",
                (collection, doc_id),
            ).fetchone()
        return json.loads(row["payload"]) if row else None

    def _list(self, collection: str) -> list[dict[str, Any]]:
        with self._lock, self._connect() as conn:
            rows = conn.execute(
                "SELECT payload FROM records WHERE collection = ? ORDER BY created_at DESC",
                (collection,),
            ).fetchall()
        return [json.loads(r["payload"]) for r in rows]

    def get_user_by_email(self, email: str) -> Optional[dict[str, Any]]:
        norm = email.strip().lower()
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT payload FROM records WHERE collection = 'users' AND secondary_key = ?",
                (norm,),
            ).fetchone()
        return json.loads(row["payload"]) if row else None

    def get_user(self, uid: str) -> Optional[dict[str, Any]]:
        return self._get("users", uid)

    def upsert_user(self, uid: str, data: dict[str, Any]) -> dict[str, Any]:
        email = str(data.get("email") or "").strip().lower()
        return self._put("users", uid, data, secondary_key=email)

    def save_image_meta(self, image_id: str, data: dict[str, Any]) -> dict[str, Any]:
        return self._put("images", image_id, data, secondary_key=str(data.get("owner_id") or ""))

    def get_image_meta(self, image_id: str) -> Optional[dict[str, Any]]:
        return self._get("images", image_id)

    def create_item(self, report_type: str, item_id: str, data: dict[str, Any]) -> dict[str, Any]:
        col = "lost_items" if report_type == "lost" else "found_items"
        return self._put(col, item_id, data, secondary_key=str(data.get("reporter_id") or ""))

    def get_item(self, item_id: str) -> Optional[dict[str, Any]]:
        return self._get("lost_items", item_id) or self._get("found_items", item_id)

    def update_item(self, item_id: str, patch: dict[str, Any]) -> Optional[dict[str, Any]]:
        for col in ("lost_items", "found_items"):
            existing = self._get(col, item_id)
            if existing is not None:
                updated = {**existing, **patch, "updated_at": utc_now_iso()}
                return self._put(col, item_id, updated, secondary_key=str(updated.get("reporter_id") or ""))
        return None

    def list_items(
        self,
        report_type: Optional[str] = None,
        reporter_id: Optional[str] = None,
        status_filter: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        if report_type in (None, "lost"):
            items.extend(self._list("lost_items"))
        if report_type in (None, "found"):
            items.extend(self._list("found_items"))
        if reporter_id:
            items = [i for i in items if i.get("reporter_id") == reporter_id]
        if status_filter:
            items = [i for i in items if i.get("status") == status_filter]
        items.sort(key=lambda x: str(x.get("created_at") or ""), reverse=True)
        return items

    def upsert_match(self, match_id: str, data: dict[str, Any]) -> dict[str, Any]:
        pair_key = f"{data.get('lost_item_id')}::{data.get('found_item_id')}"
        return self._put("matches", match_id, data, secondary_key=pair_key)

    def get_match(self, match_id: str) -> Optional[dict[str, Any]]:
        return self._get("matches", match_id)

    def find_match_by_pair(self, lost_item_id: str, found_item_id: str) -> Optional[dict[str, Any]]:
        pair_key = f"{lost_item_id}::{found_item_id}"
        with self._lock, self._connect() as conn:
            row = conn.execute(
                "SELECT payload FROM records WHERE collection = 'matches' AND secondary_key = ?",
                (pair_key,),
            ).fetchone()
        return json.loads(row["payload"]) if row else None

    def list_matches_for_user(self, uid: str) -> list[dict[str, Any]]:
        all_m = self._list("matches")
        filtered = [
            m
            for m in all_m
            if m.get("lost_reporter_id") == uid or m.get("found_reporter_id") == uid
        ]
        filtered.sort(key=lambda x: int(x.get("confidence_score") or 0), reverse=True)
        return filtered

    def list_all_matches(self) -> list[dict[str, Any]]:
        return self._list("matches")

    def create_recovery_request(self, req_id: str, data: dict[str, Any]) -> dict[str, Any]:
        return self._put("recovery_requests", req_id, data, secondary_key=str(data.get("match_id") or ""))

    def get_recovery_request(self, req_id: str) -> Optional[dict[str, Any]]:
        return self._get("recovery_requests", req_id)

    def update_recovery_request(self, req_id: str, patch: dict[str, Any]) -> Optional[dict[str, Any]]:
        existing = self._get("recovery_requests", req_id)
        if existing is None:
            return None
        updated = {**existing, **patch, "updated_at": utc_now_iso()}
        return self._put(
            "recovery_requests",
            req_id,
            updated,
            secondary_key=str(updated.get("match_id") or ""),
        )

    def list_recovery_requests_for_user(self, uid: str) -> list[dict[str, Any]]:
        all_r = self._list("recovery_requests")
        return [
            r for r in all_r if r.get("claimant_id") == uid or r.get("finder_id") == uid
        ]

    def find_active_recovery_for_match(
        self, match_id: str, claimant_id: str
    ) -> Optional[dict[str, Any]]:
        for r in self._list("recovery_requests"):
            if (
                r.get("match_id") == match_id
                and r.get("claimant_id") == claimant_id
                and r.get("status") in ("pending_review", "approved", "completed")
            ):
                return r
        return None

    def create_notification(self, notif_id: str, data: dict[str, Any]) -> dict[str, Any]:
        return self._put("notifications", notif_id, data, secondary_key=str(data.get("user_id") or ""))

    def list_notifications_for_user(self, uid: str) -> list[dict[str, Any]]:
        all_n = self._list("notifications")
        return [n for n in all_n if n.get("user_id") == uid]

    def get_notification(self, notif_id: str) -> Optional[dict[str, Any]]:
        return self._get("notifications", notif_id)

    def update_notification(self, notif_id: str, patch: dict[str, Any]) -> Optional[dict[str, Any]]:
        existing = self._get("notifications", notif_id)
        if existing is None:
            return None
        updated = {**existing, **patch}
        return self._put("notifications", notif_id, updated, secondary_key=str(updated.get("user_id") or ""))


class FirestoreRepository:
    """Production Cloud Firestore repository using Firebase Admin SDK."""

    def __init__(self, settings: Settings) -> None:
        _ensure_firebase_app(settings)
        from firebase_admin import firestore

        self._db = firestore.client()

    def get_user_by_email(self, email: str) -> Optional[dict[str, Any]]:
        docs = (
            self._db.collection("users")
            .where("email", "==", email.strip().lower())
            .limit(1)
            .stream()
        )
        for doc in docs:
            return doc.to_dict()
        return None

    def get_user(self, uid: str) -> Optional[dict[str, Any]]:
        snap = self._db.collection("users").document(uid).get()
        return snap.to_dict() if snap.exists else None

    def upsert_user(self, uid: str, data: dict[str, Any]) -> dict[str, Any]:
        payload = {**data, "email": str(data.get("email") or "").strip().lower()}
        self._db.collection("users").document(uid).set(payload, merge=True)
        return payload

    def save_image_meta(self, image_id: str, data: dict[str, Any]) -> dict[str, Any]:
        self._db.collection("images").document(image_id).set(data)
        return dict(data)

    def get_image_meta(self, image_id: str) -> Optional[dict[str, Any]]:
        snap = self._db.collection("images").document(image_id).get()
        return snap.to_dict() if snap.exists else None

    def create_item(self, report_type: str, item_id: str, data: dict[str, Any]) -> dict[str, Any]:
        col = "lost_items" if report_type == "lost" else "found_items"
        self._db.collection(col).document(item_id).set(data)
        return dict(data)

    def get_item(self, item_id: str) -> Optional[dict[str, Any]]:
        for col in ("lost_items", "found_items"):
            snap = self._db.collection(col).document(item_id).get()
            if snap.exists:
                return snap.to_dict()
        return None

    def update_item(self, item_id: str, patch: dict[str, Any]) -> Optional[dict[str, Any]]:
        for col in ("lost_items", "found_items"):
            ref = self._db.collection(col).document(item_id)
            snap = ref.get()
            if snap.exists:
                updated = {**(snap.to_dict() or {}), **patch, "updated_at": utc_now_iso()}
                ref.set(updated, merge=True)
                return updated
        return None

    def list_items(
        self,
        report_type: Optional[str] = None,
        reporter_id: Optional[str] = None,
        status_filter: Optional[str] = None,
    ) -> list[dict[str, Any]]:
        cols: list[str] = []
        if report_type in (None, "lost"):
            cols.append("lost_items")
        if report_type in (None, "found"):
            cols.append("found_items")

        results: list[dict[str, Any]] = []
        for col in cols:
            q: Any = self._db.collection(col)
            if reporter_id:
                q = q.where("reporter_id", "==", reporter_id)
            if status_filter:
                q = q.where("status", "==", status_filter)
            for doc in q.stream():
                d = doc.to_dict()
                if d:
                    results.append(d)
        results.sort(key=lambda x: str(x.get("created_at") or ""), reverse=True)
        return results

    def upsert_match(self, match_id: str, data: dict[str, Any]) -> dict[str, Any]:
        self._db.collection("matches").document(match_id).set(data, merge=True)
        return dict(data)

    def get_match(self, match_id: str) -> Optional[dict[str, Any]]:
        snap = self._db.collection("matches").document(match_id).get()
        return snap.to_dict() if snap.exists else None

    def find_match_by_pair(self, lost_item_id: str, found_item_id: str) -> Optional[dict[str, Any]]:
        docs = (
            self._db.collection("matches")
            .where("lost_item_id", "==", lost_item_id)
            .where("found_item_id", "==", found_item_id)
            .limit(1)
            .stream()
        )
        for doc in docs:
            return doc.to_dict()
        return None

    def list_matches_for_user(self, uid: str) -> list[dict[str, Any]]:
        seen: dict[str, dict[str, Any]] = {}
        for field in ("lost_reporter_id", "found_reporter_id"):
            for doc in self._db.collection("matches").where(field, "==", uid).stream():
                d = doc.to_dict()
                if d and d.get("id"):
                    seen[d["id"]] = d
        items = list(seen.values())
        items.sort(key=lambda x: int(x.get("confidence_score") or 0), reverse=True)
        return items

    def list_all_matches(self) -> list[dict[str, Any]]:
        return [d.to_dict() for d in self._db.collection("matches").stream() if d.to_dict()]

    def create_recovery_request(self, req_id: str, data: dict[str, Any]) -> dict[str, Any]:
        self._db.collection("recovery_requests").document(req_id).set(data)
        return dict(data)

    def get_recovery_request(self, req_id: str) -> Optional[dict[str, Any]]:
        snap = self._db.collection("recovery_requests").document(req_id).get()
        return snap.to_dict() if snap.exists else None

    def update_recovery_request(self, req_id: str, patch: dict[str, Any]) -> Optional[dict[str, Any]]:
        ref = self._db.collection("recovery_requests").document(req_id)
        snap = ref.get()
        if not snap.exists:
            return None
        updated = {**(snap.to_dict() or {}), **patch, "updated_at": utc_now_iso()}
        ref.set(updated, merge=True)
        return updated

    def list_recovery_requests_for_user(self, uid: str) -> list[dict[str, Any]]:
        seen: dict[str, dict[str, Any]] = {}
        for field in ("claimant_id", "finder_id"):
            for doc in self._db.collection("recovery_requests").where(field, "==", uid).stream():
                d = doc.to_dict()
                if d and d.get("id"):
                    seen[d["id"]] = d
        items = list(seen.values())
        items.sort(key=lambda x: str(x.get("created_at") or ""), reverse=True)
        return items

    def find_active_recovery_for_match(
        self, match_id: str, claimant_id: str
    ) -> Optional[dict[str, Any]]:
        docs = (
            self._db.collection("recovery_requests")
            .where("match_id", "==", match_id)
            .where("claimant_id", "==", claimant_id)
            .stream()
        )
        for doc in docs:
            d = doc.to_dict()
            if d and d.get("status") in ("pending_review", "approved", "completed"):
                return d
        return None

    def create_notification(self, notif_id: str, data: dict[str, Any]) -> dict[str, Any]:
        self._db.collection("notifications").document(notif_id).set(data)
        return dict(data)

    def list_notifications_for_user(self, uid: str) -> list[dict[str, Any]]:
        docs = (
            self._db.collection("notifications")
            .where("user_id", "==", uid)
            .stream()
        )
        items = [d.to_dict() for d in docs if d.to_dict()]
        items.sort(key=lambda x: str(x.get("created_at") or ""), reverse=True)
        return items

    def get_notification(self, notif_id: str) -> Optional[dict[str, Any]]:
        snap = self._db.collection("notifications").document(notif_id).get()
        return snap.to_dict() if snap.exists else None

    def update_notification(self, notif_id: str, patch: dict[str, Any]) -> Optional[dict[str, Any]]:
        ref = self._db.collection("notifications").document(notif_id)
        snap = ref.get()
        if not snap.exists:
            return None
        updated = {**(snap.to_dict() or {}), **patch}
        ref.set(updated, merge=True)
        return updated


@lru_cache(maxsize=1)
def get_repository() -> DataRepository:
    """Return singleton repository configured via Settings."""
    settings: Settings = get_settings()
    if settings.storage_backend == "firestore":
        return FirestoreRepository(settings)
    db_path = os.path.join(settings.local_data_dir, "findora.sqlite3")
    return SqliteDevRepository(db_path)
