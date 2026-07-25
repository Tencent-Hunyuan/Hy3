from pathlib import Path

import pytest
from pypdf import PdfWriter

from hy3_misconception_tutor.parsers import MaterialParseError, parse_document


def test_markdown_preserves_heading_and_line_range(tmp_path: Path) -> None:
    path = tmp_path / "lesson.md"
    path.write_text(
        "# Context Limits\n\nThe model context window and hosted input limit differ.\n",
        encoding="utf-8",
    )

    parsed = parse_document(path)

    assert parsed.media_type == "text/markdown"
    assert parsed.chunks[0].heading == "Context Limits"
    assert parsed.chunks[0].start_line == 1
    assert "heading 'Context Limits'" in parsed.chunks[0].location


def test_plain_text_has_line_location(tmp_path: Path) -> None:
    path = tmp_path / "lesson.txt"
    path.write_text("First line\nSecond line\n", encoding="utf-8")

    parsed = parse_document(path)

    assert parsed.chunks[0].location == "plain text, lines 1-2"
    assert parsed.content_hash


def test_blank_pdf_is_rejected_with_ocr_hint(tmp_path: Path) -> None:
    path = tmp_path / "scan.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    with path.open("wb") as handle:
        writer.write(handle)

    with pytest.raises(MaterialParseError, match="OCR"):
        parse_document(path)


def test_pdf_page_processing_limit_is_enforced(tmp_path: Path) -> None:
    path = tmp_path / "many-pages.pdf"
    writer = PdfWriter()
    for _ in range(3):
        writer.add_blank_page(width=72, height=72)
    with path.open("wb") as handle:
        writer.write(handle)

    with pytest.raises(MaterialParseError, match="2-page processing limit"):
        parse_document(path, max_pdf_pages=2)


def test_pdf_declared_page_limit_is_checked_before_pages_are_accessed(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class FakeReader:
        def __init__(self, _stream) -> None:
            self.trailer = {"/Root": {"/Pages": {"/Count": 3}}}

        @property
        def pages(self):
            raise AssertionError("pages must not be accessed before the declared-count check")

    path = tmp_path / "declared-many-pages.pdf"
    path.write_bytes(b"%PDF-fake")
    monkeypatch.setattr("hy3_misconception_tutor.parsers.PdfReader", FakeReader)

    with pytest.raises(MaterialParseError, match="2-page processing limit"):
        parse_document(path, max_pdf_pages=2)


def test_extracted_text_limit_is_enforced(tmp_path: Path) -> None:
    path = tmp_path / "large.txt"
    path.write_text("x" * 500, encoding="utf-8")

    with pytest.raises(MaterialParseError, match="character limit"):
        parse_document(path, max_extracted_chars=100)


def test_oversized_single_line_is_split_with_same_line_location(
    tmp_path: Path,
) -> None:
    path = tmp_path / "single-line.txt"
    path.write_text("x" * 10_000, encoding="utf-8")

    parsed = parse_document(path, target_chunk_chars=1_400)

    assert len(parsed.chunks) == 8
    assert max(len(chunk.text) for chunk in parsed.chunks) <= 1_400
    assert {chunk.start_line for chunk in parsed.chunks} == {1}
    assert {chunk.end_line for chunk in parsed.chunks} == {1}


def test_markdown_heading_syntax_inside_fence_is_not_a_section(
    tmp_path: Path,
) -> None:
    path = tmp_path / "fenced.md"
    path.write_text(
        "# Real heading\n\n```python\n# not a heading\n```\n",
        encoding="utf-8",
    )

    parsed = parse_document(path)

    assert {chunk.heading for chunk in parsed.chunks} == {"Real heading"}


def test_snapshot_file_byte_limit_is_enforced(tmp_path: Path) -> None:
    path = tmp_path / "large.txt"
    path.write_text("x" * 500, encoding="utf-8")

    with pytest.raises(MaterialParseError, match="byte limit"):
        parse_document(path, max_file_bytes=100)


def test_snapshot_rechecks_allowed_root(tmp_path: Path) -> None:
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("outside", encoding="utf-8")

    with pytest.raises(MaterialParseError, match="outside"):
        parse_document(outside, allowed_roots=[allowed])
