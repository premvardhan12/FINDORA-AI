"""Google Gemini multimodal AI service using the official google-genai SDK."""

from __future__ import annotations

import logging
from typing import Literal, Optional

from pydantic import BaseModel, Field

from app.core.config import Settings, get_settings

logger = logging.getLogger("findora.gemini")


class GeminiItemAnalysisOutput(BaseModel):
    detected_object: str = Field(..., max_length=120)
    visual_attributes: list[str] = Field(default_factory=list, max_length=8)
    dominant_colors: list[str] = Field(default_factory=list, max_length=5)
    brand_guess: Optional[str] = Field(default=None, max_length=80)
    condition_notes: Optional[str] = Field(default=None, max_length=240)
    summary: str = Field(..., max_length=400)


class GeminiPairMatchOutput(BaseModel):
    visual_similarity: Literal["high", "medium", "low", "unavailable"]
    semantic_similarity: Literal["high", "medium", "low"]
    ai_raw_confidence: int = Field(..., ge=0, le=100)
    matching_characteristics: list[str] = Field(default_factory=list, max_length=6)
    differences: list[str] = Field(default_factory=list, max_length=6)
    reasoning: str = Field(..., max_length=500)


class GeminiVerificationQuestionsOutput(BaseModel):
    questions: list[str] = Field(..., min_length=2, max_length=4)


class GeminiAnswerAssessmentOutput(BaseModel):
    alignment_score: int = Field(..., ge=0, le=100)
    assessment_summary: str = Field(..., max_length=500)


