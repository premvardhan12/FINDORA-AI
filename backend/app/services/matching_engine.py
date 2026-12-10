"""Hybrid deterministic + Gemini AI matching engine with application-side score validation."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Literal, Optional

from app.services.gemini_service import GeminiPairMatchOutput, GeminiService

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "was", "were", "have",
    "has", "lost", "found", "near", "around", "area", "item", "missing", "please",
    "very", "some", "into", "inside", "outside", "color", "colored",
}

COLOR_GROUPS = {
    "black": {"black", "charcoal", "obsidian", "onyx", "matte black", "jet", "dark"},
    "white": {"white", "ivory", "cream", "pearl", "off-white", "snow"},
    "grey": {"grey", "gray", "silver", "slate", "graphite", "space gray", "titanium"},
    "blue": {"blue", "navy", "cobalt", "azure", "teal", "cyan", "royal blue", "sky"},
    "red": {"red", "crimson", "burgundy", "maroon", "scarlet", "ruby"},
    "green": {"green", "olive", "emerald", "mint", "forest", "sage"},
    "yellow": {"yellow", "gold", "amber", "mustard"},
    "purple": {"purple", "violet", "lavender", "lilac", "magenta"},
    "brown": {"brown", "tan", "beige", "khaki", "leather", "espresso", "camel"},
    "pink": {"pink", "rose", "coral", "salmon", "rose gold"},
    "orange": {"orange", "peach", "copper"},
}

ADJACENT_CATEGORIES = {
    ("Electronics", "Accessories"),
    ("Accessories", "Electronics"),
    ("Bags", "Accessories"),
    ("Accessories", "Bags"),
    ("Documents", "Bags"),
    ("Bags", "Documents"),
}


def _tokenize(text: str) -> set[str]:
    tokens = re.findall(r"[a-z0-9]{2,}", text.lower())
    return {t for t in tokens if t not in STOPWORDS}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def _normalize_color_family(color_str: str) -> set[str]:
    lowered = color_str.lower()
    families: set[str] = set()
    for fam, synonyms in COLOR_GROUPS.items():
        if any(syn in lowered for syn in synonyms):
            families.add(fam)
    if not families:
        families |= _tokenize(lowered)
    return families


def _palette_similarity(p1: list[list[int]], p2: list[list[int]]) -> Optional[float]:
    """Compute best RGB similarity [0,1] between two dominant color palettes."""
    if not p1 or not p2:
        return None
    best_dist = float("inf")
    for c1 in p1:
        for c2 in p2:
            if len(c1) == 3 and len(c2) == 3:
                dist = math.sqrt(
                    (c1[0] - c2[0]) ** 2 + (c1[1] - c2[1]) ** 2 + (c1[2] - c2[2]) ** 2
                )
                best_dist = min(best_dist, dist)
    if best_dist == float("inf"):
        return None
    max_dist = math.sqrt(255**2 * 3)
    return max(0.0, 1.0 - (best_dist / max_dist))


def _parse_iso(dt_val: Any) -> datetime:
    if isinstance(dt_val, datetime):
        return dt_val if dt_val.tzinfo else dt_val.replace(tzinfo=timezone.utc)
    dt = datetime.fromisoformat(str(dt_val).replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _bucket(score: float) -> Literal["high", "medium", "low"]:
    if score >= 0.7:
        return "high"
    if score >= 0.4:
        return "medium"
    return "low"


@dataclass(frozen=True)
class HybridMatchComputation:
    match_status: Literal["strong_match", "potential_match", "weak_match", "no_match"]
    visual_similarity: Literal["high", "medium", "low", "unavailable"]
    description_similarity: Literal["high", "medium", "low"]
    location_proximity: Literal["high", "medium", "low"]
    time_proximity: Literal["high", "medium", "low"]
    deterministic_score: int
    ai_raw_score: Optional[int]
    confidence_score: int
    ai_mode: Literal["gemini_hybrid", "deterministic_only"]
    matching_characteristics: list[str]
    differences: list[str]
    reasoning: str
    recommended_action: Literal[
        "request_owner_verification", "review_details", "no_action"
    ]


def compute_hybrid_match(
    lost_item: dict[str, Any],
    found_item: dict[str, Any],
    gemini: GeminiService,
    lost_image: Optional[tuple[bytes, str]] = None,
    found_image: Optional[tuple[bytes, str]] = None,
) -> HybridMatchComputation:
    """Compute validated match score combining deterministic metadata + Gemini multimodal AI."""
    # 1. Category check
    lost_cat = str(lost_item.get("category") or "Other")
    found_cat = str(found_item.get("category") or "Other")
    if lost_cat == found_cat:
        cat_score = 1.0
    elif (lost_cat, found_cat) in ADJACENT_CATEGORIES:
        cat_score = 0.45
    else:
        cat_score = 0.0

    # 2. Color + optional RGB palette similarity
    lost_colors = _normalize_color_family(str(lost_item.get("color") or ""))
    found_colors = _normalize_color_family(str(found_item.get("color") or ""))
    text_color_sim = _jaccard(lost_colors, found_colors)

    lost_palette = (lost_item.get("ai_analysis") or {}).get("dominant_rgb_palette") or []
    found_palette = (found_item.get("ai_analysis") or {}).get("dominant_rgb_palette") or []
    rgb_sim = _palette_similarity(lost_palette, found_palette)
    if rgb_sim is not None:
        color_score = 0.65 * text_color_sim + 0.35 * rgb_sim
    else:
        color_score = text_color_sim

    # 3. Title, brand & description overlap (strictly public description on found item)
    lost_text = " ".join(
        [
            str(lost_item.get("title") or ""),
            str(lost_item.get("brand") or ""),
            str(lost_item.get("description") or ""),
        ]
    )
    found_text = " ".join(
        [
            str(found_item.get("title") or ""),
            str(found_item.get("brand") or ""),
            str(found_item.get("description") or ""),
        ]
    )
    lost_tokens = _tokenize(lost_text)
    found_tokens = _tokenize(found_text)
    desc_overlap = _jaccard(lost_tokens, found_tokens)

    lost_brand = str(lost_item.get("brand") or "").strip().lower()
    found_brand = str(found_item.get("brand") or "").strip().lower()
    brand_bonus = 0.0
    brand_mismatch = False
    if lost_brand and found_brand:
        if lost_brand == found_brand or lost_brand in found_brand or found_brand in lost_brand:
            brand_bonus = 0.25
        else:
            brand_mismatch = True
    desc_score = min(1.0, desc_overlap * 1.6 + brand_bonus)

    # 4. Geographic proximity (general location token overlap)
    loc_lost = _tokenize(str(lost_item.get("general_location") or ""))
    loc_found = _tokenize(str(found_item.get("general_location") or ""))
    loc_score = _jaccard(loc_lost, loc_found)
    if loc_lost and loc_found and (loc_lost <= loc_found or loc_found <= loc_lost):
        loc_score = max(loc_score, 0.8)

    # 5. Timestamp proximity (found should generally occur at or after lost)
    lost_dt = _parse_iso(lost_item["event_time"])
    found_dt = _parse_iso(found_item["event_time"])
    delta_hours = (found_dt - lost_dt).total_seconds() / 3600.0
    chronology_implausible = False
    if delta_hours >= -6.0:
        abs_hours = max(0.0, delta_hours)
        time_score = math.exp(-abs_hours / 168.0)
    elif delta_hours >= -48.0:
        time_score = 0.35
    else:
        chronology_implausible = True
        time_score = 0.05

    det_float = 100.0 * (
        0.22 * cat_score
        + 0.16 * color_score
        + 0.28 * desc_score
        + 0.18 * loc_score
        + 0.16 * time_score
    )
    if cat_score == 0.0:
        det_float = min(det_float, 30.0)
    if brand_mismatch:
        det_float = max(0.0, det_float - 15.0)
    if chronology_implausible:
        det_float = min(det_float, 32.0)

    deterministic_score = int(round(max(0.0, min(100.0, det_float))))

    # 6. Gemini Multimodal Evaluation (only when configured & candidate passes category pre-filter)
    ai_eval: Optional[GeminiPairMatchOutput] = None
    if gemini.is_configured and cat_score > 0.0 and deterministic_score >= 25:
        lost_pub = {
            "title": lost_item.get("title"),
            "category": lost_item.get("category"),
            "color": lost_item.get("color"),
            "brand": lost_item.get("brand"),
            "general_location": lost_item.get("general_location"),
            "event_time": lost_item.get("event_time"),
            "description": lost_item.get("description"),
        }
        found_pub = {
            "title": found_item.get("title"),
            "category": found_item.get("category"),
            "color": found_item.get("color"),
            "brand": found_item.get("brand"),
            "general_location": found_item.get("general_location"),
            "event_time": found_item.get("event_time"),
            "description": found_item.get("description"),
        }
        ai_eval = gemini.compare_items(
            lost_pub, found_pub, lost_image=lost_image, found_image=found_image
        )

    matching_chars: list[str] = []
    differences: list[str] = []

    if cat_score == 1.0:
        matching_chars.append(f"Matching category: {lost_cat}")
    elif cat_score > 0:
        matching_chars.append(f"Related categories: {lost_cat} / {found_cat}")
    else:
        differences.append(f"Category mismatch: {lost_cat} vs {found_cat}")

    if text_color_sim >= 0.5:
        matching_chars.append(f"Consistent color profile ({lost_item.get('color')})")
    elif lost_item.get("color") and found_item.get("color"):
        differences.append(
            f"Reported color differs: {lost_item.get('color')} vs {found_item.get('color')}"
        )

    if brand_bonus > 0:
        matching_chars.append(f"Matching brand: {lost_item.get('brand')}")
    elif brand_mismatch:
        differences.append(
            f"Brand difference: {lost_item.get('brand')} vs {found_item.get('brand')}"
        )

    if loc_score >= 0.45:
        matching_chars.append(
            f"Overlapping area: {found_item.get('general_location')}"
        )
    else:
        differences.append("Different general locations reported")

    if chronology_implausible:
        differences.append("Found timestamp is significantly earlier than reported loss time")
    elif time_score >= 0.65:
        matching_chars.append("Strong timeline alignment between loss and discovery")

    shared_tokens = sorted(lost_tokens & found_tokens)
    if shared_tokens:
        matching_chars.append(f"Shared keywords: {', '.join(shared_tokens[:5])}")

    if ai_eval is not None:
        ai_raw = max(0, min(100, int(ai_eval.ai_raw_confidence)))
        # Application-side guardrails: never blindly trust AI score when hard metadata disagrees
        validated_ai = float(ai_raw)
        if cat_score == 0.0:
            validated_ai = min(validated_ai, 32.0)
        if chronology_implausible:
            validated_ai = min(validated_ai, 35.0)
        if brand_mismatch:
            validated_ai = max(0.0, validated_ai - 15.0)

        final_score = int(round(0.55 * deterministic_score + 0.45 * validated_ai))
        visual_sim = ai_eval.visual_similarity
        ai_mode: Literal["gemini_hybrid", "deterministic_only"] = "gemini_hybrid"
        for item in ai_eval.matching_characteristics:
            if item not in matching_chars:
                matching_chars.append(item)
        for item in ai_eval.differences:
            if item not in differences:
                differences.append(item)
        reasoning = ai_eval.reasoning
    else:
        ai_raw = None
        final_score = deterministic_score
        if rgb_sim is not None:
            visual_sim = _bucket(rgb_sim)
        else:
            visual_sim = "unavailable"
        ai_mode = "deterministic_only"
        reasoning = (
            f"Deterministic metadata and visual-palette evaluation scored {final_score}% "
            f"(category={int(cat_score*100)}%, color={int(color_score*100)}%, "
            f"description={int(desc_score*100)}%, location={int(loc_score*100)}%, "
            f"time={int(time_score*100)}%)."
        )

    final_score = max(0, min(100, final_score))

    if final_score >= 80:
        match_status = "strong_match"
        recommended_action = "request_owner_verification"
    elif final_score >= 55:
        match_status = "potential_match"
        recommended_action = "request_owner_verification"
    elif final_score >= 35:
        match_status = "weak_match"
        recommended_action = "review_details"
    else:
        match_status = "no_match"
        recommended_action = "no_action"

    return HybridMatchComputation(
        match_status=match_status,
        visual_similarity=visual_sim,
        description_similarity=_bucket(desc_score),
        location_proximity=_bucket(loc_score),
        time_proximity=_bucket(time_score),
        deterministic_score=deterministic_score,
        ai_raw_score=ai_raw,
        confidence_score=final_score,
        ai_mode=ai_mode,
        matching_characteristics=matching_chars[:8],
        differences=differences[:6],
        reasoning=reasoning,
        recommended_action=recommended_action,
    )
