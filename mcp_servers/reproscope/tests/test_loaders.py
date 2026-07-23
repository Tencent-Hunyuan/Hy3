from __future__ import annotations

import json

import pytest
from pypdf import PdfWriter

from hy3_reproscope_mcp.config import Settings
from hy3_reproscope_mcp.errors import ParseError, PathPolicyError
from hy3_reproscope_mcp.loaders import load_sources


def test_csv_loader_builds_deterministic_summary(tmp_path) -> None:
    csv_path = tmp_path / "results.csv"
    csv_path.write_text("seed,accuracy,split\n1,0.8,test\n2,0.9,test\n", encoding="utf-8")
    settings = Settings(REPROSCOPE_ALLOWED_ROOTS=str(tmp_path))

    bundle = load_sources(
        [str(csv_path)],
        role="reproduction",
        settings=settings,
        source_id_prefix="repro",
    )

    summary = json.loads(bundle.sources[0].excerpt)
    assert summary["row_count"] == 2
    assert summary["numeric_stats"]["accuracy"]["mean"] == pytest.approx(0.85)
    assert summary["numeric_stats"]["accuracy"]["stddev"] == pytest.approx(0.070710678)
    assert bundle.sources[0].numeric_stats["accuracy"]["count"] == 2
    assert bundle.sources[0].reference.source_id == "repro_1"
    assert bundle.sources[0].segments[0].locator == "L1-L20"
    assert bundle.valid_locators()["repro_1"]
    assert bundle.warnings == []


def test_text_loader_exposes_stable_line_locators(tmp_path) -> None:
    paper_path = tmp_path / "paper.md"
    paper_path.write_text("first line\nsecond line\n", encoding="utf-8")
    settings = Settings(REPROSCOPE_ALLOWED_ROOTS=str(tmp_path))

    bundle = load_sources(
        [str(paper_path)],
        role="paper",
        settings=settings,
        source_id_prefix="paper",
    )

    segment = bundle.sources[0].segments[0]
    assert segment.locator == "L1-L2"
    assert segment.reference.line_start == 1
    assert segment.reference.line_end == 2
    assert bundle.prompt_sources()[0]["segments"][0]["text"] == "first line\nsecond line"
    citation_reference = bundle.citation_references()["paper_1"]["L1-L2"]
    assert citation_reference.content_hash == bundle.sources[0].content_hash


@pytest.mark.parametrize(
    ("filename", "content"),
    [
        (
            "results.json",
            '[{"seed": 1, "accuracy": 0.8, "converged": true}, {"seed": 2, "accuracy": 0.9, "converged": false}]',
        ),
        ("results.jsonl", '{"seed": 1, "accuracy": 0.8}\n{"seed": 2, "accuracy": 0.9}\n'),
    ],
)
def test_structured_loader_builds_deterministic_numeric_stats(tmp_path, filename, content) -> None:
    result_path = tmp_path / filename
    result_path.write_text(content, encoding="utf-8")
    settings = Settings(REPROSCOPE_ALLOWED_ROOTS=str(tmp_path))

    bundle = load_sources(
        [str(result_path)],
        role="reproduction",
        settings=settings,
        source_id_prefix="repro",
    )

    stats = bundle.sources[0].numeric_stats["accuracy"]
    assert stats["count"] == 2
    assert stats["mean"] == pytest.approx(0.85)
    assert stats["stddev"] == pytest.approx(0.070710678)
    assert "converged" not in bundle.sources[0].numeric_stats


@pytest.mark.parametrize(
    ("filename", "content"),
    [
        ("results.csv", "accuracy\n0.8\nNaN\nInfinity\n0.9\n"),
        (
            "results.json",
            '[{"accuracy": 0.8}, {"accuracy": "NaN"}, {"accuracy": "Infinity"}, {"accuracy": 0.9}]',
        ),
        (
            "results.jsonl",
            '{"accuracy": 0.8}\n{"accuracy": "NaN"}\n{"accuracy": "Infinity"}\n{"accuracy": 0.9}\n',
        ),
    ],
)
def test_structured_loader_ignores_non_finite_values(tmp_path, filename, content) -> None:
    result_path = tmp_path / filename
    result_path.write_text(content, encoding="utf-8")
    settings = Settings(REPROSCOPE_ALLOWED_ROOTS=str(tmp_path))

    bundle = load_sources(
        [str(result_path)],
        role="reproduction",
        settings=settings,
        source_id_prefix="repro",
    )

    stats = bundle.sources[0].numeric_stats["accuracy"]
    assert stats["count"] == 2
    assert stats["mean"] == pytest.approx(0.85)
    assert stats["stddev"] == pytest.approx(0.070710678)
    assert stats["ignored_non_finite"] == 2


def test_loader_rejects_file_outside_allowed_root(tmp_path) -> None:
    allowed_root = tmp_path / "allowed"
    allowed_root.mkdir()
    outside_path = tmp_path / "outside.md"
    outside_path.write_text("not allowed", encoding="utf-8")
    settings = Settings(REPROSCOPE_ALLOWED_ROOTS=str(allowed_root))

    with pytest.raises(PathPolicyError, match="outside REPROSCOPE_ALLOWED_ROOTS"):
        load_sources(
            [str(outside_path)],
            role="paper",
            settings=settings,
            source_id_prefix="paper",
        )


def test_loader_warns_when_source_is_truncated(tmp_path) -> None:
    paper_path = tmp_path / "paper.md"
    paper_path.write_text("x" * 1200, encoding="utf-8")
    settings = Settings(
        REPROSCOPE_ALLOWED_ROOTS=str(tmp_path),
        REPROSCOPE_MAX_SOURCE_CHARS=1000,
    )

    bundle = load_sources(
        [str(paper_path)],
        role="paper",
        settings=settings,
        source_id_prefix="paper",
    )

    assert bundle.sources[0].truncated is True
    assert bundle.warnings[0].code == "SOURCE_TRUNCATED"


def test_pdf_loader_explains_when_ocr_is_required(tmp_path) -> None:
    pdf_path = tmp_path / "scanned.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=100, height=100)
    with pdf_path.open("wb") as output:
        writer.write(output)
    settings = Settings(REPROSCOPE_ALLOWED_ROOTS=str(tmp_path))

    with pytest.raises(ParseError, match="no extractable text") as exc_info:
        load_sources(
            [str(pdf_path)],
            role="paper",
            settings=settings,
            source_id_prefix="paper",
        )

    assert "OCR" in str(exc_info.value.hint)
