from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

from hy3_misconception_tutor.parsers import ParsedChunk, ParsedDocument
from hy3_misconception_tutor.storage import LibraryStore

SCRIPT = Path(__file__).parents[1] / "scripts" / "run_retrieval_eval.py"
SPEC = importlib.util.spec_from_file_location("run_retrieval_eval", SCRIPT)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MODULE
SPEC.loader.exec_module(MODULE)


def test_eval_reports_language_and_short_cjk_strata(tmp_path: Path) -> None:
    store = LibraryStore(tmp_path / "library.sqlite3")
    parsed = ParsedDocument(
        path=tmp_path / "lesson.txt",
        title="Lesson",
        media_type="text/plain",
        content_hash="c" * 64,
        parser_version="test",
        chunks=(
            ParsedChunk(
                ordinal=0,
                text="混元模型支持结构化输出。",
                location="plain text, lines 1-1",
            ),
        ),
    )
    store.import_document(parsed, course="Hy3")
    source_id = store.search_index("bigram", '"混元"')[0][0].source_id
    cases_path = tmp_path / "cases.jsonl"
    cases_path.write_text(
        (
            '{"id":"zh-1","query":"混元","gold_source_ids":["'
            + source_id
            + '"],"language":"zh","short_cjk":true}\n'
        ),
        encoding="utf-8",
    )

    report = MODULE.evaluate(store, MODULE.load_cases(cases_path))

    assert report["recall_at_8"] == 1.0
    assert report["by_language"]["zh"]["recall_at_20"] == 1.0
    assert report["short_cjk"]["recall_at_8"] == 1.0
    store.close()
