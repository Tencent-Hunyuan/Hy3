from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import pytest

from hy3_misconception_tutor.hy3_client import (
    Hy3Client,
    Hy3ClientError,
    Hy3ResponseError,
)
from hy3_misconception_tutor.schemas import EvidenceSource


class FakeCompletions:
    def __init__(self, contents: list[Any]) -> None:
        self.contents = contents
        self.calls: list[dict[str, object]] = []

    async def create(self, **kwargs):
        self.calls.append(kwargs)
        content = self.contents.pop(0)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=content))])


def fake_client(*contents: Any) -> tuple[Hy3Client, FakeCompletions]:
    completions = FakeCompletions(list(contents))
    api = SimpleNamespace(chat=SimpleNamespace(completions=completions))
    client = Hy3Client(
        api_key="not-logged",
        base_url="https://example.invalid/v1",
        client=api,
    )
    return client, completions


@pytest.fixture
def evidence() -> list[EvidenceSource]:
    return [
        EvidenceSource(
            source_id="src_a",
            document_title="Course notes",
            location="page 2",
            excerpt="The hosted service accepts less input than the model context window.",
        )
    ]


@pytest.mark.anyio
async def test_explanation_validates_known_source_ids(evidence) -> None:
    payload = {
        "answerability": "supported",
        "summary": "Context and service input limits differ.",
        "summary_source_ids": ["src_a"],
        "claims": [{"text": "They are distinct.", "source_ids": ["src_a"]}],
        "unknowns": [],
        "next_step": "Compare the documented values.",
    }
    client, completions = fake_client(json.dumps(payload))

    result = await client.explain(question="Are these limits identical?", evidence=evidence)

    assert result.claims[0].source_ids == ["src_a"]
    assert len(completions.calls) == 1
    assert completions.calls[0]["extra_body"] == {"reasoning_effort": "low"}
    assert completions.calls[0]["max_tokens"] == 16_000


@pytest.mark.anyio
async def test_unknown_source_id_gets_one_repair_attempt(evidence) -> None:
    invalid = {
        "answerability": "supported",
        "summary": "Bad citation.",
        "summary_source_ids": ["invented"],
        "claims": [{"text": "Claim.", "source_ids": ["invented"]}],
        "unknowns": [],
        "next_step": None,
    }
    repaired = {
        **invalid,
        "summary": "Corrected citation.",
        "summary_source_ids": ["src_a"],
        "claims": [{"text": "Claim.", "source_ids": ["src_a"]}],
    }
    client, completions = fake_client(json.dumps(invalid), json.dumps(repaired))

    result = await client.explain(question="Question", evidence=evidence)

    assert result.claims[0].source_ids == ["src_a"]
    assert len(completions.calls) == 2
    repair_messages = completions.calls[1]["messages"]
    assert "unknown source_ids" in repair_messages[-1]["content"]


@pytest.mark.anyio
async def test_second_invalid_response_fails_closed(evidence) -> None:
    client, completions = fake_client("not json", "still not json")

    with pytest.raises(Hy3ResponseError, match="one repair attempt"):
        await client.explain(question="Question", evidence=evidence)

    assert len(completions.calls) == 2


@pytest.mark.anyio
async def test_empty_response_gets_one_repair_attempt(evidence) -> None:
    repaired = {
        "answerability": "supported",
        "summary": "Grounded summary.",
        "summary_source_ids": ["src_a"],
        "claims": [{"text": "Grounded claim.", "source_ids": ["src_a"]}],
        "unknowns": [],
        "next_step": None,
    }
    client, completions = fake_client(None, json.dumps(repaired))

    result = await client.explain(question="Question", evidence=evidence)

    assert result.summary == "Grounded summary."
    assert len(completions.calls) == 2
    assert "empty" in completions.calls[1]["messages"][-1]["content"]


@pytest.mark.anyio
async def test_review_question_count_is_repaired(evidence) -> None:
    question = {
        "question_id": "q1",
        "prompt": "Compare the limits.",
        "question_type": "compare",
        "difficulty": "intermediate",
        "targets": ["limits"],
        "source_ids": ["src_a"],
        "answer_key": "They are distinct.",
        "rubric": ["Names both limits."],
    }
    too_short = {
        "answerability": "supported",
        "questions": [question],
        "study_advice": "Review both limits.",
    }
    repaired = {
        **too_short,
        "questions": [
            question,
            {
                **question,
                "question_id": "q2",
                "prompt": "Why are the limits different?",
            },
        ],
    }
    client, completions = fake_client(
        json.dumps(too_short),
        json.dumps(repaired),
    )

    result = await client.review_questions(
        topic="limits",
        focus_gaps=["hosted input"],
        evidence=evidence,
        question_count=2,
    )

    assert len(result.questions) == 2
    assert len(completions.calls) == 2


