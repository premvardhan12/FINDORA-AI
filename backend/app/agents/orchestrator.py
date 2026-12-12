
"""Controlled 5-agent orchestrator for FINDORA AI recovery intelligence.

Agents operate strictly through scoped, read-only input snapshots passed by
AgentOrchestrator. No agent holds direct database or storage handles, and human
approval is strictly enforced before ownership confirmation or handover.
"""

from __future__ import annotations

import re
import time
import uuid
from typing import Any, Optional

from app.models.schemas import (
    AgentExecutionStep,
    AIImageAnalysis,
    NotificationType,
    VerificationStatus,
    WorkflowState,
)
from app.services.gemini_service import GeminiService
from app.services.matching_engine import HybridMatchComputation, compute_hybrid_match
from app.services.media_store import MediaStore
from app.services.notifications import NotificationService
from app.services.repository import DataRepository, utc_now_iso


class ItemAnalysisAgent:
    """Agent 1: Analyzes uploaded item images and public descriptions."""

    name = "Agent 1 — Item Analysis Agent"

    def run(
        self,
        title: str,
        category: str,
        color: str,
        description: str,
        gemini: GeminiService,
        image_bytes: Optional[bytes] = None,
        mime_type: Optional[str] = None,
        dominant_palette: Optional[list[list[int]]] = None,
    ) -> tuple[AIImageAnalysis, AgentExecutionStep]:
        t0 = time.perf_counter()
        palette = dominant_palette or []

        if gemini.is_configured:
            output = gemini.analyze_item(
                title=title,
                category=category,
                color=color,
                description=description,
                image_bytes=image_bytes,
                mime_type=mime_type,
            )
            if output is not None:
                analysis = AIImageAnalysis(
                    status="analyzed",
                    model_used=gemini.model_name,
                    detected_object=output.detected_object,
                    visual_attributes=output.visual_attributes,
                    dominant_colors=output.dominant_colors,
                    brand_guess=output.brand_guess,
                    condition_notes=output.condition_notes,
                    summary=output.summary,
                    dominant_rgb_palette=palette,
                )
                elapsed = int((time.perf_counter() - t0) * 1000)
                return analysis, AgentExecutionStep(
                    agent_name=self.name,
                    action="multimodal_item_analysis",
                    workflow_state=WorkflowState.ITEM_ANALYZED,
                    duration_ms=elapsed,
                    summary=f"Analyzed '{title}' using {gemini.model_name}.",
                    timestamp=utc_now_iso(),
                )

        status_val = "unconfigured" if not gemini.is_configured else "failed"
        analysis = AIImageAnalysis(
            status=status_val if image_bytes or gemini.is_configured else "no_image",
            model_used=None,
            detected_object=title,
            visual_attributes=[category, color],
            dominant_colors=[color],
            summary=(
                "Metadata & image palette indexed (Gemini API key not configured)."
                if not gemini.is_configured
                else "Fallback metadata indexing completed."
            ),
            dominant_rgb_palette=palette,
        )
        elapsed = int((time.perf_counter() - t0) * 1000)
        return analysis, AgentExecutionStep(
            agent_name=self.name,
            action="metadata_feature_extraction",
            workflow_state=WorkflowState.ITEM_ANALYZED,
            duration_ms=elapsed,
            summary=f"Extracted deterministic features for '{title}' ({analysis.status}).",
            timestamp=utc_now_iso(),
        )


class MatchingAgent:
    """Agent 2: Evaluates candidate Lost <-> Found pairs with hybrid validation."""

    name = "Agent 2 — Matching Agent"

    def run(
        self,
        lost_item: dict[str, Any],
        found_item: dict[str, Any],
        gemini: GeminiService,
        lost_image: Optional[tuple[bytes, str]] = None,
        found_image: Optional[tuple[bytes, str]] = None,
    ) -> tuple[HybridMatchComputation, AgentExecutionStep]:
        t0 = time.perf_counter()
        result = compute_hybrid_match(
            lost_item=lost_item,
            found_item=found_item,
            gemini=gemini,
            lost_image=lost_image,
            found_image=found_image,
        )
        elapsed = int((time.perf_counter() - t0) * 1000)
        return result, AgentExecutionStep(
            agent_name=self.name,
            action="hybrid_similarity_scoring",
            workflow_state=WorkflowState.CANDIDATE_MATCHES_EVALUATED,
            duration_ms=elapsed,
            summary=(
                f"Scored candidate match at {result.confidence_score}% "
                f"({result.match_status}, mode={result.ai_mode})."
            ),
            timestamp=utc_now_iso(),
        )


