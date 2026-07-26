import sqlite3
from dataclasses import replace
from pathlib import Path

from hy3_misconception_tutor.parsers import ParsedChunk, ParsedDocument
from hy3_misconception_tutor.storage import LibraryStore, cjk_bigrams


def parsed_document(path: Path) -> ParsedDocument:
    return ParsedDocument(
        path=path,
        title="Lesson",
        media_type="text/plain",
        content_hash="a" * 64,
        parser_version="test",
        chunks=(
            ParsedChunk(
                ordinal=0,
                text="Hy3 has a context window. 混元支持结构化输出。",
                location="plain text, lines 1-1",
                start_line=1,
                end_line=1,
            ),
        ),
    )


def test_reimport_deduplicates_content_and_updates_classification(
    tmp_path: Path,
) -> None:
    store = LibraryStore(tmp_path / "library.sqlite3")
    parsed = parsed_document(tmp_path / "lesson.txt")

    first = store.import_document(parsed, course="Models", tags=["Hy3", "Reasoning"])
    second = store.import_document(parsed, course="Other", tags=["ignored"])

    assert first.deduplicated is False
    assert second.deduplicated is True
    assert second.updated is True
    assert first.document.document_id == second.document.document_id
    assert first.document.tags == ("Hy3", "Reasoning")
    assert second.document.course == "Other"
    assert second.document.tags == ("ignored",)
    assert store.diagnostics()["chunk_count"] == 1
    assert store.list_documents(course="models", tags=["reasoning"]) == []
    assert store.list_documents(course="other", tags=["ignored"])
    store.close()


def test_source_ids_are_server_generated_and_resolvable(tmp_path: Path) -> None:
    store = LibraryStore(tmp_path / "library.sqlite3")
    store.import_document(
        parsed_document(tmp_path / "lesson.txt"),
        course="Models",
    )

    source_id = store.search_index("latin", '"context"')[0][0].source_id
    resolved = store.resolve_sources([source_id])

    assert resolved[0].source_id == source_id
    assert source_id.startswith("src_")
    assert resolved[0].location == "plain text, lines 1-1"
    store.close()


def test_parser_version_change_rebuilds_chunks_and_indexes(tmp_path: Path) -> None:
    store = LibraryStore(tmp_path / "library.sqlite3")
    original = parsed_document(tmp_path / "lesson.txt")
    store.import_document(original, course="Models")
    old_source_id = store.search_index("latin", '"context"')[0][0].source_id
    refreshed = replace(
        original,
        parser_version="next",
        chunks=(
            replace(
                original.chunks[0],
                text="A replacement passage about evidence binding.",
            ),
        ),
    )

    imported = store.import_document(refreshed, course="Models")

    assert imported.deduplicated is True
    assert imported.updated is True
    assert store.search_index("latin", '"context"') == []
    new_source_id = store.search_index("latin", '"evidence"')[0][0].source_id
    assert new_source_id != old_source_id
    assert store.resolve_sources([old_source_id]) == []
    store.close()


def test_import_compare_and_write_hold_cross_process_lock(tmp_path: Path) -> None:
    database = tmp_path / "library.sqlite3"
    store_a = LibraryStore(database)
    store_b = LibraryStore(database)
    parsed = parsed_document(tmp_path / "lesson.txt")
    store_a.import_document(parsed, course="Models")
    store_b._connection.execute("PRAGMA busy_timeout = 0")
    original_update = store_a._update_existing_import

    def update_with_lock_probe(existing, *, parsed, course, tags):
        assert store_a._connection.in_transaction
        second_writer_locked = False
        try:
            store_b._connection.execute("BEGIN IMMEDIATE")
        except sqlite3.OperationalError as exc:
            assert "locked" in str(exc).lower()
            second_writer_locked = True
        finally:
            if store_b._connection.in_transaction:
                store_b._connection.rollback()
        assert second_writer_locked
        return original_update(
            existing,
            parsed=parsed,
            course=course,
            tags=tags,
        )

    store_a._update_existing_import = update_with_lock_probe
    imported = store_a.import_document(parsed, course="Updated")

    assert imported.document.course == "Updated"
    store_b.close()
    store_a.close()


def test_cjk_bigram_pretokenizer_handles_two_character_terms() -> None:
    tokens = cjk_bigrams("混元大模型")

    assert tokens.split() == ["混元", "元大", "大模", "模型"]
