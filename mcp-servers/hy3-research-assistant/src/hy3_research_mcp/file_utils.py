"""Safe local file reading utilities."""

from __future__ import annotations

import json
import os
from pathlib import Path

ALLOWED_EXTENSIONS = {".txt", ".md", ".csv", ".json", ".py", ".yaml", ".yml", ".html", ".xml"}


def _allowed_roots() -> list[Path] | None:
    raw = os.environ.get("HY3_ALLOWED_ROOTS", "").strip()
    if not raw:
        return None
    return [Path(p).resolve() for p in raw.split(os.pathsep) if p.strip()]


def _is_under_allowed_root(path: Path) -> bool:
    roots = _allowed_roots()
    if roots is None:
        return True
    resolved = path.resolve()
    return any(resolved == root or root in resolved.parents for root in roots)


def read_document(file_path: str, max_chars: int = 50000) -> str:
    """Read a local document with optional path restriction."""
    path = Path(file_path).expanduser().resolve()

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    if not path.is_file():
        raise ValueError(f"Not a file: {file_path}")
    if path.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise ValueError(
            f"Unsupported file type '{path.suffix}'. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}"
        )
    if not _is_under_allowed_root(path):
        raise PermissionError(
            f"Access denied: {file_path} is outside HY3_ALLOWED_ROOTS"
        )

    content = path.read_text(encoding="utf-8", errors="replace")
    if len(content) > max_chars:
        content = content[:max_chars] + f"\n\n...[truncated at {max_chars} chars]"

    if path.suffix.lower() == ".json":
        try:
            parsed = json.loads(content)
            content = json.dumps(parsed, indent=2, ensure_ascii=False)
        except json.JSONDecodeError:
            pass

    return content
