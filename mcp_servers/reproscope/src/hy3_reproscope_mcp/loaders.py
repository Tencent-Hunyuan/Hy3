"""Deterministic local file loaders for ReproScope tools."""

from __future__ import annotations

import csv
import io
import json
import math
import re
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from pypdf import PdfReader

from .config import Settings
from .errors import ParseError, TotalInputTooLargeError, UnsupportedFileTypeError
from .models import SourceReference, SourceType, ToolWarning
from .workspace import Workspace, make_relative_path, sha256_bytes

SOURCE_TYPE_BY_SUFFIX = {
    ".pdf": SourceType.PDF,
    ".md": SourceType.MARKDOWN,
    ".markdown": SourceType.MARKDOWN,
    ".txt": SourceType.TEXT,
    ".csv": SourceType.CSV,
    ".json": SourceType.JSON,
    ".jsonl": SourceType.JSONL,
    ".yaml": SourceType.YAML,
    ".yml": SourceType.YAML,
    ".log": SourceType.LOG,
}

SEGMENT_LINE_LIMIT = 20


@dataclass(frozen=True)
class LoadedSegment:
    """Prompt-sized evidence with a stable, source-local locator."""

    locator: str
    text: str
    reference: SourceReference

    def to_prompt_dict(self) -> dict[str, str]:
        return {"locator": self.locator, "text": self.text}


@dataclass(frozen=True)
class LoadedSource:
    source_id: str
    source_type: SourceType
    source_path: str
    content_hash: str
    excerpt: str
    full_char_count: int
    truncated: bool
    reference: SourceReference
    segments: tuple[LoadedSegment, ...]
    numeric_stats: dict[str, dict[str, float | int]]

    def to_prompt_dict(self) -> dict[str, Any]:
        return {
            "source_id": self.source_id,
            "source_type": self.source_type.value,
            "source_path": self.source_path,
            "content_hash": self.content_hash,
            "full_char_count": self.full_char_count,
            "truncated": self.truncated,
            "segments": [segment.to_prompt_dict() for segment in self.segments],
        }


@dataclass(frozen=True)
class LoadedBundle:
    sources: list[LoadedSource]
    warnings: list[ToolWarning]

    def prompt_sources(self) -> list[dict[str, Any]]:
        return [source.to_prompt_dict() for source in self.sources]

    def valid_locators(self) -> dict[str, set[str]]:
        return {source.source_id: {segment.locator for segment in source.segments} for source in self.sources}

    def source_references(self) -> list[SourceReference]:
        return [source.reference for source in self.sources]

    def citation_references(self) -> dict[str, dict[str, SourceReference]]:
        return {
            source.source_id: {segment.locator: segment.reference for segment in source.segments}
            for source in self.sources
        }


def load_sources(
    paths: list[str],
    *,
    role: str,
    settings: Settings,
    source_id_prefix: str,
) -> LoadedBundle:
    workspace = Workspace(settings)
    sources: list[LoadedSource] = []
    warnings: list[ToolWarning] = []
    total_chars = 0

    for index, raw_path in enumerate(paths, start=1):
        source_id = f"{source_id_prefix}_{index}"
        resolved_path, raw_content = workspace.read_bytes(raw_path)
        source_type = _source_type_for_path(resolved_path)
        text, numeric_stats = _extract_text(resolved_path, raw_content, source_type)
        excerpt, truncated = _truncate(text, settings.reproscope_max_source_chars)
        total_chars += len(excerpt)
        if total_chars > settings.reproscope_max_total_chars:
            raise TotalInputTooLargeError(
                "Loaded source excerpts exceed REPROSCOPE_MAX_TOTAL_CHARS.",
                hint="Reduce the number of files or increase REPROSCOPE_MAX_TOTAL_CHARS.",
            )

        content_hash = sha256_bytes(raw_content)
        source_path = make_relative_path(resolved_path, workspace.allowed_roots)
        reference = _reference_for_source(
            source_id=source_id,
            source_path=source_path,
            source_type=source_type,
            content_hash=content_hash,
            excerpt=excerpt,
        )
        segments = _segments_for_source(
            source_id=source_id,
            source_path=source_path,
            source_type=source_type,
            content_hash=content_hash,
            excerpt=excerpt,
        )
        sources.append(
            LoadedSource(
                source_id=source_id,
                source_type=source_type,
                source_path=source_path,
                content_hash=content_hash,
                excerpt=excerpt,
                full_char_count=len(text),
                truncated=truncated,
                reference=reference,
                segments=segments,
                numeric_stats=numeric_stats,
            )
        )
        if truncated:
            warnings.append(
                ToolWarning(
                    code="SOURCE_TRUNCATED",
                    message=f"{role} source was truncated for prompt size: {source_path}",
                    source_references=[reference],
                )
            )

    return LoadedBundle(sources=sources, warnings=warnings)


