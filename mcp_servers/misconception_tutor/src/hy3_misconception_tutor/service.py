"""Application service joining local retrieval with Hy3 learning tasks."""

from __future__ import annotations

from collections.abc import Sequence
from typing import Any

from .config import Settings
from .hy3_client import Hy3Client, bound_evidence
from .parsers import parse_document
from .retrieval import RetrievalError, Retriever, SearchResult
from .schemas import (
    Answerability,
    EvidenceSource,
    GroundedExplanation,
    ReviewQuestionSet,
    TeachBackDiagnosis,
    iter_source_ids,
)
from .security import resolve_material_paths
from .storage import LibraryStore

MAX_BATCH_EXTRACTED_CHARACTERS = 25_000_000


def _bounded_text(value: str, *, name: str, maximum: int) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError(f"{name} cannot be empty")
    if len(cleaned) > maximum:
        raise ValueError(f"{name} cannot exceed {maximum} characters")
    return cleaned


def _learner_level(value: str) -> str:
    cleaned = value.strip().lower()
    if cleaned not in {"beginner", "intermediate", "advanced"}:
        raise ValueError("learner_level must be one of: beginner, intermediate, advanced")
    return cleaned


def _language(value: str) -> str:
    cleaned = value.strip()
    if not cleaned or len(cleaned) > 50:
        raise ValueError("language must be between 1 and 50 characters")
    return cleaned


def _coverage_order(count: int) -> list[int]:
    """Order windows by spatial coverage: start, end, middle, then largest gaps."""

    if count <= 0:
        return []
    selected = [0]
    remaining = set(range(1, count))
    while remaining:
        next_index = max(
            remaining,
            key=lambda candidate: (
                min(abs(candidate - current) for current in selected),
                candidate,
            ),
        )
        selected.append(next_index)
        remaining.remove(next_index)
    return selected


def _search_queries(
    value: str,
    *,
    window_characters: int = 900,
    overlap_characters: int = 100,
    max_windows: int = 20,
) -> tuple[str, ...]:
    """Return bounded overlapping windows sampled across the complete input."""

    cleaned = " ".join(value.split())
    if not cleaned:
        return ()
    if len(cleaned) <= 1_000:
        return (cleaned,)
    if not 200 <= window_characters <= 1_000:
        raise ValueError("window_characters must be between 200 and 1000")
    if not 0 <= overlap_characters < window_characters:
        raise ValueError("overlap_characters must be smaller than the window")
    if max_windows < 1:
        raise ValueError("max_windows must be positive")

    step = window_characters - overlap_characters
    windows = [cleaned[start : start + window_characters] for start in range(0, len(cleaned), step)]
    ordered = [windows[index] for index in _coverage_order(len(windows))]
    return tuple(ordered[:max_windows])


