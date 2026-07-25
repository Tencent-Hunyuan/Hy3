"""Structured model outputs and evidence contracts."""

from __future__ import annotations

import re
from collections.abc import Iterable
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Answerability(str, Enum):
    SUPPORTED = "supported"
    PARTIAL = "partial"
    INSUFFICIENT = "insufficient"


class EvidenceSource(StrictModel):
    """One candidate passage whose location was created by the local server."""

    source_id: str = Field(min_length=1, max_length=160)
    document_title: str = Field(min_length=1, max_length=500)
    location: str = Field(min_length=1, max_length=500)
    excerpt: str = Field(min_length=1)


class GroundedClaim(StrictModel):
    text: str = Field(min_length=1)
    source_ids: list[str] = Field(min_length=1, max_length=8)

    @field_validator("source_ids")
    @classmethod
    def unique_source_ids(cls, values: list[str]) -> list[str]:
        return list(dict.fromkeys(values))


class GroundedExplanation(StrictModel):
    answerability: Answerability
    summary: str = Field(min_length=1)
    summary_source_ids: list[str] = Field(default_factory=list, max_length=8)
    claims: list[GroundedClaim] = Field(default_factory=list, max_length=20)
    unknowns: list[str] = Field(default_factory=list, max_length=10)
    next_step: str | None = None

    @model_validator(mode="after")
    def evidence_required_for_supported_answer(self) -> GroundedExplanation:
        if self.answerability is Answerability.INSUFFICIENT:
            if self.summary_source_ids or self.claims:
                raise ValueError("an insufficient explanation cannot contain grounded claims")
        else:
            if not self.summary_source_ids:
                raise ValueError("a supported or partial explanation must cite its summary")
            if not self.claims:
                raise ValueError("a supported or partial explanation must contain cited claims")
        return self


class ConfirmedPoint(StrictModel):
    learner_point: str = Field(min_length=1)
    feedback: str = Field(min_length=1)
    source_ids: list[str] = Field(min_length=1, max_length=8)


class Omission(StrictModel):
    missing_point: str = Field(min_length=1)
    why_it_matters: str = Field(min_length=1)
    source_ids: list[str] = Field(min_length=1, max_length=8)


class Misconception(StrictModel):
    learner_claim: str = Field(min_length=1)
    correction: str = Field(min_length=1)
    why: str = Field(min_length=1)
    source_ids: list[str] = Field(min_length=1, max_length=8)


class TeachBackDiagnosis(StrictModel):
    answerability: Answerability
    confirmed: list[ConfirmedPoint] = Field(default_factory=list, max_length=20)
    omissions: list[Omission] = Field(default_factory=list, max_length=20)
    misconceptions: list[Misconception] = Field(default_factory=list, max_length=20)
    uncertain: list[str] = Field(default_factory=list, max_length=10)
    next_step: str = Field(min_length=1)

    @model_validator(mode="after")
    def supported_diagnosis_has_evidence(self) -> TeachBackDiagnosis:
        evidence_items = self.confirmed or self.omissions or self.misconceptions
        if self.answerability is Answerability.INSUFFICIENT and evidence_items:
            raise ValueError("an insufficient diagnosis cannot contain evidence-backed feedback")
        if self.answerability is not Answerability.INSUFFICIENT and not evidence_items:
            raise ValueError(
                "a supported or partial diagnosis must contain evidence-backed feedback"
            )
        return self


class QuestionType(str, Enum):
    SHORT_ANSWER = "short_answer"
    EXPLAIN_WHY = "explain_why"
    COMPARE = "compare"
    APPLY = "apply"
    CORRECT_THE_CLAIM = "correct_the_claim"


class Difficulty(str, Enum):
    BEGINNER = "beginner"
    INTERMEDIATE = "intermediate"
    ADVANCED = "advanced"


class ReviewQuestion(StrictModel):
    question_id: str = Field(pattern=r"^q[1-9][0-9]*$")
    prompt: str = Field(min_length=1)
    question_type: QuestionType
    difficulty: Difficulty
    targets: list[str] = Field(min_length=1, max_length=6)
    source_ids: list[str] = Field(min_length=1, max_length=8)
    answer_key: str = Field(min_length=1)
    rubric: list[str] = Field(min_length=1, max_length=8)


class ReviewQuestionSet(StrictModel):
    answerability: Answerability
    questions: list[ReviewQuestion] = Field(default_factory=list, max_length=10)
    study_advice: str = Field(min_length=1)

    @model_validator(mode="after")
    def supported_set_has_questions(self) -> ReviewQuestionSet:
        if self.answerability is Answerability.INSUFFICIENT and self.questions:
            raise ValueError("an insufficient review set cannot contain grounded questions")
        if self.answerability is not Answerability.INSUFFICIENT and not self.questions:
            raise ValueError("a supported or partial review set must contain questions")
        question_ids = [question.question_id for question in self.questions]
        if len(question_ids) != len(set(question_ids)):
            raise ValueError("review question IDs must be unique")
        return self


StructuredOutput = GroundedExplanation | TeachBackDiagnosis | ReviewQuestionSet

_NON_FORMATIVE_PATTERNS = (
    re.compile(
        r"\b(?:your|the learner(?:'s)?|learner's)\s+"
        r"(?:grade|score|mastery(?:\s+level)?)\b",
        flags=re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:you|the learner)\s+(?:have\s+|has\s+)?"
        r"(?:clearly\s+|fully\s+|definitively\s+)?mastered\b",
        flags=re.IGNORECASE,
    ),
    re.compile(
        r"\b(?:assign(?:ed)?|give|gave)\s+(?:you|the learner)\s+"
        r"(?:a\s+)?(?:grade|score)\b",
        flags=re.IGNORECASE,
    ),
    re.compile(
        r"(?:你的|您的|学习者的|学生的)"
        r"(?:评分|打分|得分|成绩|掌握度|掌握水平)"
    ),
    re.compile(
        r"(?:你|您|学习者|学生)"
        r"(?:已经|已|完全|彻底|充分)?掌握"
    ),
    re.compile(r"(?:给|为)(?:你|您|学习者|学生)(?:评分|打分)"),
)


def iter_source_ids(result: StructuredOutput) -> Iterable[str]:
    """Yield every source ID referenced by a structured model result."""

    if isinstance(result, GroundedExplanation):
        yield from result.summary_source_ids
        for claim in result.claims:
            yield from claim.source_ids
    elif isinstance(result, TeachBackDiagnosis):
        for item in result.confirmed:
            yield from item.source_ids
        for item in result.omissions:
            yield from item.source_ids
        for item in result.misconceptions:
            yield from item.source_ids
    else:
        for question in result.questions:
            yield from question.source_ids


def validate_source_ids(
    result: StructuredOutput, allowed_source_ids: Iterable[str]
) -> StructuredOutput:
    """Reject citations that were not in the evidence supplied to the model."""

    allowed = set(allowed_source_ids)
    unknown = sorted(set(iter_source_ids(result)) - allowed)
    if unknown:
        raise ValueError(f"unknown source_ids: {', '.join(unknown)}")
    return result


def validate_formative_language(result: StructuredOutput) -> StructuredOutput:
    """Reject common grading and definitive-mastery claims in free-text fields."""

    serialized = result.model_dump_json()
    for pattern in _NON_FORMATIVE_PATTERNS:
        if pattern.search(serialized):
            raise ValueError("output violates the formative-only language policy")
    return result
