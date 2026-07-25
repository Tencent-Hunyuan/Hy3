"""Bounded text extraction with source-location preservation."""

from __future__ import annotations

import hashlib
import io
import os
import re
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from pypdf import PdfReader

PARSER_VERSION = "2"
DEFAULT_CHUNK_CHARS = 1_400
MIN_CHUNK_CHARS = 80
DEFAULT_MAX_EXTRACTED_CHARS = 5_000_000
DEFAULT_MAX_CHUNKS = 5_000
DEFAULT_MAX_FILE_BYTES = 25 * 1024 * 1024
DEFAULT_MAX_PDF_PAGES = 2_000


class MaterialParseError(ValueError):
    """A supported file could not yield usable text."""


@dataclass(frozen=True, slots=True)
class ParsedChunk:
    ordinal: int
    text: str
    location: str
    page: int | None = None
    heading: str | None = None
    start_line: int | None = None
    end_line: int | None = None


@dataclass(frozen=True, slots=True)
class ParsedDocument:
    path: Path
    title: str
    media_type: str
    content_hash: str
    parser_version: str
    chunks: tuple[ParsedChunk, ...]


def _snapshot_file(
    path: str | Path,
    *,
    max_file_bytes: int,
    allowed_roots: Iterable[Path] | None,
) -> tuple[Path, bytes]:
    """Read one stable, bounded snapshot after resolving the requested path."""

    try:
        source = Path(path).expanduser().resolve(strict=True)
    except (OSError, ValueError) as exc:
        raise MaterialParseError(f"Cannot resolve material path: {path}") from exc

    roots = tuple(Path(root).expanduser().resolve(strict=False) for root in (allowed_roots or ()))
    if roots and not any(source == root or source.is_relative_to(root) for root in roots):
        raise MaterialParseError(f"Material path is outside the configured allowed roots: {source}")

    try:
        with source.open("rb") as handle:
            before = os.fstat(handle.fileno())
            data = handle.read(max_file_bytes + 1)
            after = os.fstat(handle.fileno())
        resolved_after = Path(path).expanduser().resolve(strict=True)
        path_after = resolved_after.stat()
    except (OSError, ValueError) as exc:
        raise MaterialParseError(f"Cannot read a stable file snapshot: {path}") from exc

    if len(data) > max_file_bytes:
        raise MaterialParseError(f"Material file exceeds the {max_file_bytes}-byte limit: {source}")
    before_identity = (
        before.st_dev,
        before.st_ino,
        before.st_size,
        before.st_mtime_ns,
    )
    after_identity = (
        after.st_dev,
        after.st_ino,
        after.st_size,
        after.st_mtime_ns,
    )
    path_identity = (
        path_after.st_dev,
        path_after.st_ino,
        path_after.st_size,
        path_after.st_mtime_ns,
    )
    if (
        source != resolved_after
        or before_identity != after_identity
        or after_identity != path_identity
        or (
            roots
            and not any(
                resolved_after == root or resolved_after.is_relative_to(root) for root in roots
            )
        )
    ):
        raise MaterialParseError(f"Material changed while it was being read: {source}")
    return source, data


def _nonempty(text: str) -> str:
    return re.sub(r"[ \t]+", " ", text).strip()


def _chunk_lines(
    lines: list[tuple[int, str]],
    *,
    location_prefix: str,
    heading: str | None,
    start_ordinal: int,
    target_chars: int,
) -> list[ParsedChunk]:
    chunks: list[ParsedChunk] = []
    current: list[tuple[int, str]] = []
    current_chars = 0

    def flush() -> None:
        nonlocal current, current_chars
        if not current:
            return
        text = "\n".join(line for _, line in current).strip()
        if text:
            start_line = current[0][0]
            end_line = current[-1][0]
            chunks.append(
                ParsedChunk(
                    ordinal=start_ordinal + len(chunks),
                    text=text,
                    location=f"{location_prefix}, lines {start_line}-{end_line}",
                    heading=heading,
                    start_line=start_line,
                    end_line=end_line,
                )
            )
        current = []
        current_chars = 0

    for line_number, raw in lines:
        line = raw.rstrip()
        if not line.strip():
            if current and current_chars >= MIN_CHUNK_CHARS:
                flush()
            continue
        if len(line) > target_chars:
            flush()
            for start in range(0, len(line), target_chars):
                piece = line[start : start + target_chars].strip()
                if not piece:
                    continue
                current = [(line_number, piece)]
                current_chars = len(piece)
                flush()
            continue
        projected = current_chars + len(line) + (1 if current else 0)
        if current and projected > target_chars:
            flush()
        current.append((line_number, line))
        current_chars += len(line) + (1 if len(current) > 1 else 0)
    flush()
    return chunks


