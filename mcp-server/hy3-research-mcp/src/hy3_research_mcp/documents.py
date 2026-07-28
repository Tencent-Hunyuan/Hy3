"""Local file reading and parsing (external data source #2).

Supported formats: .txt .md .markdown .json .csv .tsv .diff .patch
and any other text-like file; .pdf when the optional pypdf extra is installed.

Content is truncated to a character budget so it fits comfortably inside
Hy3's 256K-token context window.
"""

from __future__ import annotations

from pathlib import Path

_TEXT_SUFFIXES = {
    ".txt", ".md", ".markdown", ".rst", ".json", ".jsonl", ".csv", ".tsv",
    ".diff", ".patch", ".py", ".js", ".ts", ".java", ".go", ".rs", ".c",
    ".cpp", ".h", ".hpp", ".yaml", ".yml", ".toml", ".ini", ".xml", ".html",
    ".css", ".sh", ".sql", ".log",
}


class DocumentError(RuntimeError):
    pass


def read_document(file_path: str, max_chars: int = 400_000) -> tuple[str, bool]:
    """Read a local file and return (content, truncated).

    Raises DocumentError with an actionable message on failure.
    """
    path = Path(file_path).expanduser()
    if not path.is_absolute():
        path = path.resolve()
    if not path.exists():
        raise DocumentError(f"File not found: {path}")
    if not path.is_file():
        raise DocumentError(f"Not a file: {path}")

    suffix = path.suffix.lower()
    if suffix == ".pdf":
        content = _read_pdf(path)
    elif suffix in _TEXT_SUFFIXES or suffix == "":
        content = _read_text(path)
    else:
        content = _read_text(path)

    truncated = len(content) > max_chars
    if truncated:
        content = content[:max_chars]
    return content, truncated


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        try:
            return path.read_text(encoding="gbk")
        except UnicodeDecodeError as err:
            raise DocumentError(
                f"Cannot decode {path} as UTF-8 or GBK; is it a binary file?"
            ) from err


def _read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as err:
        raise DocumentError(
            "PDF support requires the optional dependency. Install with: "
            "pip install 'hy3-research-mcp[pdf]'"
        ) from err
    reader = PdfReader(str(path))
    pages = []
    for i, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        pages.append(f"--- page {i} ---\n{text}")
    return "\n".join(pages)
