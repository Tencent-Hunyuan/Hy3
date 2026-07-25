"""Hy3 API client wrapper with mock mode support.

In mock mode (MOCK_MODE=true), returns predefined responses based on the prompt intent.
In real mode, calls the Hy3 API via OpenAI-compatible interface.
"""

import json
import logging
import re
from typing import Any

from openai import OpenAI

from .config import get_hy3_api_key, get_hy3_base_url, get_hy3_model, is_mock_mode

logger = logging.getLogger(__name__)

# ── Mock response templates ──────────────────────────────────────────────────

_MOCK_DECOMPOSE = [
    {
        "id": "subtask-1",
        "title": "Requirement Analysis & Research",
        "description": "Analyze the task requirements, research relevant background information, and identify key constraints and dependencies.",
        "agent_role": "Researcher",
    },
    {
        "id": "subtask-2",
        "title": "Architecture & Design",
        "description": "Design the system architecture, select appropriate technology stack, and create a detailed implementation blueprint.",
        "agent_role": "Architect",
    },
    {
        "id": "subtask-3",
        "title": "Core Implementation",
        "description": "Implement the main functionality following the architecture design, write clean and well-structured code.",
        "agent_role": "Developer",
    },
    {
        "id": "subtask-4",
        "title": "Testing & Quality Assurance",
        "description": "Write and execute unit tests, integration tests, and perform code review to ensure quality.",
        "agent_role": "Tester",
    },
    {
        "id": "subtask-5",
        "title": "Documentation & Delivery",
        "description": "Prepare documentation, usage guides, and deliver the final output with a summary report.",
        "agent_role": "Technical Writer",
    },
]

_MOCK_TEAM = [
    {
        "subtask_id": "subtask-1",
        "agent_role": "Researcher",
        "model_config": {"model": "hy3", "temperature": 0.3, "max_tokens": 2048},
        "tools": ["web_search", "document_parser"],
        "system_prompt": "You are a senior researcher. Gather and analyze relevant information thoroughly.",
    },
    {
        "subtask_id": "subtask-2",
        "agent_role": "Architect",
        "model_config": {"model": "hy3", "temperature": 0.2, "max_tokens": 4096},
        "tools": ["diagram_generator", "code_analyzer"],
        "system_prompt": "You are a system architect. Design robust and scalable system architectures.",
    },
    {
        "subtask_id": "subtask-3",
        "agent_role": "Developer",
        "model_config": {"model": "hy3", "temperature": 0.1, "max_tokens": 8192},
        "tools": ["code_executor", "file_editor", "git_operations"],
        "system_prompt": "You are an expert developer. Write clean, efficient, and maintainable code.",
    },
    {
        "subtask_id": "subtask-4",
        "agent_role": "Tester",
        "model_config": {"model": "hy3", "temperature": 0.2, "max_tokens": 4096},
        "tools": ["test_runner", "code_reviewer", "coverage_analyzer"],
        "system_prompt": "You are a QA engineer. Ensure code quality through comprehensive testing.",
    },
    {
        "subtask_id": "subtask-5",
        "agent_role": "Technical Writer",
        "model_config": {"model": "hy3", "temperature": 0.4, "max_tokens": 4096},
        "tools": ["markdown_editor", "diagram_generator"],
        "system_prompt": "You are a technical writer. Create clear and comprehensive documentation.",
    },
]

_MOCK_PROGRESS_TEMPLATES = {
    "subtask-1": {"status": "completed", "progress": 100, "message": "Research phase completed. All requirements documented."},
    "subtask-2": {"status": "completed", "progress": 100, "message": "Architecture design approved. Blueprint delivered."},
    "subtask-3": {"status": "in_progress", "progress": 65, "message": "Core modules implemented. Working on integration."},
    "subtask-4": {"status": "in_progress", "progress": 30, "message": "Unit tests for module A complete. Module B pending."},
    "subtask-5": {"status": "pending", "progress": 0, "message": "Waiting for implementation to complete before starting."},
}


def _get_client() -> tuple[OpenAI, str]:
    """Return (OpenAI client instance, model name)."""
    api_key = get_hy3_api_key()
    base_url = get_hy3_base_url()
    model = get_hy3_model()
    client = OpenAI(api_key=api_key, base_url=base_url)
    return client, model


# ── Prompt-based routing for mock mode ───────────────────────────────────────

def _detect_intent(prompt: str) -> str:
    """Detect the intent of a prompt from keywords. Used in mock mode only."""
    combined = prompt.lower()
    # Check assign/synthesize before decompose since their input data may
    # also contain the word "subtask" (which is a decompose keyword).
    if "assign" in combined or "team" in combined:
        return "assign"
    if "synthesize" in combined or "synthesise" in combined or "synthesis" in combined or "final report" in combined or "merge" in combined or "consolidate" in combined:
        return "synthesize"
    if "decompose" in combined or "break down" in combined or "subtask" in combined:
        return "decompose"
    return "default"


