"""Unit tests for hy3-research-mcp.

All external calls (Hy3 API, search API) are mocked - no real model or
network is required to run these tests.
"""

from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import AsyncMock, patch

import pytest

import hy3_research_mcp.server as server
from hy3_research_mcp.config import Settings
from hy3_research_mcp.documents import DocumentError, read_document
from hy3_research_mcp.search import SearchError, SearchResult


@pytest.fixture(autouse=True)
def reset_client():
    server._hy3 = None
    yield
    server._hy3 = None


def make_results(n: int = 2) -> list[SearchResult]:
    return [
        SearchResult(title=f"Title {i}", url=f"https://example.com/{i}", snippet=f"Snippet {i}")
        for i in range(1, n + 1)
    ]


class TestConfig:
    def test_defaults(self, monkeypatch):
        for var in ("HY3_BASE_URL", "HY3_API_KEY", "HY3_MODEL", "SEARCH_PROVIDER"):
            monkeypatch.delenv(var, raising=False)
        s = Settings.from_env()
        assert s.hy3_api_key == "EMPTY"
        assert s.hy3_model == "hy3"
        assert s.search_provider == "tavily"

    def test_from_env(self, monkeypatch):
        monkeypatch.setenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1")
        monkeypatch.setenv("HY3_MODEL", "hy3-fp8")
        monkeypatch.setenv("HY3_TEMPERATURE", "0.5")
        s = Settings.from_env()
        assert s.hy3_base_url == "http://127.0.0.1:8000/v1"
        assert s.hy3_model == "hy3-fp8"
        assert s.hy3_temperature == 0.5

    def test_validate_dies_without_base_url(self):
        s = Settings(hy3_base_url="")
        with pytest.raises(SystemExit):
            s.validate_or_die()


class TestDocuments:
    def test_read_text(self, tmp_path: Path):
        f = tmp_path / "note.md"
        f.write_text("# hello\nworld", encoding="utf-8")
        content, truncated = read_document(str(f))
        assert "hello" in content
        assert truncated is False

    def test_truncation(self, tmp_path: Path):
        f = tmp_path / "big.txt"
        f.write_text("x" * 1000, encoding="utf-8")
        content, truncated = read_document(str(f), max_chars=100)
        assert len(content) == 100
        assert truncated is True

    def test_missing_file(self):
        with pytest.raises(DocumentError, match="File not found"):
            read_document("Z:/definitely/not/here.txt")

    def test_gbk_fallback(self, tmp_path: Path):
        f = tmp_path / "gbk.txt"
        f.write_bytes("你好世界".encode("gbk"))
        content, _ = read_document(str(f))
        assert "你好世界" in content


class TestWebSearchTool:
    async def test_returns_json(self):
        with patch.object(
            server, "search_web", AsyncMock(return_value=make_results(2))
        ):
            out = await server.web_search("hy3 moe", max_results=2)
        data = json.loads(out)
        assert len(data) == 2
        assert data[0]["url"] == "https://example.com/1"

    async def test_search_error_is_friendly(self):
        with patch.object(
            server, "search_web", AsyncMock(side_effect=SearchError("no key"))
        ):
            out = await server.web_search("q")
        assert out.startswith("Search failed:")

    async def test_empty_results(self):
        with patch.object(server, "search_web", AsyncMock(return_value=[])):
            out = await server.web_search("nothing")
        assert "No results" in out


