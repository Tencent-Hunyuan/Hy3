"""Unit tests for hy3-research-assistant-mcp."""

from __future__ import annotations

import pytest

from hy3_research_mcp.file_utils import read_document
from hy3_research_mcp.search import format_search_results, _strip_html


def test_strip_html():
    assert _strip_html("<b>Hello</b> world") == "Hello world"


def test_format_empty_results():
    assert "No search results" in format_search_results([])


def test_read_document_not_found(tmp_path):
    with pytest.raises(FileNotFoundError):
        read_document(str(tmp_path / "missing.txt"))


def test_read_document_success(tmp_path):
    f = tmp_path / "note.md"
    f.write_text("# Title\n\nContent here.", encoding="utf-8")
    content = read_document(str(f))
    assert "Content here" in content
