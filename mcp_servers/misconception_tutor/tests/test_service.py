from __future__ import annotations

from pathlib import Path

import pytest

from hy3_misconception_tutor import service as service_module
from hy3_misconception_tutor.config import Settings
from hy3_misconception_tutor.schemas import (
    Answerability,
    ConfirmedPoint,
    GroundedClaim,
    GroundedExplanation,
    ReviewQuestion,
    ReviewQuestionSet,
    TeachBackDiagnosis,
)
from hy3_misconception_tutor.service import TutorService


class FakeHy3:
    def __init__(self) -> None:
        self.calls: list[str] = []
        self.arguments: dict[str, object] = {}

    async def explain(self, **kwargs):
        self.calls.append("explain")
        self.arguments["explain"] = kwargs
        source_id = kwargs["evidence"][0].source_id
        return GroundedExplanation(
            answerability=Answerability.SUPPORTED,
            summary="The limits differ.",
            summary_source_ids=[source_id],
            claims=[GroundedClaim(text="They differ.", source_ids=[source_id])],
            next_step="Compare them.",
        )

    async def diagnose(self, **kwargs):
        self.calls.append("diagnose")
        self.arguments["diagnose"] = kwargs
        source_id = kwargs["evidence"][0].source_id
        return TeachBackDiagnosis(
            answerability=Answerability.SUPPORTED,
            confirmed=[
                ConfirmedPoint(
                    learner_point="There is a context window.",
                    feedback="Correct.",
                    source_ids=[source_id],
                )
            ],
            next_step="Review the hosted limit.",
        )

    async def review_questions(self, **kwargs):
        self.calls.append("review")
        self.arguments["review"] = kwargs
        source_id = kwargs["evidence"][0].source_id
        return ReviewQuestionSet(
            answerability=Answerability.SUPPORTED,
            questions=[
                ReviewQuestion(
                    question_id="q1",
                    prompt="How do the limits differ?",
                    question_type="compare",
                    difficulty="intermediate",
                    targets=["input limit"],
                    source_ids=[source_id],
                    answer_key="They are separate values.",
                    rubric=["Names both limits."],
                )
            ],
            study_advice="Explain it in one sentence.",
        )


def service(tmp_path: Path) -> tuple[TutorService, Path, FakeHy3]:
    materials = tmp_path / "materials"
    materials.mkdir()
    data = tmp_path / "data"
    settings = Settings.from_env(
        {
            "HY3_ALLOWED_ROOTS": str(materials),
            "HY3_STUDY_DATA_DIR": str(data),
        }
    )
    fake = FakeHy3()
    return TutorService(settings, hy3_client=fake), materials, fake


def test_import_and_offline_browse(tmp_path: Path) -> None:
    tutor, materials, _ = service(tmp_path)
    document = materials / "lesson.md"
    document.write_text(
        "# Limits\nThe model context window and hosted input limit differ.",
        encoding="utf-8",
    )

    imported = tutor.import_materials(paths=[str(document)], course="Hy3", tags=["limits"])
    browsed = tutor.browse_materials(query="context limit", course="hy3")

    assert imported["imported_count"] == 1
    assert browsed["count"] == 1
    assert browsed["results"][0]["location"].startswith("heading")
    tutor.close()


