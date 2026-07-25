"""MCP tool registration for hy3-agent-orchestrator.

Defines 4 tools:
  - decompose_task: Break a complex task into parallel subtasks.
  - assign_team: Assign agent roles and configurations to subtasks.
  - monitor_progress: Report progress of executing subtasks.
  - synthesize_results: Merge subtask outputs into a final report.
"""

import json
import logging

from mcp.server.fastmcp import FastMCP

from .config import is_mock_mode
from .hy3_client import generate, get_mock_progress

logger = logging.getLogger(__name__)

mcp = FastMCP("hy3-agent-orchestrator")

# ── System prompts for Hy3 ───────────────────────────────────────────────────

_SYSTEM_DECOMPOSE = """\
You are a task decomposition specialist. Your job is to break down a complex task into 3-5 independent, parallel-executable subtasks.

For each subtask, provide:
- id: a unique identifier (e.g. "subtask-1")
- title: a short descriptive title
- description: a detailed description of what needs to be done
- agent_role: the most suitable AI agent role (e.g. "Researcher", "Developer", "Tester", "Data Analyst", "Architect", "Technical Writer")

Rules:
1. Each subtask should be self-contained and executable independently.
2. Subtasks should collectively cover the entire original task.
3. Output a single JSON object with key "subtasks" containing the array.
4. Do NOT include any text outside the JSON object.

Example output format:
{"subtasks": [{"id": "subtask-1", "title": "...", "description": "...", "agent_role": "..."}]}
"""

_SYSTEM_ASSIGN = """\
You are a team assignment specialist. Given a list of subtasks, assign the most suitable agent role to each and specify the tools and model parameters for that agent.

For each subtask, provide:
- subtask_id: matching the input subtask id
- agent_role: the assigned role (may be refined from the suggested role)
- model_config: {"model": "hy3", "temperature": <0.0-1.0>, "max_tokens": <int>}
- tools: list of tool names the agent needs
- system_prompt: a brief system prompt that configures the agent for its task

Rules:
1. Creative tasks need higher temperature (0.5-0.7), analytical tasks lower (0.1-0.3).
2. Code-heavy tasks need larger max_tokens (4096-8192).
3. Output a single JSON object with key "assignments" containing the array.
4. Do NOT include any text outside the JSON object.

Example output format:
{"assignments": [{"subtask_id": "subtask-1", "agent_role": "...", "model_config": {...}, "tools": [...], "system_prompt": "..."}]}
"""

_SYSTEM_SYNTHESIZE = """\
You are a results synthesis specialist. Given the results from multiple sub-agents, merge them into a single comprehensive final report.

The report should include:
1. An executive summary
2. Key findings from each subtask
3. Cross-cutting insights that emerge from combining results
4. Recommendations for next steps
5. A conclusion

Use clear markdown formatting with headers, lists, and emphasis where appropriate.
The final output should read as a cohesive document, not a collection of fragments.
"""


# ── Helpers ──────────────────────────────────────────────────────────────────

def _safe_json_parse(raw: str) -> list | dict:
    """Parse JSON from a string, handling markdown code fences and extra text."""
    text = raw.strip()
    # Remove markdown code fences if present
    if text.startswith("```"):
        first_nl = text.find("\n")
        if first_nl != -1:
            text = text[first_nl + 1:]
        if text.endswith("```"):
            text = text[:-3]
        text = text.strip()
    return json.loads(text)


def _extract_list(data: list | dict, *keys: str) -> list:
    """Extract a list from parsed JSON, handling both bare arrays and wrapped objects.

    When response_format={"type": "json_object"} is used, the API wraps the
    array inside a JSON object (e.g. {"subtasks": [...]}). This handles both.
    """
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in keys:
            if key in data and isinstance(data[key], list):
                return data[key]
        # Fallback: return the first list value found
        for v in data.values():
            if isinstance(v, list):
                return v
    raise ValueError(f"Cannot extract list from response: {str(data)[:200]}")


# ── Tool 1: decompose_task ───────────────────────────────────────────────────