class GeminiService:
    """Wrapper around google-genai SDK with strict Pydantic validation."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._client = None

    @property
    def is_configured(self) -> bool:
        return self._settings.gemini_configured

    @property
    def model_name(self) -> str:
        return self._settings.gemini_model

    def _get_client(self):
        if not self.is_configured:
            return None
        if self._client is None:
            try:
                from google import genai

                self._client = genai.Client(api_key=self._settings.gemini_api_key)
            except Exception as exc:
                logger.warning("Gemini client init failed: %s", type(exc).__name__)
                return None
        return self._client

    def analyze_item(
        self,
        title: str,
        category: str,
        color: str,
        description: str,
        image_bytes: Optional[bytes] = None,
        mime_type: Optional[str] = None,
    ) -> Optional[GeminiItemAnalysisOutput]:
        client = self._get_client()
        if client is None:
            return None

        from google.genai import types

        prompt = (
            "You are FINDORA AI's Item Analysis Agent. Analyze the lost/found item below. "
            "Extract concrete visual and descriptive traits only from the provided text and image. "
            "Do not invent serial numbers or unseen details.\n\n"
            f"Title: {title}\n"
            f"Category: {category}\n"
            f"Reported Color: {color}\n"
            f"Description: {description}\n"
        )
        contents: list[object] = []
        if image_bytes and mime_type:
            contents.append(types.Part.from_bytes(data=image_bytes, mime_type=mime_type))
        contents.append(prompt)

        try:
            response = client.models.generate_content(
                model=self._settings.gemini_model,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=GeminiItemAnalysisOutput,
                    temperature=0.2,
                ),
            )
            if not response.text:
                return None
            return GeminiItemAnalysisOutput.model_validate_json(response.text)
        except Exception as exc:
            logger.warning("Gemini analyze_item failed: %s", type(exc).__name__)
            return None

    def compare_items(
        self,
        lost_public: dict[str, object],
        found_public: dict[str, object],
        lost_image: Optional[tuple[bytes, str]] = None,
        found_image: Optional[tuple[bytes, str]] = None,
    ) -> Optional[GeminiPairMatchOutput]:
        client = self._get_client()
        if client is None:
            return None

        from google.genai import types

        prompt = (
            "You are FINDORA AI's Matching Agent. Compare one LOST item report and one FOUND item report. "
            "Evaluate visual similarity (if images provided), object category, color, brand, and descriptive cues. "
            "Be conservative and list both matching characteristics and concrete differences. "
            "Never declare ownership.\n\n"
            f"LOST ITEM: title={lost_public.get('title')}, category={lost_public.get('category')}, "
            f"color={lost_public.get('color')}, brand={lost_public.get('brand')}, "
            f"location={lost_public.get('general_location')}, time={lost_public.get('event_time')}, "
            f"description={lost_public.get('description')}\n"
            f"FOUND ITEM (public): title={found_public.get('title')}, category={found_public.get('category')}, "
            f"color={found_public.get('color')}, brand={found_public.get('brand')}, "
            f"location={found_public.get('general_location')}, time={found_public.get('event_time')}, "
            f"description={found_public.get('description')}\n"
        )
        contents: list[object] = []
        if lost_image:
            contents.append(types.Part.from_bytes(data=lost_image[0], mime_type=lost_image[1]))
        if found_image:
            contents.append(types.Part.from_bytes(data=found_image[0], mime_type=found_image[1]))
        contents.append(prompt)

        try:
            response = client.models.generate_content(
                model=self._settings.gemini_model,
                contents=contents,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=GeminiPairMatchOutput,
                    temperature=0.15,
                ),
            )
            if not response.text:
                return None
            return GeminiPairMatchOutput.model_validate_json(response.text)
        except Exception as exc:
            logger.warning("Gemini compare_items failed: %s", type(exc).__name__)
            return None

    def generate_verification_questions(
        self,
        item_title: str,
        item_category: str,
        distinguishing_features: str,
    ) -> Optional[list[str]]:
        client = self._get_client()
        if client is None:
            return None

        from google.genai import types

        prompt = (
            "You are FINDORA AI's Verification Agent. Based on the confidential distinguishing features supplied by a finder, "
            "generate 3 concise, non-leading verification questions to test whether a claimant is the true owner. "
            "CRITICAL RULE: NEVER reveal, quote, or hint at the answer or private details in the questions!\n\n"
            f"Item Title: {item_title}\n"
            f"Category: {item_category}\n"
            f"Confidential Distinguishing Features: {distinguishing_features}\n"
        )
        try:
            response = client.models.generate_content(
                model=self._settings.gemini_model,
                contents=[prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=GeminiVerificationQuestionsOutput,
                    temperature=0.2,
                ),
            )
            if not response.text:
                return None
            parsed = GeminiVerificationQuestionsOutput.model_validate_json(response.text)
            return parsed.questions
        except Exception as exc:
            logger.warning("Gemini generate_verification_questions failed: %s", type(exc).__name__)
            return None

    def assess_verification_answers(
        self,
        distinguishing_features: str,
        qa_pairs: list[dict[str, str]],
    ) -> Optional[GeminiAnswerAssessmentOutput]:
        client = self._get_client()
        if client is None:
            return None

        from google.genai import types

        formatted_qa = "\n".join(
            f"- Q: {pair['question']}\n  Claimant Answer: {pair['answer']}"
            for pair in qa_pairs
        )
        prompt = (
            "You are FINDORA AI's Verification Agent assisting a human finder. "
            "Compare the claimant's answers against the finder's confidential distinguishing features. "
            "Output a factual alignment score (0-100) and a brief neutral comparison summary for the finder. "
            "Do not make a final approval decision.\n\n"
            f"Finder's Confidential Notes: {distinguishing_features}\n"
            f"Claimant Responses:\n{formatted_qa}\n"
        )
        try:
            response = client.models.generate_content(
                model=self._settings.gemini_model,
                contents=[prompt],
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_schema=GeminiAnswerAssessmentOutput,
                    temperature=0.1,
                ),
            )
            if not response.text:
                return None
            return GeminiAnswerAssessmentOutput.model_validate_json(response.text)
        except Exception as exc:
            logger.warning("Gemini assess_verification_answers failed: %s", type(exc).__name__)
            return None


def get_gemini_service() -> GeminiService:
    return GeminiService(get_settings())