def test_import_batch_extracted_character_limit_is_atomic(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    tutor, materials, _ = service(tmp_path)
    first = materials / "first.txt"
    second = materials / "second.txt"
    first.write_text("first " * 20, encoding="utf-8")
    second.write_text("second " * 20, encoding="utf-8")
    monkeypatch.setattr(service_module, "MAX_BATCH_EXTRACTED_CHARACTERS", 200)

    with pytest.raises(ValueError, match="Combined extracted text"):
        tutor.import_materials(
            paths=[str(first), str(second)],
            course="Limits",
        )

    assert tutor.store.diagnostics()["document_count"] == 0
    tutor.close()


def test_multi_query_retrieval_suppresses_adjacent_chunks(tmp_path: Path) -> None:
    tutor, materials, _ = service(tmp_path)
    document = materials / "adjacent.txt"
    document.write_text(
        "alpha "
        + "first passage evidence " * 8
        + "\n\n"
        + "beta "
        + "second passage evidence " * 8,
        encoding="utf-8",
    )
    tutor.import_materials(paths=[str(document)], course="ML")

    results, _ = tutor._retrieve_multiple(
        queries=("alpha", "beta"),
        course="ML",
        tags=None,
        max_sources=8,
    )

    assert len(results) == 1
    tutor.close()


def test_long_query_retrieval_keeps_middle_cjk_terms(tmp_path: Path) -> None:
    tutor, materials, _ = service(tmp_path)
    document = materials / "backpropagation.txt"
    document.write_text(
        "反向传播 computes gradients for neural network parameters.",
        encoding="utf-8",
    )
    tutor.import_materials(paths=[str(document)], course="ML")

    results, _ = tutor._retrieve(
        query="甲" * 600 + "反向传播" + "乙" * 600,
        course="ML",
        tags=None,
        max_sources=8,
    )

    assert len(results) == 1
    assert "反向传播" in results[0].source.text
    tutor.close()


@pytest.mark.anyio
async def test_explain_renders_server_source_metadata(tmp_path: Path) -> None:
    tutor, materials, fake = service(tmp_path)
    document = materials / "lesson.txt"
    document.write_text("The model context window and hosted input limit differ.", encoding="utf-8")
    tutor.import_materials(paths=[str(document)], course="Hy3")

    result = await tutor.explain(question="context input limit", course="Hy3")

    assert result["model_called"] is True
    assert result["sources"][0]["file_name"] == document.name
    assert "path" not in result["sources"][0]
    explain_arguments = fake.arguments["explain"]
    assert isinstance(explain_arguments, dict)
    assert result["sources"][0]["excerpt"] == explain_arguments["evidence"][0].excerpt
    assert fake.calls == ["explain"]
    tutor.close()


@pytest.mark.anyio
async def test_no_evidence_abstains_without_model_call(tmp_path: Path) -> None:
    tutor, materials, fake = service(tmp_path)
    document = materials / "lesson.txt"
    document.write_text("Only information about apples.", encoding="utf-8")
    tutor.import_materials(paths=[str(document)], course="Fruit")

    result = await tutor.explain(question="quantum tensor", course="Fruit")

    assert result["answerability"] == "insufficient"
    assert result["model_called"] is False
    assert fake.calls == []
    tutor.close()


@pytest.mark.anyio
async def test_review_answers_are_hidden_by_default(tmp_path: Path) -> None:
    tutor, materials, _ = service(tmp_path)
    document = materials / "lesson.txt"
    document.write_text("The model context window and hosted input limit differ.", encoding="utf-8")
    tutor.import_materials(paths=[str(document)], course="Hy3")

    result = await tutor.review_questions(
        topic="context limit",
        focus_gaps=["input limit"],
        course="Hy3",
    )

    question = result["questions"][0]
    assert "answer_key" not in question
    assert "rubric" not in question
    assert result["answers_included"] is False
    tutor.close()


@pytest.mark.anyio
async def test_diagnosis_retrieval_uses_learner_teach_back(tmp_path: Path) -> None:
    tutor, materials, fake = service(tmp_path)
    document = materials / "optimization.txt"
    document.write_text(
        "Gradient descent updates parameters to reduce a loss function.",
        encoding="utf-8",
    )
    tutor.import_materials(paths=[str(document)], course="ML")

    result = await tutor.diagnose(
        topic=(
            "This broad optimization topic contains more than twelve separate "
            "words before the learner statement is considered"
        ),
        learner_explanation=("I think gradient descent increases the loss on every update."),
        course="ML",
    )

    assert result["model_called"] is True
    assert result["interaction_mode"] == "formative"
    assert fake.calls == ["diagnose"]
    tutor.close()