class VerificationAgent:
    """Agent 3: Crafts private ownership questions and scores claimant responses."""

    name = "Agent 3 — Verification Agent"

    def prepare_questions(
        self,
        found_title: str,
        found_category: str,
        distinguishing_features: str,
        gemini: GeminiService,
    ) -> tuple[list[str], AgentExecutionStep]:
        t0 = time.perf_counter()
        ai_questions = gemini.generate_verification_questions(
            item_title=found_title,
            item_category=found_category,
            distinguishing_features=distinguishing_features,
        )
        questions = (
            ai_questions[:4]
            if ai_questions
            else self._deterministic_questions(found_category)
        )

        elapsed = int((time.perf_counter() - t0) * 1000)
        return questions, AgentExecutionStep(
            agent_name=self.name,
            action="prepare_private_verification_questions",
            workflow_state=WorkflowState.VERIFICATION_QUESTIONS_PREPARED,
            duration_ms=elapsed,
            summary=f"Prepared {len(questions)} non-leading verification questions.",
            timestamp=utc_now_iso(),
        )

    @staticmethod
    def _deterministic_questions(category: str) -> list[str]:
        category_specific = {
            "Electronics": "Describe any lock-screen wallpaper, protective case mark, sticker, or serial/engraving digits.",
            "Bags": "List two specific items inside the bag or describe any keychain/zipper/patch detail.",
            "Documents": "State the issuing authority, cover color/sleeve detail, or exact full name on the document.",
            "Clothing": "Describe the garment size tag, inner lining, or any unique wear/mark.",
            "Accessories": "Describe any engraving, clasp mark, prescription/tint detail, or unique scuff.",
            "Books": "Describe any handwritten notes, bookmarks, stickers, or specific page markings inside.",
            "Keys": "State the number of keys, fob brand, or exact keychain charm attached.",
        }
        q1 = category_specific.get(
            category,
            "Describe a specific non-obvious mark, scratch, sticker, or internal detail.",
        )
        return [
            q1,
            "What unique personal detail distinguishes this item from an identical retail model?",
            "Where specifically within the reported area do you believe the item was dropped or left?",
        ]

    def assess_answers(
        self,
        distinguishing_features: str,
        qa_pairs: list[dict[str, str]],
        gemini: GeminiService,
    ) -> tuple[int, str]:
        ai_assess = gemini.assess_verification_answers(
            distinguishing_features, qa_pairs
        )
        feat_tokens = set(
            re.findall(r"[a-z0-9]{3,}", distinguishing_features.lower())
        )
        ans_text = " ".join(p["answer"] for p in qa_pairs).lower()
        ans_tokens = set(re.findall(r"[a-z0-9]{3,}", ans_text))

        if feat_tokens:
            overlap = len(feat_tokens & ans_tokens) / max(1, len(feat_tokens))
            det_score = int(round(min(100.0, overlap * 160.0)))
        else:
            det_score = 0

        if ai_assess is not None:
            blended = int(
                round(0.45 * det_score + 0.55 * ai_assess.alignment_score)
            )
            summary = (
                f"{ai_assess.assessment_summary} "
                f"(Token overlap check: {det_score}%)"
            )
            return max(0, min(100, blended)), summary

        return (
            det_score,
            f"Keyword overlap check against confidential finder notes: {det_score}%. "
            "Human finder inspection is required before approval.",
        )


class NotificationAgent:
    """Agent 4: Dispatches notifications on potential matches and verification updates."""

    name = "Agent 4 — Notification Agent"

    def notify_match(
        self,
        notifier: NotificationService,
        lost_owner_id: str,
        found_reporter_id: str,
        item_title: str,
        confidence_score: int,
        match_id: str,
    ) -> AgentExecutionStep:
        t0 = time.perf_counter()
        if lost_owner_id != found_reporter_id:
            notifier.send(
                user_id=lost_owner_id,
                notif_type=NotificationType.POTENTIAL_MATCH,
                title="Potential AI Match Detected",
                message=(
                    f"Findora AI found a {confidence_score}% confidence match for your lost report "
                    f"'{item_title}'. Review the breakdown and submit ownership verification."
                ),
                related_id=match_id,
            )
        elapsed = int((time.perf_counter() - t0) * 1000)
        return AgentExecutionStep(
            agent_name=self.name,
            action="dispatch_match_notification",
            workflow_state=WorkflowState.MATCH_NOTIFIED,
            duration_ms=elapsed,
            summary=f"Dispatched match alert for match {match_id}.",
            timestamp=utc_now_iso(),
        )


