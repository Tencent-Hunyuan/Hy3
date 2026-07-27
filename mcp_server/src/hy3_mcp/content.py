from __future__ import annotations

import csv
import json
from itertools import islice
from pathlib import Path

IGNORED_DIRECTORY_NAMES = {
    ".git",
    ".hg",
    ".idea",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    ".vscode",
    "__pycache__",
    "dist",
    "node_modules",
}
TEXT_SUFFIXES = {
    ".c",
    ".cc",
    ".cpp",
    ".css",
    ".csv",
    ".go",
    ".h",
    ".html",
    ".ini",
    ".java",
    ".js",
    ".json",
    ".jsonl",
    ".md",
    ".py",
    ".rs",
    ".sh",
    ".sql",
    ".toml",
    ".ts",
    ".tsx",
    ".txt",
    ".xml",
    ".yaml",
    ".yml",
}
MAX_SEARCHABLE_FILE_BYTES = 2_000_000
MAX_STRUCTURED_FILE_BYTES = 10_000_000


def resolve_existing_path(path: str, *, directory: bool | None = None) -> Path:
    resolved = Path(path).expanduser().resolve()
    if not resolved.exists():
        raise FileNotFoundError(f"Path does not exist: {resolved}")
    if directory is True and not resolved.is_dir():
        raise NotADirectoryError(f"Expected a directory: {resolved}")
    if directory is False and not resolved.is_file():
        raise IsADirectoryError(f"Expected a file: {resolved}")
    return resolved


def read_text_file(path: str, max_chars: int = 20_000) -> str:
    if not 1 <= max_chars <= 200_000:
        raise ValueError("max_chars must be between 1 and 200000")
    file_path = resolve_existing_path(path, directory=False)
    if file_path.stat().st_size > max_chars * 8:
        prefix = file_path.read_bytes()[: max_chars * 4]
        text = prefix.decode("utf-8", errors="replace")
    else:
        text = file_path.read_text(encoding="utf-8", errors="replace")
    return text if len(text) <= max_chars else f"{text[:max_chars]}\n... [truncated]"


def iter_text_files(root: Path) -> list[Path]:
    return [
        item
        for item in sorted(root.rglob("*"))
        if item.is_file()
        and not any(part in IGNORED_DIRECTORY_NAMES for part in item.relative_to(root).parts)
        and item.suffix.casefold() in TEXT_SUFFIXES
        and item.stat().st_size <= MAX_SEARCHABLE_FILE_BYTES
    ]


def collect_directory(path: str, max_files: int = 10, max_chars: int = 40_000) -> str:
    if not 1 <= max_files <= 50:
        raise ValueError("max_files must be between 1 and 50")
    root = resolve_existing_path(path, directory=True)
    chunks: list[str] = []
    remaining = max_chars
    for file_path in iter_text_files(root)[:max_files]:
        if remaining <= 0:
            break
        try:
            text = read_text_file(str(file_path), min(remaining, 8_000))
        except (OSError, UnicodeError):
            continue
        relative = file_path.relative_to(root)
        chunk = f"## {relative}\n{text}\n"
        chunks.append(chunk)
        remaining -= len(chunk)
    if not chunks:
        raise ValueError(f"No readable files found in: {root}")
    return "\n".join(chunks)


def search_directory(path: str, query: str, max_results: int = 10) -> str:
    if not query.strip():
        raise ValueError("query must not be empty")
    if not 1 <= max_results <= 50:
        raise ValueError("max_results must be between 1 and 50")
    root = resolve_existing_path(path, directory=True)
    terms = [term.casefold() for term in query.split() if term]
    matches: list[tuple[int, Path, int, str]] = []
    for file_path in iter_text_files(root):
        try:
            lines = file_path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line_number, line in enumerate(lines, start=1):
            folded = line.casefold()
            score = sum(folded.count(term) for term in terms)
            if score:
                matches.append((score, file_path, line_number, line.strip()))
    matches.sort(key=lambda item: (-item[0], str(item[1]), item[2]))
    selected = matches[:max_results]
    if not selected:
        return f"No local matches found for: {query}"
    return "\n".join(
        f"- {file_path.relative_to(root)}:{line_number} (score={score}) {line[:500]}"
        for score, file_path, line_number, line in selected
    )


def read_structured_data(path: str, max_rows: int = 200) -> str:
    if not 1 <= max_rows <= 2_000:
        raise ValueError("max_rows must be between 1 and 2000")
    file_path = resolve_existing_path(path, directory=False)
    if file_path.stat().st_size > MAX_STRUCTURED_FILE_BYTES:
        raise ValueError("Structured data file must not exceed 10 MB")
    suffix = file_path.suffix.casefold()
    if suffix == ".csv":
        with file_path.open("r", encoding="utf-8-sig", errors="replace", newline="") as handle:
            rows = list(islice(csv.reader(handle), max_rows))
        return json.dumps({"format": "csv", "rows": rows}, ensure_ascii=False)
    if suffix == ".json":
        data = json.loads(file_path.read_text(encoding="utf-8"))
        if isinstance(data, list):
            data = data[:max_rows]
        return json.dumps({"format": "json", "data": data}, ensure_ascii=False)[:100_000]
    raise ValueError("Only .csv and .json files are supported")