@pytest.mark.anyio
async def test_partial_explanation_must_cite_its_summary(evidence) -> None:
    invalid = {
        "answerability": "partial",
        "summary": "Only part is supported.",
        "summary_source_ids": [],
        "claims": [{"text": "One supported point.", "source_ids": ["src_a"]}],
        "unknowns": ["The rest is absent."],
        "next_step": "Import another source.",
    }
    repaired = {**invalid, "summary_source_ids": ["src_a"]}
    client, completions = fake_client(json.dumps(invalid), json.dumps(repaired))

    result = await client.explain(question="Question", evidence=evidence)

    assert result.summary_source_ids == ["src_a"]
    assert len(completions.calls) == 2


@pytest.mark.anyio
async def test_non_formative_grade_language_is_repaired(evidence) -> None:
    invalid = {
        "answerability": "supported",
        "confirmed": [
            {
                "learner_point": "The limits differ.",
                "feedback": "Your score is excellent.",
                "source_ids": ["src_a"],
            }
        ],
        "omissions": [],
        "misconceptions": [],
        "uncertain": [],
        "next_step": "You clearly mastered this topic.",
    }
    repaired = {
        **invalid,
        "confirmed": [
            {
                **invalid["confirmed"][0],
                "feedback": "This point matches the supplied evidence.",
            }
        ],
        "next_step": "Try comparing the two limits in a new example.",
    }
    client, completions = fake_client(json.dumps(invalid), json.dumps(repaired))

    result = await client.diagnose(
        topic="limits",
        learner_explanation="The limits differ.",
        evidence=evidence,
    )

    assert result.confirmed[0].feedback.startswith("This point")
    assert len(completions.calls) == 2


@pytest.mark.anyio
async def test_domain_terms_about_scores_are_not_mistaken_for_learner_grading(evidence) -> None:
    valid = {
        "answerability": "supported",
        "summary": "A retrieval score ranks candidate passages.",
        "summary_source_ids": ["src_a"],
        "claims": [
            {
                "text": "The BM25 score is a retrieval signal, not a learner grade.",
                "source_ids": ["src_a"],
            }
        ],
        "unknowns": [],
        "next_step": "Compare the score across two passages.",
    }
    client, completions = fake_client(json.dumps(valid))

    result = await client.explain(
        question="What is a BM25 score?",
        evidence=evidence,
    )

    assert result.claims[0].text.startswith("The BM25 score")
    assert len(completions.calls) == 1


@pytest.mark.anyio
async def test_empty_evidence_never_calls_model() -> None:
    client, completions = fake_client("{}")

    with pytest.raises(Hy3ClientError, match="No local evidence"):
        await client.explain(question="Question", evidence=[])

    assert completions.calls == []


@pytest.mark.anyio
async def test_markdown_json_fence_is_tolerated(evidence) -> None:
    payload = {
        "answerability": "insufficient",
        "summary": "The evidence is insufficient.",
        "summary_source_ids": [],
        "claims": [],
        "unknowns": ["The requested fact is not present."],
        "next_step": "Import another source.",
    }
    client, _ = fake_client(f"```json\n{json.dumps(payload)}\n```")

    result = await client.explain(question="Unknown?", evidence=evidence)

    assert result.answerability.value == "insufficient"


@pytest.mark.anyio
async def test_api_exception_does_not_leak_message_or_key(evidence) -> None:
    class ExplodingCompletions:
        async def create(self, **kwargs):
            raise RuntimeError("request included sk-secret")

    api = SimpleNamespace(chat=SimpleNamespace(completions=ExplodingCompletions()))
    client = Hy3Client(
        api_key="sk-secret",
        base_url="https://example.invalid/v1",
        client=api,
    )

    with pytest.raises(Hy3ClientError) as exc_info:
        await client.explain(question="Question", evidence=evidence)

    assert "sk-secret" not in str(exc_info.value)
