from __future__ import annotations

import json
import os
from typing import Any, Literal


Reasoning = Literal["no_think", "low", "high"]
DEFAULT_API_BASE = "http://127.0.0.1:8000/v1"
DEFAULT_MODEL = "hy3"
DEFAULT_MAX_PROMPT_CHARS = 120_000


def normalize_reasoning(reasoning: str | None) -> Reasoning:
    if reasoning in {"no_think", "low", "high"}:
        return reasoning
    return "no_think"


def _dry_run_enabled() -> bool:
    return os.environ.get("HY3_DRY_RUN", "").lower() in {"1", "true", "yes", "on"}


def _truncate_prompt(prompt: str) -> tuple[str, bool]:
    max_chars = int(os.environ.get("HY3_MAX_PROMPT_CHARS", str(DEFAULT_MAX_PROMPT_CHARS)))
    if max_chars < 1_000:
        raise ValueError("HY3_MAX_PROMPT_CHARS must be at least 1000")
    if len(prompt) <= max_chars:
        return prompt, False
    marker = "\n\n[input truncated to fit HY3_MAX_PROMPT_CHARS]"
    return prompt[: max_chars - len(marker)] + marker, True


def _hy3_client():
    from openai import OpenAI

    api_key = os.environ.get("HY3_API_KEY")
    if not api_key:
        raise RuntimeError("HY3_API_KEY is required. Use EMPTY for a local endpoint without authentication.")

    return OpenAI(
        base_url=os.environ.get("HY3_API_BASE", DEFAULT_API_BASE),
        api_key=api_key,
        timeout=float(os.environ.get("HY3_TIMEOUT_SECONDS", "120")),
        max_retries=int(os.environ.get("HY3_MAX_RETRIES", "2")),
    )


def call_hy3(prompt: str, reasoning: str | None = "low") -> str:
    reasoning_mode = normalize_reasoning(reasoning)
    prompt, was_truncated = _truncate_prompt(prompt)
    if was_truncated:
        prompt += "\nThe input was truncated. State that the result may be incomplete."

    if _dry_run_enabled():
        preview = prompt[:8_000]
        suffix = "\n\n[dry-run preview truncated]" if len(prompt) > len(preview) else ""
        return f"[dry-run] Hy3 call skipped. reasoning={reasoning_mode}\n\n{preview}{suffix}"

    response = _hy3_client().chat.completions.create(
        model=os.environ.get("HY3_MODEL", DEFAULT_MODEL),
        messages=[{"role": "user", "content": prompt}],
        temperature=float(os.environ.get("HY3_TEMPERATURE", "0.3")),
        top_p=float(os.environ.get("HY3_TOP_P", "1.0")),
        extra_body={"chat_template_kwargs": {"reasoning_effort": reasoning_mode}},
    )
    return response.choices[0].message.content or ""


