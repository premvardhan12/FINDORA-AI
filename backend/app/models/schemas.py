"""Strict Pydantic models and enums for FINDORA AI."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


class ItemCategory(str, Enum):
    ELECTRONICS = "Electronics"
    BAGS = "Bags"
    DOCUMENTS = "Documents"
    CLOTHING = "Clothing"
    ACCESSORIES = "Accessories"
    BOOKS = "Books"
    KEYS = "Keys"
    OTHER = "Other"


class ReportType(str, Enum):
    LOST = "lost"
    FOUND = "found"


class ItemStatus(str, Enum):
    ACTIVE = "active"
    MATCHED = "matched"
    VERIFICATION_PENDING = "verification_pending"
    RECOVERED = "recovered"
    ARCHIVED = "archived"


class WorkflowState(str, Enum):
    REPORT_INGESTED = "report_ingested"
    ITEM_ANALYZED = "item_analyzed"
    CANDIDATE_MATCHES_EVALUATED = "candidate_matches_evaluated"
    VERIFICATION_QUESTIONS_PREPARED = "verification_questions_prepared"
    MATCH_NOTIFIED = "match_notified"
    VERIFICATION_SUBMITTED = "verification_submitted"
    UNDER_FINDER_REVIEW = "under_finder_review"
    APPROVED_FOR_HANDOVER = "approved_for_handover"
    REJECTED = "rejected"
    RECOVERED = "recovered"


class VerificationStatus(str, Enum):
    UNREQUESTED = "unrequested"
    PENDING_REVIEW = "pending_review"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"


class NotificationType(str, Enum):
    POTENTIAL_MATCH = "potential_match"
    RECOVERY_REQUESTED = "recovery_requested"
    VERIFICATION_REQUESTED = "verification_requested"
    RECOVERY_APPROVED = "recovery_approved"
    RECOVERY_REJECTED = "recovery_rejected"
    RECOVERY_COMPLETED = "recovery_completed"


class AuthUser(BaseModel):
    uid: str = Field(..., min_length=1, max_length=128)
    email: EmailStr
    display_name: str = Field(default="Findora User", min_length=1, max_length=100)
    role: Literal["user", "moderator"] = "user"
    auth_provider: Literal["firebase", "local_dev"] = "firebase"


class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    display_name: str = Field(..., min_length=2, max_length=80)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(..., min_length=1, max_length=128)


class AuthTokenResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    user: AuthUser


class NotificationPreferences(BaseModel):
    in_app_enabled: bool = True
    email_enabled: bool = False
    match_alerts: bool = True
    recovery_alerts: bool = True


class AIImageAnalysis(BaseModel):
    status: Literal["analyzed", "unconfigured", "failed", "no_image"] = "no_image"
    model_used: Optional[str] = None
    detected_object: Optional[str] = None
    visual_attributes: list[str] = Field(default_factory=list)
    dominant_colors: list[str] = Field(default_factory=list)
    brand_guess: Optional[str] = None
    condition_notes: Optional[str] = None
    summary: Optional[str] = None
    dominant_rgb_palette: list[list[int]] = Field(default_factory=list)


class ImageUploadResponse(BaseModel):
    image_id: str
    mime_type: str
    width: int
    height: int
    size_bytes: int
    sha256: str
    exif_stripped: bool = True


class LostItemCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=120)
    category: ItemCategory
    description: str = Field(..., min_length=10, max_length=1500)
    brand: Optional[str] = Field(default=None, max_length=80)
    color: str = Field(..., min_length=2, max_length=50)
    event_time: datetime
    general_location: str = Field(..., min_length=2, max_length=160)
    additional_characteristics: Optional[str] = Field(default=None, max_length=800)
    image_id: Optional[str] = Field(default=None, max_length=128)

    @field_validator("brand", "additional_characteristics", "image_id", mode="before")
    @classmethod
    def empty_str_to_none(cls, v: object) -> object:
        if isinstance(v, str) and not v.strip():
            return None
        return v


class FoundItemCreate(BaseModel):
    title: str = Field(..., min_length=2, max_length=120)
    category: ItemCategory
    description: str = Field(..., min_length=10, max_length=1500)
    brand: Optional[str] = Field(default=None, max_length=80)
    color: str = Field(..., min_length=2, max_length=50)
    event_time: datetime
    general_location: str = Field(..., min_length=2, max_length=160)
    distinguishing_features: str = Field(..., min_length=5, max_length=1000)
    exact_storage_location: Optional[str] = Field(default=None, max_length=300)
    image_id: Optional[str] = Field(default=None, max_length=128)

    @field_validator("brand", "exact_storage_location", "image_id", mode="before")
    @classmethod
    def empty_str_to_none(cls, v: object) -> object:
        if isinstance(v, str) and not v.strip():
            return None
        return v


class ItemPublicView(BaseModel):
    """Sanitized item representation safe for discovery & cross-user match views."""

    id: str
    report_type: ReportType
    title: str
    category: ItemCategory
    description: str
    brand: Optional[str] = None
    color: str
    event_time: datetime
    general_location: str
    status: ItemStatus
    created_at: datetime
    is_mine: bool = False
    image_url: Optional[str] = None
    image_restricted: bool = False
    ai_summary: Optional[str] = None
    ai_attributes: list[str] = Field(default_factory=list)


class ItemOwnerView(ItemPublicView):
    """Full item view returned ONLY to the item's authenticated reporter."""

    additional_characteristics: Optional[str] = None
    distinguishing_features: Optional[str] = None
    exact_storage_location: Optional[str] = None
    ai_analysis: Optional[AIImageAnalysis] = None