def _source_type_for_path(path: Path) -> SourceType:
    suffix = path.suffix.lower()
    source_type = SOURCE_TYPE_BY_SUFFIX.get(suffix)
    if source_type is None:
        raise UnsupportedFileTypeError(
            f"Unsupported file type: {path.name}",
            hint="Use PDF, markdown, text, CSV, JSON, JSONL, YAML, or log files.",
        )
    return source_type


def _extract_text(
    path: Path,
    content: bytes,
    source_type: SourceType,
) -> tuple[str, dict[str, dict[str, float | int]]]:
    if source_type is SourceType.PDF:
        return _extract_pdf(path, content), {}
    if source_type is SourceType.CSV:
        return _extract_csv(path, content)
    if source_type is SourceType.JSON:
        return _extract_json(path, content)
    if source_type is SourceType.JSONL:
        return _extract_jsonl(path, content)
    return _decode_text(path, content), {}


def _extract_pdf(path: Path, content: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(content))
        pages = [f"[PAGE {index}]\n{page.extract_text() or ''}" for index, page in enumerate(reader.pages, start=1)]
    except Exception as exc:
        raise ParseError(
            f"Could not parse PDF file: {path.name}",
            hint="Check that the PDF is readable and not encrypted.",
        ) from exc

    extracted = "\n\n".join(pages).strip()
    if not extracted or all(not page.split("\n", maxsplit=1)[-1].strip() for page in pages):
        raise ParseError(
            f"PDF contains no extractable text: {path.name}",
            hint="Run OCR first, then provide the OCR PDF or exported markdown/text.",
        )
    return extracted


def _decode_text(path: Path, content: bytes) -> str:
    try:
        return content.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ParseError(
            f"Could not decode file as UTF-8: {path.name}",
            hint="Convert the file to UTF-8 before loading it.",
        ) from exc


def _extract_json(
    path: Path,
    content: bytes,
) -> tuple[str, dict[str, dict[str, float | int]]]:
    text = _decode_text(path, content)
    try:
        payload = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ParseError(f"Could not parse JSON file: {path.name}") from exc
    rows = _tabular_records(payload)
    numeric_stats = _numeric_stats(rows, _record_columns(rows)) if rows else {}
    rendered = {
        "payload": payload,
        "numeric_stats": numeric_stats,
    }
    return json.dumps(rendered, ensure_ascii=False, indent=2, sort_keys=True), numeric_stats


def _extract_jsonl(
    path: Path,
    content: bytes,
) -> tuple[str, dict[str, dict[str, float | int]]]:
    text = _decode_text(path, content)
    records: list[Any] = []
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            records.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ParseError(f"Could not parse JSONL at line {line_number}: {path.name}") from exc
    rows = [record for record in records if isinstance(record, dict)]
    numeric_stats = _numeric_stats(rows, _record_columns(rows)) if rows else {}
    payload = {"jsonl_records": records, "numeric_stats": numeric_stats}
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), numeric_stats


def _extract_csv(
    path: Path,
    content: bytes,
) -> tuple[str, dict[str, dict[str, float | int]]]:
    text = _decode_text(path, content)
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    if reader.fieldnames is None:
        raise ParseError(f"CSV file has no header row: {path.name}")

    numeric_stats = _numeric_stats(rows, reader.fieldnames)
    payload = {
        "columns": reader.fieldnames,
        "row_count": len(rows),
        "sample_rows": rows[:30],
        "numeric_stats": numeric_stats,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True), numeric_stats


