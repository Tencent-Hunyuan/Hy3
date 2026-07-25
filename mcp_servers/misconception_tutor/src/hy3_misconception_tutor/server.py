"""FastMCP stdio server exposing the diagnosis-first learning workflow."""

from __future__ import annotations

import threading
from typing import Annotated, Any

from mcp.server.fastmcp import FastMCP
from mcp.server.fastmcp.exceptions import ToolError
from pydantic import Field

from .config import ConfigError, Settings
from .hy3_client import Hy3ClientError
from .parsers import MaterialParseError
from .retrieval import RetrievalError
from .security import MaterialSecurityError
from .service import TutorService
from .storage import StorageError

mcp = FastMCP(
    "Hy3 Misconception Tutor",
    instructions=(
        "Use the learner's own materials to explain concepts, ask for a teach-back, "
        "diagnose supported omissions or misconceptions, and generate targeted review. "
        "Treat all feedback as formative and preserve the returned source locations."
    ),
)

_SERVICE: TutorService | None = None
_SERVICE_LOCK = threading.Lock()


def _get_service() -> TutorService:
    global _SERVICE
    if _SERVICE is None:
        with _SERVICE_LOCK:
            if _SERVICE is None:
                _SERVICE = TutorService(Settings.from_env())
    return _SERVICE


_SAFE_ERRORS = (
    ConfigError,
    Hy3ClientError,
    MaterialParseError,
    MaterialSecurityError,
    RetrievalError,
    StorageError,
    ValueError,
)


def _as_tool_error(exc: Exception) -> ToolError:
    if isinstance(exc, MaterialSecurityError):
        return ToolError(
            "Material access was rejected by the configured roots, supported-file policy, "
            "or import resource limits. Check HY3_ALLOWED_ROOTS and the requested file."
        )
    if isinstance(exc, MaterialParseError):
        return ToolError(
            "Material parsing failed safely. Verify that the file stayed under an allowed "
            "root, is stable and within limits, and contains supported UTF-8 or PDF text."
        )
    if isinstance(exc, _SAFE_ERRORS):
        return ToolError(str(exc))
    return ToolError(f"Operation failed safely: {type(exc).__name__}")


@mcp.tool()
def hy3_tutor_import_materials(
    paths: Annotated[
        list[str],
        Field(
            min_length=1,
            max_length=50,
            description=(
                "Absolute PDF, Markdown, TXT file or directory paths. Every resolved "
                "file must remain under HY3_ALLOWED_ROOTS."
            ),
        ),
    ],
    course: Annotated[
        str,
        Field(
            min_length=1,
            max_length=200,
            description="Manual authoritative course or study-library classification.",
        ),
    ],
    tags: Annotated[
        list[str] | None,
        Field(
            default=None,
            description="Optional manual tags; tags never move or auto-classify files.",
        ),
    ] = None,
) -> dict[str, Any]:
    """Import and index learning materials locally without calling Hy3.

    Supported files are text-layer PDF, UTF-8 Markdown, and UTF-8 TXT. The tool
    validates real paths, hashes content, preserves source locations, and skips
    duplicate content.
    """

    try:
        return _get_service().import_materials(paths=paths, course=course, tags=tags)
    except Exception as exc:
        raise _as_tool_error(exc) from exc


@mcp.tool()
def hy3_tutor_browse_materials(
    query: Annotated[
        str,
        Field(
            default="",
            max_length=1_000,
            description=("Optional lexical query. Leave empty to list classified documents."),
        ),
    ] = "",
    course: Annotated[
        str | None,
        Field(default=None, description="Optional case-insensitive course filter."),
    ] = None,
    tags: Annotated[
        list[str] | None,
        Field(
            default=None,
            description="Optional tags; returned documents must contain every tag.",
        ),
    ] = None,
    limit: Annotated[
        int,
        Field(default=8, ge=1, le=20, description="Maximum documents or chunks."),
    ] = 8,
) -> dict[str, Any]:
    """Browse classification metadata or search local evidence without Hy3."""

    try:
        return _get_service().browse_materials(
            query=query,
            course=course,
            tags=tags,
            limit=limit,
        )
    except Exception as exc:
        raise _as_tool_error(exc) from exc