class AgentExecutionStep(BaseModel):
    agent_name: str
    action: str
    workflow_state: WorkflowState
    duration_ms: int = Field(ge=0)
    summary: str
    timestamp: datetime


class MatchSummaryResponse(BaseModel):
    id: str
    lost_item_id: str
    found_item_id: str
    match_status: Literal["strong_match", "potential_match", "weak_match", "no_match"]
    item_category: str
    visual_similarity: Literal["high", "medium", "low", "unavailable"]
    description_similarity: Literal["high", "medium", "low"]
    location_proximity: Literal["high", "medium", "low"]
    time_proximity: Literal["high", "medium", "low"]
    deterministic_score: int = Field(..., ge=0, le=100)
    ai_raw_score: Optional[int] = Field(default=None, ge=0, le=100)
    confidence_score: int = Field(..., ge=0, le=100)
    ai_mode: Literal["gemini_hybrid", "deterministic_only"]
    matching_characteristics: list[str] = Field(default_factory=list)
    differences: list[str] = Field(default_factory=list)
    reasoning: str
    recommended_action: Literal[
        "request_owner_verification", "review_details", "no_action"
    ]
    verification_questions: list[str] = Field(default_factory=list)
    verification_status: VerificationStatus = VerificationStatus.UNREQUESTED
    workflow_state: WorkflowState = WorkflowState.CANDIDATE_MATCHES_EVALUATED
    agent_trace: list[AgentExecutionStep] = Field(default_factory=list)
    lost_item: Optional[ItemPublicView] = None
    found_item: Optional[ItemPublicView] = None
    viewer_role: Literal["owner", "finder", "unknown"] = "unknown"
    created_at: datetime
    updated_at: datetime


class MatchRunResponse(BaseModel):
    evaluated_pairs: int
    matches: list[MatchSummaryResponse]
    ai_mode: Literal["gemini_hybrid", "deterministic_only"]


class VerificationAnswerItem(BaseModel):
    question: str = Field(..., min_length=3, max_length=300)
    answer: str = Field(..., min_length=1, max_length=500)


class RecoveryRequestCreate(BaseModel):
    match_id: str = Field(..., min_length=3, max_length=128)
    answers: list[VerificationAnswerItem] = Field(..., min_length=1, max_length=5)
    claimant_note: Optional[str] = Field(default=None, max_length=500)


class RecoveryDecisionRequest(BaseModel):
    decision: Literal["approve", "reject"]
    reviewer_note: str = Field(..., min_length=3, max_length=500)
    handover_instructions: Optional[str] = Field(default=None, max_length=600)


class RecoveryRequestView(BaseModel):
    """Privacy-preserving recovery view scoped to claimant or finder."""

    id: str
    match_id: str
    lost_item_id: str
    found_item_id: str
    item_title: str
    viewer_role: Literal["claimant", "finder"]
    status: VerificationStatus
    workflow_state: WorkflowState
    questions: list[str] = Field(default_factory=list)
    answers: list[VerificationAnswerItem] = Field(default_factory=list)
    claimant_note: Optional[str] = None
    verification_match_score: Optional[int] = Field(default=None, ge=0, le=100)
    ai_verification_assessment: Optional[str] = None
    reviewer_note: Optional[str] = None
    handover_instructions: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class NotificationView(BaseModel):
    id: str
    user_id: str
    type: NotificationType
    title: str
    message: str
    related_id: Optional[str] = None
    read: bool = False
    email_dispatched: bool = False
    created_at: datetime


class NotificationListResponse(BaseModel):
    unread_count: int
    items: list[NotificationView]


class DashboardCategoryStat(BaseModel):
    category: str
    lost: int
    found: int
    recovered: int


class DashboardTrendPoint(BaseModel):
    date: str
    lost: int
    found: int
    matches: int


class DashboardAnalyticsResponse(BaseModel):
    total_lost_reports: int
    total_found_reports: int
    potential_ai_matches: int
    successfully_recovered_items: int
    pending_verifications: int
    average_match_confidence: float
    recovery_rate_percent: float
    category_breakdown: list[DashboardCategoryStat]
    activity_trend: list[DashboardTrendPoint]
    confidence_distribution: list[dict[str, int | str]]
    recent_reports: list[ItemPublicView]
    recent_matches: list[MatchSummaryResponse]
    recent_activity: list[dict[str, str]]
    system_capabilities: dict[str, str | bool]