class TestDeepResearchTool:
    async def test_pipeline_calls_hy3_with_sources(self):
        fake_hy3 = AsyncMock()
        fake_hy3.chat = AsyncMock(return_value="## Key findings\n... [1]")
        with patch.object(
            server, "search_web", AsyncMock(return_value=make_results(3))
        ), patch.object(server, "_client", return_value=fake_hy3):
            out = await server.deep_research("MoE inference cost", depth="deep")
        assert "Key findings" in out
        _, kwargs = fake_hy3.chat.call_args
        assert kwargs.get("reasoning_effort") == "high"
        user_prompt = fake_hy3.chat.call_args[0][1]
        assert "https://example.com/1" in user_prompt

    async def test_quick_uses_low_effort(self):
        fake_hy3 = AsyncMock()
        fake_hy3.chat = AsyncMock(return_value="ok")
        with patch.object(
            server, "search_web", AsyncMock(return_value=make_results(1))
        ), patch.object(server, "_client", return_value=fake_hy3):
            await server.deep_research("topic", depth="quick")
        assert fake_hy3.chat.call_args.kwargs.get("reasoning_effort") == "low"

    async def test_search_failure_aborts(self):
        with patch.object(
            server, "search_web", AsyncMock(side_effect=SearchError("boom"))
        ):
            out = await server.deep_research("topic")
        assert "Research aborted" in out


class TestAnalyzeDocumentTool:
    async def test_answers_from_file(self, tmp_path: Path):
        f = tmp_path / "kb.md"
        f.write_text("Hy3 has 295B parameters.", encoding="utf-8")
        fake_hy3 = AsyncMock()
        fake_hy3.chat = AsyncMock(return_value="295B parameters.")
        with patch.object(server, "_client", return_value=fake_hy3):
            out = await server.analyze_document(str(f), "How many parameters?")
        assert "295B" in out
        user_prompt = fake_hy3.chat.call_args[0][1]
        assert "Hy3 has 295B parameters." in user_prompt

    async def test_missing_file_friendly_error(self):
        out = await server.analyze_document("Z:/nope.txt", "q")
        assert out.startswith("Document error:")

    async def test_truncation_note(self, tmp_path: Path):
        f = tmp_path / "big.txt"
        f.write_text("y" * 500, encoding="utf-8")
        fake_hy3 = AsyncMock()
        fake_hy3.chat = AsyncMock(return_value="answer")
        server.settings.max_context_chars = 100
        try:
            with patch.object(server, "_client", return_value=fake_hy3):
                out = await server.analyze_document(str(f), "q")
        finally:
            server.settings.max_context_chars = 400_000
        assert "truncated" in out


class TestReviewCodeTool:
    SAMPLE_DIFF = (
        "--- a/app.py\n+++ b/app.py\n@@ -1,3 +1,4 @@\n"
        "+import os\n def run():\n-    pass\n+    os.system(input())\n"
    )

    async def test_inline_diff(self):
        fake_hy3 = AsyncMock()
        fake_hy3.chat = AsyncMock(return_value="## Findings\nBlocker: command injection")
        with patch.object(server, "_client", return_value=fake_hy3):
            out = await server.review_code(diff=self.SAMPLE_DIFF, focus="security")
        assert "Blocker" in out
        assert fake_hy3.chat.call_args.kwargs.get("reasoning_effort") == "high"
        system_prompt = fake_hy3.chat.call_args[0][0]
        assert "security" in system_prompt

    async def test_diff_file(self, tmp_path: Path):
        f = tmp_path / "change.diff"
        f.write_text(self.SAMPLE_DIFF, encoding="utf-8")
        fake_hy3 = AsyncMock()
        fake_hy3.chat = AsyncMock(return_value="ok")
        with patch.object(server, "_client", return_value=fake_hy3):
            out = await server.review_code(diff_file=str(f))
        assert out == "ok"

    async def test_no_diff(self):
        out = await server.review_code()
        assert "No diff provided" in out


class TestToolRegistration:
    async def test_four_tools_registered(self):
        tools = await server.mcp.list_tools()
        names = {t.name for t in tools}
        assert names == {"web_search", "deep_research", "analyze_document", "review_code"}
        for t in tools:
            assert t.description, f"tool {t.name} missing description"
            schema = getattr(t, "input_schema", None) or getattr(t, "inputSchema", None)
            assert schema and schema.get("properties"), f"tool {t.name} missing params"
