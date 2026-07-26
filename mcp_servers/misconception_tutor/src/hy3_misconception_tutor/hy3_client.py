"""Defensive OpenAI-compatible client for Hy3 structured learning tasks."""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from typing import Any, TypeVar

from openai import AsyncOpenAI
from pydantic import BaseModel, ValidationError

from . import prompts
from .schemas import (
    EvidenceSource,
    GroundedExplanation,
    ReviewQuestionSet,
    TeachBackDiagnosis,
    validate_formative_language,
    validate_source_ids,
)

OutputT = TypeVar("OutputT", bound=BaseModel)


class Hy3ClientError(RuntimeError):
    """Safe, actionable error from an Hy3-backed operation."""


class Hy3ResponseError(Hy3ClientError):
    """The endpoint returned content that could not be safely validated."""


def bound_evidence(
    evidence: Sequence[EvidenceSource], *, max_characters: int
) -> list[EvidenceSource]:
    """Return the exact bounded evidence snapshot that may be sent to Hy3."""

    if not evidence:
        raise Hy3ClientError("No local evidence was supplied; the model was not called.")

    selected: list[EvidenceSource] = []
    remaining = max_characters
    for item in evidence:
        fixed_cost = len(item.source_id) + len(item.document_title) + len(item.location)
        available = remaining - fixed_cost
        if available <= 0:
            break
        excerpt = item.excerpt[:available]
        if not excerpt:
            break
        selected.append(item.model_copy(update={"excerpt": excerpt}))
        remaining -= fixed_cost + len(excerpt)
        if remaining <= 0:
            break
    if not selected:
        raise Hy3ClientError("The evidence budget is too small for any source.")
    return selected


class Hy3Client:
    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str = "hy3",
        timeout_seconds: int = 120,
        reasoning_effort: str = "low",
        max_evidence_chars: int = 48_000,
        max_output_tokens: int = 16_000,
        client: Any | None = None,
    ) -> None:
        if not api_key:
            raise ValueError("api_key cannot be empty")
        self.model = model
        self.reasoning_effort = reasoning_effort
        self.max_evidence_chars = max_evidence_chars
        self.max_output_tokens = max_output_tokens
        self._client = client or AsyncOpenAI(
            api_key=api_key,
            base_url=base_url,
            timeout=timeout_seconds,
            max_retries=0,
        )

    async def explain(
        self,
        *,
        question: str,
        evidence: Sequence[EvidenceSource],
        learner_level: str = "intermediate",
        language: str = "auto",
    ) -> GroundedExplanation:
        bounded = self._bound_evidence(evidence)
        user = prompts.explanation_payload(
            question=question,
            learner_level=learner_level,
            language=language,
            evidence=bounded,
            output_schema=GroundedExplanation,
        )
        return await self._structured_call(GroundedExplanation, user, bounded)

    async def diagnose(
        self,
        *,
        topic: str,
        learner_explanation: str,
        evidence: Sequence[EvidenceSource],
        learner_level: str = "intermediate",
        language: str = "auto",
    ) -> TeachBackDiagnosis:
        bounded = self._bound_evidence(evidence)
        user = prompts.diagnosis_payload(
            topic=topic,
            learner_explanation=learner_explanation,
            learner_level=learner_level,
            language=language,
            evidence=bounded,
            output_schema=TeachBackDiagnosis,
        )
        return await self._structured_call(TeachBackDiagnosis, user, bounded)

    async def review_questions(
        self,
        *,
        topic: str,
        focus_gaps: Sequence[str],
        evidence: Sequence[EvidenceSource],
        question_count: int = 3,
        difficulty: str = "intermediate",
        language: str = "auto",
    ) -> ReviewQuestionSet:
        if not 1 <= question_count <= 10:
            raise ValueError("question_count must be between 1 and 10")
        bounded = self._bound_evidence(evidence)
        user = prompts.review_payload(
            topic=topic,
            focus_gaps=list(focus_gaps),
            question_count=question_count,
            difficulty=difficulty,
            language=language,
            evidence=bounded,
            output_schema=ReviewQuestionSet,
        )

        def validate_count(result: ReviewQuestionSet) -> None:
            if (
                result.answerability.value != "insufficient"
                and len(result.questions) != question_count
            ):
                raise ValueError(
                    f"expected exactly {question_count} questions, received {len(result.questions)}"
                )

        return await self._structured_call(
            ReviewQuestionSet,
            user,
            bounded,
            validate_result=validate_count,
        )

    def _bound_evidence(self, evidence: Sequence[EvidenceSource]) -> list[EvidenceSource]:
        return bound_evidence(
            evidence,
            max_characters=self.max_evidence_chars,
        )

    async def _structured_call(
        self,
        schema: type[OutputT],
        user_payload: str,
        evidence: Sequence[EvidenceSource],
        *,
        validate_result: Callable[[OutputT], None] | None = None,
    ) -> OutputT:
        messages: list[dict[str, str]] = [
            {"role": "system", "content": prompts.BASE_SYSTEM_PROMPT},
            {"role": "user", "content": user_payload},
        ]
        allowed_ids = {item.source_id for item in evidence}
        last_error = "unknown validation error"

        for attempt in range(2):
            try:
                response = await self._client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    max_tokens=self.max_output_tokens,
                    response_format={
                        "type": "json_schema",
                        "json_schema": {
                            "name": schema.__name__,
                            "schema": schema.model_json_schema(),
                        },
                    },
                    extra_body={"reasoning_effort": self.reasoning_effort},
                )
            except Exception as exc:  # OpenAI-compatible providers vary by exception type.
                raise Hy3ClientError(f"Hy3 API request failed: {type(exc).__name__}") from exc

            raw = ""
            try:
                raw = self._message_content(response)
                parsed = schema.model_validate_json(self._extract_json(raw))
                validate_source_ids(parsed, allowed_ids)
                validate_formative_language(parsed)
                if validate_result is not None:
                    validate_result(parsed)
                return parsed
            except (
                Hy3ResponseError,
                ValidationError,
                ValueError,
                json.JSONDecodeError,
            ) as exc:
                last_error = str(exc)
                if attempt == 0:
                    messages.extend(
                        [
                            {
                                "role": "assistant",
                                "content": raw[:20_000] or "{}",
                            },
                            {
                                "role": "user",
                                "content": prompts.repair_payload(last_error, schema),
                            },
                        ]
                    )

        raise Hy3ResponseError(
            f"Hy3 returned invalid structured output after one repair attempt: {last_error[:500]}"
        )

    @staticmethod
    def _message_content(response: Any) -> str:
        try:
            content = response.choices[0].message.content
        except (AttributeError, IndexError, TypeError) as exc:
            raise Hy3ResponseError("Hy3 response did not contain a message.") from exc
        if not isinstance(content, str) or not content.strip():
            raise Hy3ResponseError("Hy3 response message was empty.")
        return content

    @staticmethod
    def _extract_json(content: str) -> str:
        stripped = content.strip()
        fence = re.fullmatch(
            r"```(?:json)?\s*(\{.*\})\s*```", stripped, flags=re.IGNORECASE | re.DOTALL
        )
        return fence.group(1) if fence else stripped