class RecoveryCoordinator:
    """Agent 5: Tracks verification workflow state transitions with mandatory human approval."""

    name = "Agent 5 — Recovery Coordinator"

    def record_transition(
        self, state: WorkflowState, summary: str
    ) -> AgentExecutionStep:
        return AgentExecutionStep(
            agent_name=self.name,
            action="state_transition",
            workflow_state=state,
            duration_ms=1,
            summary=summary,
            timestamp=utc_now_iso(),
        )


class AgentOrchestrator:
    """Controlled coordinator bridging scoped agents, repository, and notifications."""

    def __init__(
        self,
        repo: DataRepository,
        media: MediaStore,
        gemini: GeminiService,
        notifier: NotificationService,
    ) -> None:
        self._repo = repo
        self._media = media
        self._gemini = gemini
        self._notifier = notifier
        self._agent1 = ItemAnalysisAgent()
        self._agent2 = MatchingAgent()
        self._agent3 = VerificationAgent()
        self._agent4 = NotificationAgent()
        self._agent5 = RecoveryCoordinator()

    def _load_image_tuple(
        self, image_id: Optional[str]
    ) -> Optional[tuple[bytes, str]]:
        if not image_id:
            return None
        meta = self._repo.get_image_meta(image_id)
        if not meta:
            return None
        try:
            data = self._media.load(str(meta["storage_path"]))
            return data, str(meta["mime_type"])
        except FileNotFoundError:
            return None

    def analyze_new_item(
        self,
        title: str,
        category: str,
        color: str,
        description: str,
        image_id: Optional[str],
    ) -> AIImageAnalysis:
        img_bytes: Optional[bytes] = None
        mime_type: Optional[str] = None
        palette: list[list[int]] = []
        if image_id:
            meta = self._repo.get_image_meta(image_id)
            if meta:
                palette = meta.get("dominant_rgb_palette") or []
                loaded = self._load_image_tuple(image_id)
                if loaded:
                    img_bytes, mime_type = loaded

        analysis, _ = self._agent1.run(
            title=title,
            category=category,
            color=color,
            description=description,
            gemini=self._gemini,
            image_bytes=img_bytes,
            mime_type=mime_type,
            dominant_palette=palette,
        )
        return analysis

    def _get_matching_candidates(
        self, target_type: str
    ) -> list[dict[str, Any]]:
        """Retrieve active and matched reports without duplicates."""
        candidates = self._repo.list_items(
            report_type=target_type, status_filter="active"
        )
        candidates.extend(
            self._repo.list_items(
                report_type=target_type, status_filter="matched"
            )
        )

        unique_candidates: list[dict[str, Any]] = []
        seen_ids: set[str] = set()

        for candidate in candidates:
            candidate_id = candidate.get("id")
            if not candidate_id or candidate_id in seen_ids:
                continue
            seen_ids.add(candidate_id)
            unique_candidates.append(candidate)

        return unique_candidates

    def _build_match_record(
        self,
        lost_item: dict[str, Any],
        found_item: dict[str, Any],
        eval_res: HybridMatchComputation,
        step_match: AgentExecutionStep,
        existing: Optional[dict[str, Any]],
    ) -> tuple[dict[str, Any], str]:
        """Build a match record while preserving existing workflow state."""
        trace: list[dict[str, Any]] = [
            step_match.model_dump(mode="json")
        ]
        questions: list[str] = []
        workflow_state = WorkflowState.CANDIDATE_MATCHES_EVALUATED

        if eval_res.confidence_score >= 55:
            questions, step_verif = self._agent3.prepare_questions(
                found_title=str(found_item.get("title") or ""),
                found_category=str(found_item.get("category") or "Other"),
                distinguishing_features=str(
                    found_item.get("distinguishing_features") or ""
                ),
                gemini=self._gemini,
            )
            trace.append(step_verif.model_dump(mode="json"))
            workflow_state = WorkflowState.VERIFICATION_QUESTIONS_PREPARED

        match_id = (
            existing["id"]
            if existing
            else f"match_{uuid.uuid4().hex[:16]}"
        )
        now_iso = utc_now_iso()

        should_notify = (
            eval_res.confidence_score >= 55
            and (existing is None or not existing.get("notified_at"))
        )
        notified_at = existing.get("notified_at") if existing else None

        if should_notify:
            step_notif = self._agent4.notify_match(
                notifier=self._notifier,
                lost_owner_id=str(lost_item["reporter_id"]),
                found_reporter_id=str(found_item["reporter_id"]),
                item_title=str(lost_item["title"]),
                confidence_score=eval_res.confidence_score,
                match_id=match_id,
            )
            trace.append(step_notif.model_dump(mode="json"))
            notified_at = now_iso
            workflow_state = WorkflowState.MATCH_NOTIFIED

        verification_status = (
            existing.get("verification_status")
            if existing
            else VerificationStatus.UNREQUESTED.value
        )

        preserved_states = (
            WorkflowState.VERIFICATION_SUBMITTED.value,
            WorkflowState.UNDER_FINDER_REVIEW.value,
            WorkflowState.APPROVED_FOR_HANDOVER.value,
            WorkflowState.RECOVERED.value,
        )
        if existing and existing.get("workflow_state") in preserved_states:
            workflow_state = WorkflowState(existing["workflow_state"])

        record = {
            "id": match_id,
            "lost_item_id": lost_item["id"],
            "found_item_id": found_item["id"],
            "lost_reporter_id": lost_item["reporter_id"],
            "found_reporter_id": found_item["reporter_id"],
            "match_status": eval_res.match_status,
            "item_category": str(lost_item.get("category") or "Other"),
            "visual_similarity": eval_res.visual_similarity,
            "description_similarity": eval_res.description_similarity,
            "location_proximity": eval_res.location_proximity,
            "time_proximity": eval_res.time_proximity,
            "deterministic_score": eval_res.deterministic_score,
            "ai_raw_score": eval_res.ai_raw_score,
            "confidence_score": eval_res.confidence_score,
            "ai_mode": eval_res.ai_mode,
            "matching_characteristics": eval_res.matching_characteristics,
            "differences": eval_res.differences,
            "reasoning": eval_res.reasoning,
            "recommended_action": eval_res.recommended_action,
            "verification_questions": questions
            or (existing.get("verification_questions") if existing else []),
            "verification_status": verification_status,
            "workflow_state": workflow_state.value,
            "agent_trace": trace,
            "notified_at": notified_at,
            "created_at": existing["created_at"] if existing else now_iso,
            "updated_at": now_iso,
        }

        return record, match_id

    def _update_matched_item_statuses(
        self,
        lost_item: dict[str, Any],
        found_item: dict[str, Any],
    ) -> None:
        """Mark reports as matched when their current status is active."""
        if lost_item.get("status") == "active":
            self._repo.update_item(
                lost_item["id"], {"status": "matched"}
            )

        if found_item.get("status") == "active":
            self._repo.update_item(
                found_item["id"], {"status": "matched"}
            )

    def run_matching_for_item(
        self, source_item: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """Evaluate source_item against opposite-type active reports."""
        source_type = source_item.get("report_type")
        target_type = "found" if source_type == "lost" else "lost"

        candidates = self._get_matching_candidates(target_type)
        source_img = self._load_image_tuple(source_item.get("image_id"))
        results: list[dict[str, Any]] = []

        for candidate in candidates:
            # Skip pairs reported by the same user.
            if candidate.get("reporter_id") == source_item.get("reporter_id"):
                continue

            lost_item = source_item if source_type == "lost" else candidate
            found_item = candidate if source_type == "lost" else source_item

            candidate_img = self._load_image_tuple(candidate.get("image_id"))
            lost_img = source_img if source_type == "lost" else candidate_img
            found_img = candidate_img if source_type == "lost" else source_img

            eval_res, step_match = self._agent2.run(
                lost_item=lost_item,
                found_item=found_item,
                gemini=self._gemini,
                lost_image=lost_img,
                found_image=found_img,
            )

            if eval_res.confidence_score < 35:
                continue

            existing = self._repo.find_match_by_pair(
                lost_item["id"], found_item["id"]
            )
            record, match_id = self._build_match_record(
                lost_item=lost_item,
                found_item=found_item,
                eval_res=eval_res,
                step_match=step_match,
                existing=existing,
            )

            saved = self._repo.upsert_match(match_id, record)
            results.append(saved)

            if eval_res.confidence_score >= 55:
                self._update_matched_item_statuses(lost_item, found_item)

        results.sort(
            key=lambda result: int(result.get("confidence_score") or 0),
            reverse=True,
        )
        return results

    def assess_claim_answers(
        self,
        found_item: dict[str, Any],
        qa_pairs: list[dict[str, str]],
    ) -> tuple[int, str]:
        return self._agent3.assess_answers(
            distinguishing_features=str(
                found_item.get("distinguishing_features") or ""
            ),
            qa_pairs=qa_pairs,
            gemini=self._gemini,
        )

    def coordinator_step(
        self, state: WorkflowState, summary: str
    ) -> dict[str, Any]:
        return self._agent5.record_transition(
            state, summary
        ).model_dump(mode="json")