@mcp.tool()
def decompose_task(task_description: str) -> str:
    """Decompose a complex task into 3-5 parallel-executable subtasks using Hy3 AI.

    Each subtask includes a title, description, and suggested agent role.
    This is the first step of the orchestration workflow.

    Args:
        task_description: A natural language description of the complex task to decompose.
    """
    logger.info("decompose_task called with: %s", task_description[:100])

    prompt = (
        f"Please decompose the following complex task into 3-5 independent, "
        f"parallel-executable subtasks:\n\n{task_description}"
    )

    try:
        raw = generate(
            prompt=prompt,
            system_prompt=_SYSTEM_DECOMPOSE,
            temperature=0.3,
            max_tokens=2048,
            response_format={"type": "json_object"} if not is_mock_mode() else None,
        )
        data = _safe_json_parse(raw)
        subtasks = _extract_list(data, "subtasks")

        return json.dumps({
            "original_task": task_description,
            "subtask_count": len(subtasks),
            "subtasks": subtasks,
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.exception("decompose_task failed")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool 2: assign_team ──────────────────────────────────────────────────────

@mcp.tool()
def assign_team(subtasks: str) -> str:
    """Assign agent roles and configurations for each subtask using Hy3 AI.

    Based on the subtask descriptions, this tool assigns the best-fit agent role,
    model parameters (temperature, max_tokens), required tools, and a system prompt
    for each subtask.

    Args:
        subtasks: A JSON array of subtask objects (output from decompose_task).
                  Each object should have at minimum: id, title, description, agent_role.
    """
    logger.info("assign_team called")

    try:
        subtask_list = json.loads(subtasks) if isinstance(subtasks, str) else subtasks
    except json.JSONDecodeError as e:
        return json.dumps({"error": f"Invalid JSON input: {str(e)}"}, ensure_ascii=False)

    if not isinstance(subtask_list, list):
        return json.dumps({"error": "Input must be a JSON array of subtask objects."}, ensure_ascii=False)

    prompt = (
        f"Based on the following subtasks, assign the most suitable agent role, "
        f"model configuration, tools, and system prompt for each one:\n\n"
        f"{json.dumps(subtask_list, ensure_ascii=False, indent=2)}"
    )

    try:
        raw = generate(
            prompt=prompt,
            system_prompt=_SYSTEM_ASSIGN,
            temperature=0.3,
            max_tokens=2048,
            response_format={"type": "json_object"} if not is_mock_mode() else None,
        )
        data = _safe_json_parse(raw)
        assignments = _extract_list(data, "assignments")

        return json.dumps({
            "team_size": len(assignments),
            "assignments": assignments,
        }, ensure_ascii=False, indent=2)
    except Exception as e:
        logger.exception("assign_team failed")
        return json.dumps({"error": str(e)}, ensure_ascii=False)


# ── Tool 3: monitor_progress ─────────────────────────────────────────────────

@mcp.tool()
def monitor_progress(task_id: str = "") -> str:
    """Monitor the execution progress of subtasks.

    Returns the status (pending/in_progress/completed) and progress percentage
    for a specific task or an overview of all tasks.

    In mock mode, returns predefined progress data simulating a real workflow.
    In production, this would connect to a task queue or orchestration backend.

    Args:
        task_id: Optional task ID to query a specific subtask. If omitted, returns an overview of all tasks.
    """
    logger.info("monitor_progress called with task_id=%s", task_id or "(all)")

    tid = task_id.strip() if task_id else None
    progress = get_mock_progress(tid)
    return json.dumps(progress, ensure_ascii=False, indent=2)


# ── Tool 4: synthesize_results ───────────────────────────────────────────────

@mcp.tool()
def synthesize_results(results: str) -> str:
    """Synthesize multiple subtask results into a comprehensive final report using Hy3 AI.

    Collects the outputs from all sub-agents and merges them into a single,
    well-structured natural language report with executive summary, key findings,
    and recommendations.

    Args:
        results: A JSON array of result objects, each containing at minimum:
                 subtask_id, agent_role, output (the agent's deliverable).
    """
    logger.info("synthesize_results called")

    try:
        result_list = json.loads(results) if isinstance(results, str) else results
    except json.JSONDecodeError as e:
        return json.dumps({"error": f"Invalid JSON input: {str(e)}"}, ensure_ascii=False)

    if not isinstance(result_list, list):
        return json.dumps({"error": "Input must be a JSON array of result objects."}, ensure_ascii=False)

    prompt = (
        f"Please synthesize the following sub-agent results into a single "
        f"comprehensive final report:\n\n"
        f"{json.dumps(result_list, ensure_ascii=False, indent=2)}"
    )

    try:
        report = generate(
            prompt=prompt,
            system_prompt=_SYSTEM_SYNTHESIZE,
            temperature=0.4,
            max_tokens=4096,
        )
        return report
    except Exception as e:
        logger.exception("synthesize_results failed")
        return json.dumps({"error": str(e)}, ensure_ascii=False)