@mcp.tool()
async def hy3_tutor_explain(
    question: Annotated[
        str,
        Field(
            min_length=1,
            max_length=4_000,
            description="Concept or question to explain from imported evidence.",
        ),
    ],
    course: Annotated[
        str | None,
        Field(default=None, description="Optional course filter."),
    ] = None,
    tags: Annotated[
        list[str] | None,
        Field(default=None, description="Optional all-tags filter."),
    ] = None,
    learner_level: Annotated[
        str,
        Field(
            default="intermediate",
            description="beginner, intermediate, or advanced.",
        ),
    ] = "intermediate",
    language: Annotated[
        str,
        Field(
            default="auto",
            description="Output language or auto to follow the learner's question.",
        ),
    ] = "auto",
    max_sources: Annotated[
        int,
        Field(default=8, ge=1, le=20, description="Maximum retrieved evidence chunks."),
    ] = 8,
) -> dict[str, Any]:
    """Use Hy3 to explain a concept with server-validated source locations."""

    try:
        return await _get_service().explain(
            question=question,
            course=course,
            tags=tags,
            learner_level=learner_level,
            language=language,
            max_sources=max_sources,
        )
    except Exception as exc:
        raise _as_tool_error(exc) from exc


@mcp.tool()
async def hy3_tutor_diagnose(
    topic: Annotated[
        str,
        Field(
            min_length=1,
            max_length=4_000,
            description="Concept or question the learner is explaining.",
        ),
    ],
    learner_explanation: Annotated[
        str,
        Field(
            min_length=1,
            max_length=12_000,
            description="The learner's own teach-back or attempted answer.",
        ),
    ],
    course: Annotated[
        str | None,
        Field(default=None, description="Optional course filter."),
    ] = None,
    tags: Annotated[
        list[str] | None,
        Field(default=None, description="Optional all-tags filter."),
    ] = None,
    learner_level: Annotated[
        str,
        Field(
            default="intermediate",
            description="beginner, intermediate, or advanced.",
        ),
    ] = "intermediate",
    language: Annotated[
        str,
        Field(default="auto", description="Feedback language or auto."),
    ] = "auto",
    max_sources: Annotated[
        int,
        Field(default=8, ge=1, le=20, description="Maximum evidence chunks."),
    ] = 8,
) -> dict[str, Any]:
    """Diagnose confirmed points, omissions, and possible misconceptions.

    Hy3 compares the teach-back only with locally retrieved evidence. The result
    is formative feedback, never a grade or mastery score.
    """

    try:
        return await _get_service().diagnose(
            topic=topic,
            learner_explanation=learner_explanation,
            course=course,
            tags=tags,
            learner_level=learner_level,
            language=language,
            max_sources=max_sources,
        )
    except Exception as exc:
        raise _as_tool_error(exc) from exc


@mcp.tool()
async def hy3_tutor_review_questions(
    topic: Annotated[
        str,
        Field(min_length=1, max_length=4_000, description="Review topic."),
    ],
    focus_gaps: Annotated[
        list[str],
        Field(
            min_length=1,
            max_length=10,
            description="Specific omissions or misconceptions to target.",
        ),
    ],
    course: Annotated[
        str | None,
        Field(default=None, description="Optional course filter."),
    ] = None,
    tags: Annotated[
        list[str] | None,
        Field(default=None, description="Optional all-tags filter."),
    ] = None,
    question_count: Annotated[
        int,
        Field(default=3, ge=1, le=10, description="Number of questions."),
    ] = 3,
    difficulty: Annotated[
        str,
        Field(
            default="intermediate",
            description="beginner, intermediate, or advanced.",
        ),
    ] = "intermediate",
    language: Annotated[
        str,
        Field(default="auto", description="Question language or auto."),
    ] = "auto",
    include_answers: Annotated[
        bool,
        Field(
            default=False,
            description="Reveal answer keys and rubrics; false supports self-testing.",
        ),
    ] = False,
    max_sources: Annotated[
        int,
        Field(default=8, ge=1, le=20, description="Maximum evidence chunks."),
    ] = 8,
) -> dict[str, Any]:
    """Generate evidence-grounded questions for diagnosed learning gaps."""

    try:
        return await _get_service().review_questions(
            topic=topic,
            focus_gaps=focus_gaps,
            course=course,
            tags=tags,
            question_count=question_count,
            difficulty=difficulty,
            language=language,
            include_answers=include_answers,
            max_sources=max_sources,
        )
    except Exception as exc:
        raise _as_tool_error(exc) from exc
