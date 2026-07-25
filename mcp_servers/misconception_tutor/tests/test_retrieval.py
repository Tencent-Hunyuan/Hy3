from pathlib import Path

from hy3_misconception_tutor.parsers import ParsedChunk, ParsedDocument
from hy3_misconception_tutor.retrieval import Retriever
from hy3_misconception_tutor.storage import LibraryStore


def build_store(tmp_path: Path) -> LibraryStore:
    parsed = ParsedDocument(
        path=tmp_path / "lesson.txt",
        title="Hy3 Notes",
        media_type="text/plain",
        content_hash="b" * 64,
        parser_version="test",
        chunks=(
            ParsedChunk(
                ordinal=0,
                text=(
                    "The Hy3 model context window and hosted input limit are different. "
                    "混元大模型支持保留式深度思考与结构化输出。"
                ),
                location="plain text, lines 1-1",
                start_line=1,
                end_line=1,
            ),
        ),
    )
    store = LibraryStore(tmp_path / "library.sqlite3")
    store.import_document(parsed, course="Hy3", tags=["reasoning"])
    return store


def test_latin_query_uses_latin_index(tmp_path: Path) -> None:
    store = build_store(tmp_path)
    result = Retriever(store).search("context limits", course="hy3")

    assert result
    assert "latin" in result[0].routes
    store.close()


def test_long_cjk_query_uses_trigram_index(tmp_path: Path) -> None:
    store = build_store(tmp_path)
    result = Retriever(store).search("结构化输出")

    assert result
    assert "cjk" in result[0].routes
    store.close()


def test_two_character_cjk_query_uses_bigram_fallback(tmp_path: Path) -> None:
    store = build_store(tmp_path)
    result = Retriever(store).search("混元")

    assert result
    assert result[0].routes == ("bigram",)
    store.close()


def test_natural_language_cjk_query_uses_overlapping_trigrams(tmp_path: Path) -> None:
    store = build_store(tmp_path)
    result = Retriever(store).search("请解释混元为什么支持结构化输出")

    assert result
    assert "cjk" in result[0].routes
    store.close()


def test_tag_filter_is_enforced(tmp_path: Path) -> None:
    store = build_store(tmp_path)
    retriever = Retriever(store)

    assert retriever.search("context", tags=["reasoning"])
    assert retriever.search("context", tags=["unrelated"]) == []
    store.close()


def test_mixed_script_query_routes_latin_and_cjk_terms(tmp_path: Path) -> None:
    store = build_store(tmp_path)

    result = Retriever(store).search("Hy3混元")

    assert result
    assert set(result[0].routes) == {"latin", "bigram"}
    store.close()


def test_long_cjk_query_keeps_tail_terms(tmp_path: Path) -> None:
    store = build_store(tmp_path)
    query = "请先忽略前面这一段很长很长的学习问题然后重点解释结构化输出"

    result = Retriever(store).search(query)

    assert result
    assert "cjk" in result[0].routes
    store.close()


def test_adjacent_chunks_are_suppressed_for_evidence_diversity(
    tmp_path: Path,
) -> None:
    parsed = ParsedDocument(
        path=tmp_path / "adjacent.txt",
        title="Adjacent",
        media_type="text/plain",
        content_hash="d" * 64,
        parser_version="test",
        chunks=tuple(
            ParsedChunk(
                ordinal=ordinal,
                text=f"gradient evidence passage {ordinal}",
                location=f"line {ordinal + 1}",
            )
            for ordinal in range(3)
        ),
    )
    store = LibraryStore(tmp_path / "adjacent.sqlite3")
    store.import_document(parsed, course="ML")

    results = Retriever(store).search("gradient", limit=3)

    assert [result.source.ordinal for result in results] == [0, 2]
    store.close()
