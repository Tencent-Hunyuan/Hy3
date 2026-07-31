"""Tests for history store and classification helpers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from hy3_research_mcp.history_store import (
    append_document_view,
    build_search_queries_from_history,
    get_interest_profile,
)


@pytest.fixture
def isolated_history(tmp_path, monkeypatch):
    monkeypatch.setenv("HY3_HISTORY_DIR", str(tmp_path))
    yield tmp_path


def test_append_and_profile(isolated_history):
    append_document_view(
        "/docs/paper.md",
        {"category": "AI/机器学习", "tags": ["MoE", "Hy3"], "summary": "MoE 架构研究"},
    )
    profile = get_interest_profile()
    assert profile["total_views"] == 1
    assert "AI/机器学习" in profile["categories"]
    assert "MoE" in profile["top_tags"]


def test_build_search_queries(isolated_history):
    append_document_view(
        "/docs/paper.md",
        {"category": "生物/医学", "tags": ["CRISPR"], "summary": "基因编辑"},
    )
    queries = build_search_queries_from_history()
    assert len(queries) >= 1
    assert any("生物" in q or "CRISPR" in q or "latest" in q for q in queries)