def _parse_messages_json(messages_json: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    try:
        payload = json.loads(messages_json)
    except json.JSONDecodeError as exc:
        raise ValueError(f"messages_json is not valid JSON: {exc.msg}") from exc

    if isinstance(payload, list):
        messages = payload
        envelope: dict[str, Any] = {"messages": payload}
    elif isinstance(payload, dict) and isinstance(payload.get("messages"), list):
        envelope = payload
        messages = payload["messages"]
    else:
        raise ValueError("messages_json must be a message list or an object containing a messages list")

    if not messages:
        raise ValueError("messages_json contains no messages")
    if not all(isinstance(message, dict) for message in messages):
        raise ValueError("every message must be a JSON object")
    return messages, envelope


def _parse_optional_json(value: str, field_name: str) -> Any:
    if not value.strip():
        return {}

    candidates = [value.strip()]
    lines = value.strip().splitlines()
    if len(lines) >= 3 and lines[0].strip().startswith("```") and lines[-1].strip() == "```":
        candidates.append("\n".join(lines[1:-1]).strip())

    first_object = value.find("{")
    last_object = value.rfind("}")
    if first_object >= 0 and last_object > first_object:
        candidates.append(value[first_object : last_object + 1])

    first_array = value.find("[")
    last_array = value.rfind("]")
    if first_array >= 0 and last_array > first_array:
        candidates.append(value[first_array : last_array + 1])

    last_error: json.JSONDecodeError | None = None
    for candidate in candidates:
        try:
            return json.loads(candidate)
        except json.JSONDecodeError as exc:
            last_error = exc
            continue

    message = last_error.msg if last_error else "unknown JSON error"
    raise ValueError(f"{field_name} is not valid JSON: {message}") from last_error


def _json_block(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, indent=2)


def triage_messages_with_hy3(
    messages_json: str,
    user_context: str = "",
    categories: str = "action_required, waiting, notification, newsletter, suspicious",
    reasoning: str | None = "high",
) -> str:
    messages, _ = _parse_messages_json(messages_json)
    prompt = (
        "You are an inbox triage assistant. Analyze the messages using only the supplied content.\n\n"
        f"User context:\n{user_context or 'No additional user context.'}\n\n"
        f"Allowed categories:\n{categories}\n\n"
        f"Messages:\n{_json_block(messages)}\n\n"
        "Return valid JSON with this exact top-level shape:\n"
        '{"messages":[{"id":"...","category":"...","priority":"urgent|high|normal|low",'
        '"reply_needed":true,"reason":"...","deadline":"... or null","summary":"..."}],'
        '"urgent_count":0,"reply_count":0}\n'
        "Do not invent deadlines, commitments, senders, or facts. Explain uncertainty in reason."
    )
    return call_hy3(prompt, reasoning=reasoning)


def extract_action_items_with_hy3(
    messages_json: str,
    triage_json: str = "",
    default_owner: str = "me",
    reasoning: str | None = "high",
) -> str:
    messages, _ = _parse_messages_json(messages_json)
    triage = _parse_optional_json(triage_json, "triage_json")
    prompt = (
        "Extract concrete action items from these messages. Use only explicit evidence.\n\n"
        f"Default owner when an action is clearly assigned to the inbox owner:\n{default_owner}\n\n"
        f"Messages:\n{_json_block(messages)}\n\n"
        f"Optional triage results:\n{_json_block(triage)}\n\n"
        "Return valid JSON with this exact top-level shape:\n"
        '{"actions":[{"source_message_id":"...","task":"...","owner":"...",'
        '"deadline":"... or null","status":"open|waiting","confidence":"high|medium|low"}],'
        '"unresolved_questions":["..."]}\n'
        "Do not turn advertisements or general information into tasks. Never invent a deadline."
    )
    return call_hy3(prompt, reasoning=reasoning)


def draft_replies_with_hy3(
    messages_json: str,
    triage_json: str = "",
    tone: str = "professional and concise",
    language: str = "match each message",
    reply_constraints: str = "",
    reasoning: str | None = "low",
) -> str:
    messages, _ = _parse_messages_json(messages_json)
    triage = _parse_optional_json(triage_json, "triage_json")
    prompt = (
        "Draft replies only for messages that reasonably need a response.\n\n"
        f"Tone:\n{tone}\n\n"
        f"Language:\n{language}\n\n"
        f"Additional constraints:\n{reply_constraints or 'No additional constraints.'}\n\n"
        f"Messages:\n{_json_block(messages)}\n\n"
        f"Optional triage results:\n{_json_block(triage)}\n\n"
        "Return valid JSON with this exact top-level shape:\n"
        '{"drafts":[{"source_message_id":"...","subject":"...","body":"...",'
        '"needs_user_confirmation":["..."]}],"skipped":[{"source_message_id":"...","reason":"..."}]}\n'
        "Never claim that a message was sent. Do not invent dates, prices, approvals, or commitments. "
        "Put uncertain details in needs_user_confirmation."
    )
    return call_hy3(prompt, reasoning=reasoning)


def generate_inbox_digest_with_hy3(
    messages_json: str,
    triage_json: str = "",
    action_items_json: str = "",
    audience: str = "inbox owner",
    reasoning: str | None = "low",
) -> str:
    messages, envelope = _parse_messages_json(messages_json)
    triage = _parse_optional_json(triage_json, "triage_json")
    action_items = _parse_optional_json(action_items_json, "action_items_json")
    prompt = (
        f"Create a concise Markdown inbox digest for the {audience}.\n\n"
        f"Source metadata:\n{_json_block({key: value for key, value in envelope.items() if key != 'messages'})}\n\n"
        f"Messages:\n{_json_block(messages)}\n\n"
        f"Optional triage results:\n{_json_block(triage)}\n\n"
        f"Optional action items:\n{_json_block(action_items)}\n\n"
        "Use these sections:\n"
        "# Inbox Digest\n"
        "## Handle First\n"
        "## Replies Needed\n"
        "## Action Items\n"
        "## Waiting and Follow-up\n"
        "## Informational\n\n"
        "Omit empty sections. Preserve uncertainty and do not invent facts."
    )
    return call_hy3(prompt, reasoning=reasoning)
