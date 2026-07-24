from __future__ import annotations

import json
import os
from email import policy
from email.message import Message
from email.parser import BytesParser
from html.parser import HTMLParser
from pathlib import Path
from typing import Any


SUPPORTED_SUFFIXES = {".eml", ".json", ".jsonl", ".md", ".txt"}
DEFAULT_MAX_MESSAGES = 50
DEFAULT_MAX_BODY_CHARS = 12_000


class _HTMLTextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._parts: list[str] = []

    def handle_data(self, data: str) -> None:
        if data.strip():
            self._parts.append(data.strip())

    def text(self) -> str:
        return "\n".join(self._parts)


def _allowed_roots() -> list[Path]:
    configured = os.environ.get("MESSAGE_ASSISTANT_ALLOWED_ROOTS", "")
    if configured.strip():
        roots = [Path(item).expanduser().resolve() for item in configured.split(os.pathsep) if item.strip()]
    else:
        roots = [Path.cwd().resolve()]
    return roots


def resolve_source_path(source_path: str) -> Path:
    source = Path(source_path).expanduser().resolve()
    if not source.exists():
        raise FileNotFoundError(f"source_path does not exist: {source}")

    if not any(source == root or root in source.parents for root in _allowed_roots()):
        allowed = ", ".join(str(root) for root in _allowed_roots())
        raise PermissionError(f"source_path is outside MESSAGE_ASSISTANT_ALLOWED_ROOTS: {allowed}")
    return source


def _html_to_text(value: str) -> str:
    parser = _HTMLTextExtractor()
    parser.feed(value)
    return parser.text()


def _message_body(message: Message) -> str:
    body = message.get_body(preferencelist=("plain", "html"))
    if body is not None:
        content = body.get_content()
        return _html_to_text(content) if body.get_content_type() == "text/html" else str(content)

    if message.is_multipart():
        parts: list[str] = []
        for part in message.walk():
            if part.get_content_maintype() == "text" and part.get_content_disposition() != "attachment":
                content = part.get_content()
                parts.append(_html_to_text(content) if part.get_content_type() == "text/html" else str(content))
        return "\n".join(parts)
    return str(message.get_content())


def _as_recipients(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item).strip() for item in value if str(item).strip()]
    return [item.strip() for item in str(value).split(",") if item.strip()]


def _normalize_message(raw: dict[str, Any], fallback_id: str, source: str) -> dict[str, Any]:
    body = raw.get("body", raw.get("content", raw.get("text", "")))
    return {
        "id": str(raw.get("id") or fallback_id),
        "channel": str(raw.get("channel") or "message"),
        "sender": str(raw.get("sender") or raw.get("from") or ""),
        "recipients": _as_recipients(raw.get("recipients", raw.get("to"))),
        "subject": str(raw.get("subject") or raw.get("title") or ""),
        "timestamp": str(raw.get("timestamp") or raw.get("date") or ""),
        "body": str(body or ""),
        "source": source,
    }


def _load_eml(path: Path) -> list[dict[str, Any]]:
    with path.open("rb") as file:
        message = BytesParser(policy=policy.default).parse(file)
    return [
        {
            "id": message.get("Message-ID") or path.stem,
            "channel": "email",
            "sender": str(message.get("From") or ""),
            "recipients": _as_recipients(message.get("To")),
            "subject": str(message.get("Subject") or ""),
            "timestamp": str(message.get("Date") or ""),
            "body": _message_body(message),
            "source": str(path),
        }
    ]


def _load_json(path: Path) -> list[dict[str, Any]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(payload, dict):
        payload = payload.get("messages", [payload])
    if not isinstance(payload, list):
        raise ValueError(f"JSON source must be an object, a list, or contain a messages list: {path}")

    messages: list[dict[str, Any]] = []
    for index, raw in enumerate(payload, start=1):
        if not isinstance(raw, dict):
            raise ValueError(f"Message {index} in {path} is not an object")
        messages.append(_normalize_message(raw, f"{path.stem}-{index}", str(path)))
    return messages


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    messages: list[dict[str, Any]] = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        raw = json.loads(line)
        if not isinstance(raw, dict):
            raise ValueError(f"Line {line_number} in {path} is not a JSON object")
        messages.append(_normalize_message(raw, f"{path.stem}-{line_number}", str(path)))
    return messages


def _load_text(path: Path) -> list[dict[str, Any]]:
    return [
        {
            "id": path.stem,
            "channel": "message",
            "sender": "",
            "recipients": [],
            "subject": path.stem.replace("_", " ").replace("-", " "),
            "timestamp": "",
            "body": path.read_text(encoding="utf-8"),
            "source": str(path),
        }
    ]


def _load_file(path: Path) -> list[dict[str, Any]]:
    suffix = path.suffix.lower()
    if suffix == ".eml":
        return _load_eml(path)
    if suffix == ".json":
        return _load_json(path)
    if suffix == ".jsonl":
        return _load_jsonl(path)
    if suffix in {".md", ".txt"}:
        return _load_text(path)
    raise ValueError(f"Unsupported message file type: {path.suffix or '<none>'}")


def load_messages(
    source_path: str,
    recursive: bool = False,
    max_messages: int = DEFAULT_MAX_MESSAGES,
    max_body_chars: int = DEFAULT_MAX_BODY_CHARS,
) -> str:
    """Load email and message files into a normalized JSON envelope."""
    if not 1 <= max_messages <= 500:
        raise ValueError("max_messages must be between 1 and 500")
    if not 200 <= max_body_chars <= 100_000:
        raise ValueError("max_body_chars must be between 200 and 100000")

    source = resolve_source_path(source_path)
    if source.is_file():
        files = [source]
    else:
        iterator = source.rglob("*") if recursive else source.glob("*")
        files = sorted(path for path in iterator if path.is_file() and path.suffix.lower() in SUPPORTED_SUFFIXES)

    messages: list[dict[str, Any]] = []
    truncated_bodies = 0
    for path in files:
        for message in _load_file(path):
            if len(messages) >= max_messages:
                break
            body = message["body"]
            if len(body) > max_body_chars:
                message["body"] = body[:max_body_chars] + "\n\n[body truncated]"
                message["body_truncated"] = True
                truncated_bodies += 1
            messages.append(message)
        if len(messages) >= max_messages:
            break

    return json.dumps(
        {
            "source_path": str(source),
            "message_count": len(messages),
            "truncated_bodies": truncated_bodies,
            "messages": messages,
        },
        ensure_ascii=False,
        indent=2,
    )