def _parse_markdown(text: str, *, target_chars: int) -> list[ParsedChunk]:
    result: list[ParsedChunk] = []
    current_heading = "(document start)"
    section_lines: list[tuple[int, str]] = []
    fence_character: str | None = None
    fence_length = 0

    def flush_section() -> None:
        nonlocal section_lines
        result.extend(
            _chunk_lines(
                section_lines,
                location_prefix=f"heading {current_heading!r}",
                heading=current_heading,
                start_ordinal=len(result),
                target_chars=target_chars,
            )
        )
        section_lines = []

    for line_number, line in enumerate(text.splitlines(), start=1):
        fence = re.match(r"^\s{0,3}(`{3,}|~{3,})", line)
        if fence:
            marker = fence.group(1)
            if fence_character is None:
                fence_character = marker[0]
                fence_length = len(marker)
            elif marker[0] == fence_character and len(marker) >= fence_length:
                fence_character = None
                fence_length = 0
            section_lines.append((line_number, line))
            continue
        if fence_character is not None:
            section_lines.append((line_number, line))
            continue
        match = re.match(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if match:
            flush_section()
            current_heading = _nonempty(match.group(2))
            section_lines.append((line_number, line))
        else:
            section_lines.append((line_number, line))
    flush_section()
    return result


def _parse_text(text: str, *, target_chars: int) -> list[ParsedChunk]:
    lines = list(enumerate(text.splitlines(), start=1))
    return _chunk_lines(
        lines,
        location_prefix="plain text",
        heading=None,
        start_ordinal=0,
        target_chars=target_chars,
    )


def _pdf_page_chunks(
    text: str, *, page: int, start_ordinal: int, target_chars: int
) -> list[ParsedChunk]:
    normalized = text.replace("\x00", "").strip()
    if not normalized:
        return []
    paragraphs = [_nonempty(part) for part in re.split(r"\n\s*\n", normalized) if _nonempty(part)]
    if not paragraphs:
        paragraphs = [_nonempty(normalized)]

    chunks: list[ParsedChunk] = []
    current: list[str] = []
    length = 0

    def flush() -> None:
        nonlocal current, length
        if not current:
            return
        chunks.append(
            ParsedChunk(
                ordinal=start_ordinal + len(chunks),
                text="\n\n".join(current),
                location=f"page {page}",
                page=page,
            )
        )
        current = []
        length = 0

    for paragraph in paragraphs:
        if len(paragraph) > target_chars:
            flush()
            for start in range(0, len(paragraph), target_chars):
                piece = paragraph[start : start + target_chars].strip()
                if piece:
                    current = [piece]
                    length = len(piece)
                    flush()
            continue
        projected = length + len(paragraph) + (2 if current else 0)
        if current and projected > target_chars:
            flush()
        current.append(paragraph)
        length += len(paragraph) + (2 if len(current) > 1 else 0)
    flush()
    return chunks


def _parse_pdf(
    data: bytes,
    *,
    path: Path,
    target_chars: int,
    max_extracted_chars: int,
    max_chunks: int,
    max_pdf_pages: int,
) -> list[ParsedChunk]:
    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception as exc:
        raise MaterialParseError(f"Cannot read PDF: {path}") from exc
    try:
        root = reader.trailer["/Root"]
        if hasattr(root, "get_object"):
            root = root.get_object()
        pages_root = root["/Pages"]
        if hasattr(pages_root, "get_object"):
            pages_root = pages_root.get_object()
        declared_page_count = int(pages_root["/Count"])
    except Exception as exc:
        raise MaterialParseError(f"PDF page tree has no valid declared count: {path}") from exc
    if declared_page_count < 0:
        raise MaterialParseError(f"PDF declares an invalid page count: {path}")
    if declared_page_count > max_pdf_pages:
        raise MaterialParseError(f"PDF exceeds the {max_pdf_pages}-page processing limit: {path}")

    chunks: list[ParsedChunk] = []
    extracted_characters = 0
    for page_number, page in enumerate(reader.pages, start=1):
        if page_number > max_pdf_pages:
            raise MaterialParseError(
                f"PDF exceeds the {max_pdf_pages}-page processing limit: {path}"
            )
        try:
            text = page.extract_text() or ""
        except Exception as exc:
            raise MaterialParseError(
                f"Text extraction failed on PDF page {page_number}: {path}"
            ) from exc
        page_chunks = _pdf_page_chunks(
            text,
            page=page_number,
            start_ordinal=len(chunks),
            target_chars=target_chars,
        )
        page_characters = sum(len(item.text) for item in page_chunks)
        if extracted_characters + page_characters > max_extracted_chars:
            raise MaterialParseError(
                f"Extracted text exceeds the {max_extracted_chars}-character "
                f"limit on PDF page {page_number}: {path}"
            )
        if len(chunks) + len(page_chunks) > max_chunks:
            raise MaterialParseError(
                f"Document exceeds the {max_chunks}-chunk limit on PDF page {page_number}: {path}"
            )
        chunks.extend(page_chunks)
        extracted_characters += page_characters
    return chunks


def parse_document(
    path: str | Path,
    *,
    target_chunk_chars: int = DEFAULT_CHUNK_CHARS,
    max_extracted_chars: int = DEFAULT_MAX_EXTRACTED_CHARS,
    max_chunks: int = DEFAULT_MAX_CHUNKS,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
    max_pdf_pages: int = DEFAULT_MAX_PDF_PAGES,
    allowed_roots: Iterable[Path] | None = None,
) -> ParsedDocument:
    """Parse a previously validated file into location-aware chunks."""

    if target_chunk_chars < 200:
        raise ValueError("target_chunk_chars must be at least 200")
    if max_extracted_chars < 1 or max_chunks < 1 or max_file_bytes < 1 or max_pdf_pages < 1:
        raise ValueError("extraction limits must be positive")
    source, data = _snapshot_file(
        path,
        max_file_bytes=max_file_bytes,
        allowed_roots=allowed_roots,
    )
    suffix = source.suffix.lower()
    if suffix == ".pdf":
        media_type = "application/pdf"
        chunks = _parse_pdf(
            data,
            path=source,
            target_chars=target_chunk_chars,
            max_extracted_chars=max_extracted_chars,
            max_chunks=max_chunks,
            max_pdf_pages=max_pdf_pages,
        )
    elif suffix in {".md", ".markdown"}:
        media_type = "text/markdown"
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise MaterialParseError(f"Markdown is not valid UTF-8: {source}") from exc
        chunks = _parse_markdown(text, target_chars=target_chunk_chars)
    elif suffix == ".txt":
        media_type = "text/plain"
        try:
            text = data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise MaterialParseError(f"Text file is not valid UTF-8: {source}") from exc
        chunks = _parse_text(text, target_chars=target_chunk_chars)
    else:
        raise MaterialParseError(f"Unsupported material type: {suffix}")

    usable = tuple(chunk for chunk in chunks if chunk.text.strip())
    if not usable:
        hint = " The PDF may be scanned and require OCR." if suffix == ".pdf" else ""
        raise MaterialParseError(f"No extractable text found in {source}.{hint}")
    extracted_chars = sum(len(chunk.text) for chunk in usable)
    if extracted_chars > max_extracted_chars:
        raise MaterialParseError(
            f"Extracted text exceeds the {max_extracted_chars}-character limit: {source}"
        )
    if len(usable) > max_chunks:
        raise MaterialParseError(f"Document exceeds the {max_chunks}-chunk limit: {source}")
    normalized = tuple(
        ParsedChunk(
            ordinal=index,
            text=chunk.text,
            location=chunk.location,
            page=chunk.page,
            heading=chunk.heading,
            start_line=chunk.start_line,
            end_line=chunk.end_line,
        )
        for index, chunk in enumerate(usable)
    )
    return ParsedDocument(
        path=source,
        title=source.stem,
        media_type=media_type,
        content_hash=hashlib.sha256(data).hexdigest(),
        parser_version=PARSER_VERSION,
        chunks=normalized,
    )