class TutorService:
    def __init__(
        self,
        settings: Settings,
        *,
        store: LibraryStore | None = None,
        hy3_client: Any | None = None,
    ) -> None:
        self.settings = settings
        self.store = store or LibraryStore(settings.database_path)
        self.retriever = Retriever(self.store)
        self._hy3_client = hy3_client

    def close(self) -> None:
        self.store.close()

    def _hy3(self) -> Hy3Client:
        if self._hy3_client is None:
            self._hy3_client = Hy3Client(
                api_key=self.settings.require_api_key(),
                base_url=self.settings.base_url,
                model=self.settings.model,
                timeout_seconds=self.settings.request_timeout_seconds,
                reasoning_effort=self.settings.reasoning_effort,
                max_evidence_chars=self.settings.max_evidence_chars,
                max_output_tokens=self.settings.max_output_tokens,
            )
        return self._hy3_client

    def import_materials(
        self,
        *,
        paths: Sequence[str],
        course: str,
        tags: Sequence[str] | None = None,
    ) -> dict[str, object]:
        safe_paths = resolve_material_paths(
            list(paths),
            allowed_roots=self.settings.allowed_roots,
        )
        # Parse every file before changing the database. A parse failure cannot
        # leave a partially imported multi-file request.
        parsed_documents = []
        extracted_characters = 0
        for path in safe_paths:
            parsed = parse_document(
                path,
                allowed_roots=self.settings.allowed_roots,
            )
            extracted_characters += sum(len(chunk.text) for chunk in parsed.chunks)
            if extracted_characters > MAX_BATCH_EXTRACTED_CHARACTERS:
                raise ValueError(
                    "Combined extracted text exceeds the "
                    f"{MAX_BATCH_EXTRACTED_CHARACTERS}-character batch limit."
                )
            parsed_documents.append(parsed)
        records = [
            self.store.import_document(
                parsed,
                course=course,
                tags=list(tags or ()),
            )
            for parsed in parsed_documents
        ]
        return {
            "ok": True,
            "course": course.strip(),
            "imported_count": sum(not item.deduplicated for item in records),
            "deduplicated_count": sum(item.deduplicated for item in records),
            "updated_count": sum(item.updated for item in records),
            "documents": [item.to_dict() for item in records],
        }

    def browse_materials(
        self,
        *,
        query: str = "",
        course: str | None = None,
        tags: Sequence[str] | None = None,
        limit: int = 8,
    ) -> dict[str, object]:
        if query.strip():
            results = self.retriever.search(
                query,
                course=course,
                tags=list(tags or ()),
                limit=limit,
            )
            return {
                "ok": True,
                "mode": "search",
                "query": query.strip(),
                "count": len(results),
                "results": [item.to_dict() for item in results],
            }
        documents = self.store.list_documents(
            course=course,
            tags=list(tags or ()),
            limit=min(limit, 200),
        )
        return {
            "ok": True,
            "mode": "browse",
            "count": len(documents),
            "documents": [item.to_dict() for item in documents],
        }

    def _retrieve(
        self,
        *,
        query: str,
        course: str | None,
        tags: Sequence[str] | None,
        max_sources: int,
    ) -> tuple[list[SearchResult], list[EvidenceSource]]:
        return self._retrieve_multiple(
            queries=(query,),
            course=course,
            tags=tags,
            max_sources=max_sources,
        )

    def _retrieve_multiple(
        self,
        *,
        queries: Sequence[str],
        course: str | None,
        tags: Sequence[str] | None,
        max_sources: int,
    ) -> tuple[list[SearchResult], list[EvidenceSource]]:
        """Round-robin independent retrieval routes so each query gets a quota."""

        if not 1 <= max_sources <= 20:
            raise ValueError("max_sources must be between 1 and 20")
        window_groups = [_search_queries(query) for query in queries]
        ordered_windows: list[str] = []
        max_window_count = max((len(group) for group in window_groups), default=0)
        for rank in range(max_window_count):
            for group in window_groups:
                if rank < len(group):
                    ordered_windows.append(group[rank])

        batches: list[list[SearchResult]] = []
        seen_queries: set[str] = set()
        for bounded in ordered_windows:
            key = bounded.casefold()
            if key in seen_queries:
                continue
            seen_queries.add(key)
            try:
                batch = self.retriever.search(
                    bounded,
                    course=course,
                    tags=list(tags or ()),
                    limit=max_sources,
                )
            except RetrievalError:
                continue
            batches.append(batch)

        merged: list[SearchResult] = []
        seen_sources: set[str] = set()
        max_batch_length = max((len(batch) for batch in batches), default=0)
        for rank in range(max_batch_length):
            for batch in batches:
                if rank >= len(batch):
                    continue
                result = batch[rank]
                if result.source.source_id in seen_sources:
                    continue
                if any(
                    result.source.document_id == selected.source.document_id
                    and abs(result.source.ordinal - selected.source.ordinal) <= 1
                    for selected in merged
                ):
                    continue
                seen_sources.add(result.source.source_id)
                merged.append(result)
                if len(merged) >= max_sources:
                    return merged, self._evidence_for_results(merged)
        return merged, self._evidence_for_results(merged)

    def _evidence_for_results(self, results: Sequence[SearchResult]) -> list[EvidenceSource]:
        evidence = [
            EvidenceSource(
                source_id=result.source.source_id,
                document_title=result.source.document_title,
                location=result.source.location,
                excerpt=result.source.text,
            )
            for result in results
        ]
        if evidence:
            evidence = bound_evidence(
                evidence,
                max_characters=self.settings.max_evidence_chars,
            )
        return evidence

    @staticmethod
    def _render_sources(
        results: Sequence[SearchResult],
        referenced_ids: Sequence[str],
        evidence: Sequence[EvidenceSource],
    ) -> list[dict[str, object]]:
        by_id = {item.source.source_id: item for item in results}
        excerpts = {item.source_id: item.excerpt for item in evidence}
        rendered: list[dict[str, object]] = []
        for source_id in dict.fromkeys(referenced_ids):
            result = by_id.get(source_id)
            excerpt = excerpts.get(source_id)
            if result is not None and excerpt is not None:
                item = result.to_dict()
                item["excerpt"] = excerpt
                rendered.append(item)
        return rendered

    @staticmethod
    def _no_evidence(task: str) -> dict[str, object]:
        return {
            "ok": True,
            "model_called": False,
            "answerability": Answerability.INSUFFICIENT.value,
            "summary": (
                f"No matching local evidence was found for {task}. "
                "Import or reclassify an authoritative source, or refine the query."
            ),
            "sources": [],
        }

    async def explain(
        self,
        *,
        question: str,
        course: str | None = None,
        tags: Sequence[str] | None = None,
        learner_level: str = "intermediate",
        language: str = "auto",
        max_sources: int = 8,
    ) -> dict[str, object]:
        clean_question = _bounded_text(question, name="question", maximum=4_000)
        results, evidence = self._retrieve(
            query=clean_question,
            course=course,
            tags=tags,
            max_sources=max_sources,
        )
        if not evidence:
            return self._no_evidence("the explanation")
        output: GroundedExplanation = await self._hy3().explain(
            question=clean_question,
            evidence=evidence,
            learner_level=_learner_level(learner_level),
            language=_language(language),
        )
        referenced = list(iter_source_ids(output))
        return {
            "ok": True,
            "model_called": True,
            **output.model_dump(mode="json"),
            "sources": self._render_sources(results, referenced, evidence),
        }

    async def diagnose(
        self,
        *,
        topic: str,
        learner_explanation: str,
        course: str | None = None,
        tags: Sequence[str] | None = None,
        learner_level: str = "intermediate",
        language: str = "auto",
        max_sources: int = 8,
    ) -> dict[str, object]:
        clean_topic = _bounded_text(topic, name="topic", maximum=4_000)
        clean_explanation = _bounded_text(
            learner_explanation,
            name="learner_explanation",
            maximum=12_000,
        )
        results, evidence = self._retrieve_multiple(
            queries=(clean_explanation, clean_topic),
            course=course,
            tags=tags,
            max_sources=max_sources,
        )
        if not evidence:
            return self._no_evidence("the teach-back diagnosis")
        output: TeachBackDiagnosis = await self._hy3().diagnose(
            topic=clean_topic,
            learner_explanation=clean_explanation,
            evidence=evidence,
            learner_level=_learner_level(learner_level),
            language=_language(language),
        )
        referenced = list(iter_source_ids(output))
        return {
            "ok": True,
            "model_called": True,
            **output.model_dump(mode="json"),
            "sources": self._render_sources(results, referenced, evidence),
            "interaction_mode": "formative",
        }

    async def review_questions(
        self,
        *,
        topic: str,
        focus_gaps: Sequence[str],
        course: str | None = None,
        tags: Sequence[str] | None = None,
        question_count: int = 3,
        difficulty: str = "intermediate",
        language: str = "auto",
        include_answers: bool = False,
        max_sources: int = 8,
    ) -> dict[str, object]:
        clean_topic = _bounded_text(topic, name="topic", maximum=4_000)
        if not focus_gaps:
            raise ValueError("focus_gaps must contain at least one diagnosed gap")
        if len(focus_gaps) > 10:
            raise ValueError("focus_gaps cannot contain more than 10 items")
        clean_gaps = [_bounded_text(value, name="focus gap", maximum=1_000) for value in focus_gaps]
        clean_difficulty = _learner_level(difficulty)
        if not 1 <= question_count <= 10:
            raise ValueError("question_count must be between 1 and 10")
        retrieval_query = " ".join([clean_topic, *clean_gaps])
        results, evidence = self._retrieve(
            query=retrieval_query,
            course=course,
            tags=tags,
            max_sources=max_sources,
        )
        if not evidence:
            return self._no_evidence("the review questions")
        output: ReviewQuestionSet = await self._hy3().review_questions(
            topic=clean_topic,
            focus_gaps=clean_gaps,
            evidence=evidence,
            question_count=question_count,
            difficulty=clean_difficulty,
            language=_language(language),
        )
        payload = output.model_dump(mode="json")
        if not include_answers:
            for question in payload["questions"]:
                question.pop("answer_key", None)
                question.pop("rubric", None)
        referenced = list(iter_source_ids(output))
        return {
            "ok": True,
            "model_called": True,
            **payload,
            "answers_included": include_answers,
            "sources": self._render_sources(results, referenced, evidence),
            "interaction_mode": "formative",
        }