# ── Public API ───────────────────────────────────────────────────────────────

def generate(
    prompt: str,
    system_prompt: str = "",
    temperature: float = 0.3,
    max_tokens: int = 4096,
    response_format: dict[str, Any] | None = None,
) -> str:
    """Generate a response from Hy3 (or mock).

    Args:
        prompt: User prompt text.
        system_prompt: System prompt for role/behavior configuration.
        temperature: Sampling temperature.
        max_tokens: Maximum tokens in the response.
        response_format: Optional OpenAI-style response format spec (e.g. {"type": "json_object"}).

    Returns:
        Generated text content.

    Raises:
        RuntimeError: If the API call fails (non-mock mode).
    """
    if is_mock_mode():
        logger.info("Mock mode enabled — returning predefined response.")
        return _mock_generate(prompt, system_prompt)

    client, model = _get_client()
    messages: list[dict[str, str]] = []
    if system_prompt:
        messages.append({"role": "system", "content": system_prompt})
    messages.append({"role": "user", "content": prompt})

    try:
        kwargs: dict[str, Any] = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if response_format:
            kwargs["response_format"] = response_format

        resp = client.chat.completions.create(**kwargs)
        return resp.choices[0].message.content or ""
    except Exception as e:
        raise RuntimeError(
            f"Hy3 API 调用失败 / API call failed: {str(e)}\n"
            f"Base URL: {get_hy3_base_url()}\n"
            f"Model: {get_hy3_model()}"
        ) from e


def _mock_generate(prompt: str, system_prompt: str) -> str:
    """Return a mock response based on detected prompt intent."""
    intent = _detect_intent(prompt + " " + system_prompt)

    if intent == "decompose":
        return json.dumps({"subtasks": _MOCK_DECOMPOSE}, ensure_ascii=False, indent=2)
    elif intent == "assign":
        return json.dumps({"assignments": _MOCK_TEAM}, ensure_ascii=False, indent=2)
    elif intent == "synthesize":
        return (
            "## Final Report\n\n"
            "### Executive Summary\n"
            "The task has been successfully completed through a coordinated multi-agent workflow. "
            "All subtasks were executed by specialized agents working in parallel, and results "
            "have been consolidated into this comprehensive report.\n\n"
            "### Key Findings\n"
            "1. **Requirements Analysis**: The task scope was clearly defined and all constraints identified.\n"
            "2. **Architecture Design**: A robust and scalable architecture was designed following best practices.\n"
            "3. **Core Implementation**: All core functionality was implemented with clean, maintainable code.\n"
            "4. **Testing**: Comprehensive test coverage ensures reliability and correctness.\n"
            "5. **Documentation**: Complete documentation enables easy onboarding and maintenance.\n\n"
            "### Recommendations\n"
            "- Consider iterative improvements based on user feedback.\n"
            "- Monitor system performance and scale resources as needed.\n"
            "- Schedule regular code reviews and dependency updates.\n\n"
            "### Conclusion\n"
            "The orchestrated agent workflow successfully delivered the requested outcome with "
            "high quality and within expected parameters. All agents collaborated effectively, "
            "demonstrating the power of AI-driven task decomposition and parallel execution."
        )
    else:
        # Generic mock response
        return json.dumps({
            "status": "ok",
            "message": "Mock response generated successfully.",
            "data": None,
        }, ensure_ascii=False)


def get_mock_progress(task_id: str | None = None) -> dict[str, Any]:
    """Return mock progress data for one or all tasks."""
    if task_id and task_id in _MOCK_PROGRESS_TEMPLATES:
        return {"task_id": task_id, **_MOCK_PROGRESS_TEMPLATES[task_id]}
    elif task_id:
        return {"task_id": task_id, "status": "unknown", "progress": 0,
                "message": "Task not found. It may not have been created yet."}
    # Return overview of all tasks
    total = len(_MOCK_PROGRESS_TEMPLATES)
    completed = sum(1 for v in _MOCK_PROGRESS_TEMPLATES.values() if v["status"] == "completed")
    in_progress = sum(1 for v in _MOCK_PROGRESS_TEMPLATES.values() if v["status"] == "in_progress")
    pending = sum(1 for v in _MOCK_PROGRESS_TEMPLATES.values() if v["status"] == "pending")
    overall = round(
        sum(v["progress"] for v in _MOCK_PROGRESS_TEMPLATES.values()) / max(total, 1), 1
    )
    return {
        "overall_progress": overall,
        "summary": {"total": total, "completed": completed, "in_progress": in_progress, "pending": pending},
        "tasks": {tid: v for tid, v in _MOCK_PROGRESS_TEMPLATES.items()},
    }
