"""Real database-backed analytics and dashboard overview endpoint (zero fake stats)."""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends

from app.api.serializers import serialize_item_public, serialize_match
from app.core.config import Settings, get_settings
from app.models.schemas import (
    AuthUser,
    DashboardAnalyticsResponse,
    DashboardCategoryStat,
    DashboardTrendPoint,
    ItemCategory,
)
from app.security.auth import get_current_user
from app.services.repository import DataRepository, get_repository

router = APIRouter(prefix="/api/v1/dashboard", tags=["dashboard"])


@router.get("/analytics", response_model=DashboardAnalyticsResponse)
async def get_dashboard_analytics(
    current_user: AuthUser = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
    repo: DataRepository = Depends(get_repository),
) -> DashboardAnalyticsResponse:
    """Compute real-time platform & user analytics strictly from stored DB records."""
    lost_items = repo.list_items(report_type="lost")
    found_items = repo.list_items(report_type="found")
    user_matches = repo.list_matches_for_user(current_user.uid)
    user_recoveries = repo.list_recovery_requests_for_user(current_user.uid)
    user_notifications = repo.list_notifications_for_user(current_user.uid)

    all_items = lost_items + found_items
    recovered_lost = sum(1 for i in lost_items if i.get("status") == "recovered")
    pending_verifs = sum(
        1 for r in user_recoveries if r.get("status") == "pending_review"
    )
    potential_matches = [
        m for m in user_matches if int(m.get("confidence_score") or 0) >= 55
    ]

    avg_conf = (
        round(
            sum(int(m.get("confidence_score") or 0) for m in user_matches)
            / len(user_matches),
            1,
        )
        if user_matches
        else 0.0
    )
    recovery_rate = (
        round((recovered_lost / len(lost_items)) * 100.0, 1) if lost_items else 0.0
    )

    # Category breakdown across actual items
    cat_map: dict[str, dict[str, int]] = {
        c.value: {"lost": 0, "found": 0, "recovered": 0} for c in ItemCategory
    }
    for item in all_items:
        cat = str(item.get("category") or "Other")
        if cat not in cat_map:
            cat_map[cat] = {"lost": 0, "found": 0, "recovered": 0}
        if item.get("report_type") == "lost":
            cat_map[cat]["lost"] += 1
            if item.get("status") == "recovered":
                cat_map[cat]["recovered"] += 1
        else:
            cat_map[cat]["found"] += 1

    category_breakdown = [
        DashboardCategoryStat(
            category=cat,
            lost=counts["lost"],
            found=counts["found"],
            recovered=counts["recovered"],
        )
        for cat, counts in cat_map.items()
        if counts["lost"] > 0 or counts["found"] > 0
    ]

    # 7-day trend strictly from actual timestamps
    today = datetime.now(timezone.utc).date()
    days = [(today - timedelta(days=offset)).isoformat() for offset in range(6, -1, -1)]
    trend_buckets: dict[str, dict[str, int]] = {
        d: {"lost": 0, "found": 0, "matches": 0} for d in days
    }
    for item in all_items:
        d_str = str(item.get("created_at") or "")[:10]
        if d_str in trend_buckets:
            key = "lost" if item.get("report_type") == "lost" else "found"
            trend_buckets[d_str][key] += 1
    for m in user_matches:
        d_str = str(m.get("created_at") or "")[:10]
        if d_str in trend_buckets:
            trend_buckets[d_str]["matches"] += 1

    activity_trend = [
        DashboardTrendPoint(
            date=d[5:],  # MM-DD
            lost=trend_buckets[d]["lost"],
            found=trend_buckets[d]["found"],
            matches=trend_buckets[d]["matches"],
        )
        for d in days
    ]

    # Match confidence distribution buckets
    conf_buckets = defaultdict(int)
    for m in user_matches:
        score = int(m.get("confidence_score") or 0)
        if score >= 80:
            conf_buckets["80-100% (Strong)"] += 1
        elif score >= 55:
            conf_buckets["55-79% (Potential)"] += 1
        else:
            conf_buckets["35-54% (Weak)"] += 1

    confidence_distribution = [
        {"band": k, "count": v} for k, v in conf_buckets.items()
    ]

    my_items = [i for i in all_items if i.get("reporter_id") == current_user.uid]
    my_items.sort(key=lambda x: str(x.get("created_at") or ""), reverse=True)
    recent_reports = [
        serialize_item_public(i, viewer_uid=current_user.uid) for i in my_items[:5]
    ]

    recent_matches = []
    for m in user_matches[:4]:
        lost_i = repo.get_item(str(m["lost_item_id"]))
        found_i = repo.get_item(str(m["found_item_id"]))
        recent_matches.append(
            serialize_match(m, viewer_uid=current_user.uid, lost_item=lost_i, found_item=found_i)
        )

    recent_activity = [
        {
            "id": n["id"],
            "title": n["title"],
            "detail": n["message"],
            "timestamp": n["created_at"],
            "type": n["type"],
        }
        for n in user_notifications[:6]
    ]

    return DashboardAnalyticsResponse(
        total_lost_reports=len(lost_items),
        total_found_reports=len(found_items),
        potential_ai_matches=len(potential_matches),
        successfully_recovered_items=recovered_lost,
        pending_verifications=pending_verifs,
        average_match_confidence=avg_conf,
        recovery_rate_percent=recovery_rate,
        category_breakdown=category_breakdown,
        activity_trend=activity_trend,
        confidence_distribution=confidence_distribution,
        recent_reports=recent_reports,
        recent_matches=recent_matches,
        recent_activity=recent_activity,
        system_capabilities={
            "auth_backend": settings.auth_backend,
            "storage_backend": settings.storage_backend,
            "gemini_configured": settings.gemini_configured,
            "gemini_model": settings.gemini_model if settings.gemini_configured else "unconfigured",
            "smtp_configured": settings.smtp_configured,
        },
    )