def _numeric_stats(
    rows: list[dict[str, Any]],
    columns: list[str],
) -> dict[str, dict[str, float | int]]:
    stats: dict[str, dict[str, float | int]] = {}
    for column in columns:
        values: list[float] = []
        ignored_non_finite = 0
        for row in rows:
            raw_value = row.get(column)
            if isinstance(raw_value, bool):
                continue
            try:
                numeric_value = float(raw_value)
            except (TypeError, ValueError):
                continue
            if not math.isfinite(numeric_value):
                ignored_non_finite += 1
                continue
            values.append(numeric_value)
        if values:
            stats[column] = {
                "count": len(values),
                "min": min(values),
                "max": max(values),
                "mean": sum(values) / len(values),
                "stddev": statistics.stdev(values) if len(values) > 1 else 0.0,
                "ignored_non_finite": ignored_non_finite,
            }
    return stats


def _tabular_records(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, list) and all(isinstance(record, dict) for record in payload):
        return payload
    if isinstance(payload, dict):
        for key in ("records", "results", "runs", "metrics"):
            candidate = payload.get(key)
            if isinstance(candidate, list) and all(isinstance(record, dict) for record in candidate):
                return candidate
    return []


def _record_columns(rows: list[dict[str, Any]]) -> list[str]:
    return sorted({str(column) for row in rows for column in row})


def _segments_for_source(
    *,
    source_id: str,
    source_path: str,
    source_type: SourceType,
    content_hash: str,
    excerpt: str,
) -> tuple[LoadedSegment, ...]:
    if source_type is SourceType.PDF:
        segments = _pdf_segments(
            source_id=source_id,
            source_path=source_path,
            source_type=source_type,
            content_hash=content_hash,
            excerpt=excerpt,
        )
    else:
        segments = _line_segments(
            source_id=source_id,
            source_path=source_path,
            source_type=source_type,
            content_hash=content_hash,
            text=excerpt,
        )
    return tuple(segments)


def _line_segments(
    *,
    source_id: str,
    source_path: str,
    source_type: SourceType,
    content_hash: str,
    text: str,
    page: int | None = None,
) -> list[LoadedSegment]:
    lines = text.splitlines() or [""]
    segments: list[LoadedSegment] = []
    for offset in range(0, len(lines), SEGMENT_LINE_LIMIT):
        start = offset + 1
        end = min(offset + SEGMENT_LINE_LIMIT, len(lines))
        segment_text = "\n".join(lines[offset:end])
        if page is None:
            locator = f"L{start}" if start == end else f"L{start}-L{end}"
        elif len(lines) <= SEGMENT_LINE_LIMIT:
            locator = f"P{page}"
        else:
            locator = f"P{page}:L{start}-L{end}"
        reference = SourceReference(
            source_id=source_id,
            source_path=source_path,
            source_type=source_type,
            content_hash=content_hash,
            page=page,
            line_start=start,
            line_end=end,
            excerpt=segment_text[:1000],
        )
        segments.append(LoadedSegment(locator=locator, text=segment_text, reference=reference))
    return segments


def _pdf_segments(
    *,
    source_id: str,
    source_path: str,
    source_type: SourceType,
    content_hash: str,
    excerpt: str,
) -> list[LoadedSegment]:
    matches = list(re.finditer(r"\[PAGE (\d+)\]\n", excerpt))
    segments: list[LoadedSegment] = []
    for index, match in enumerate(matches):
        page = int(match.group(1))
        content_start = match.end()
        content_end = matches[index + 1].start() if index + 1 < len(matches) else len(excerpt)
        page_text = excerpt[content_start:content_end].strip()
        segments.extend(
            _line_segments(
                source_id=source_id,
                source_path=source_path,
                source_type=source_type,
                content_hash=content_hash,
                text=page_text,
                page=page,
            )
        )
    return segments


def _truncate(text: str, limit: int) -> tuple[str, bool]:
    if len(text) <= limit:
        return text, False
    return text[:limit] + "\n[TRUNCATED]", True


def _reference_for_source(
    *,
    source_id: str,
    source_path: str,
    source_type: SourceType,
    content_hash: str,
    excerpt: str,
) -> SourceReference:
    line_count = max(1, excerpt.count("\n") + 1)
    return SourceReference(
        source_id=source_id,
        source_path=source_path,
        source_type=source_type,
        content_hash=content_hash,
        line_start=1,
        line_end=line_count,
        excerpt=excerpt[:1000],
    )
