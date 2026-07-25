"""Evaluate lexical recall against pre-labeled source IDs.

Case JSONL shape:
{"id":"zh-01","query":"混元","gold_source_ids":["src_..."],"language":"zh",
 "short_cjk":true,"course":"Hy3","tags":["reasoning"]}
"""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from hy3_misconception_tutor.retrieval import Retriever
from hy3_misconception_tutor.storage import LibraryStore


@dataclass(frozen=True, slots=True)
class EvalCase:
    case_id: str
    query: str
    gold_source_ids: frozenset[str]
    language: str
    short_cjk: bool
    course: str | None
    tags: tuple[str, ...]


def load_cases(path: Path) -> list[EvalCase]:
    cases: list[EvalCase] = []
    seen: set[str] = set()
    for line_number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            value = json.loads(raw)
            case_id = str(value["id"]).strip()
            query = str(value["query"]).strip()
            gold = frozenset(str(item) for item in value["gold_source_ids"])
        except (json.JSONDecodeError, KeyError, TypeError) as exc:
            raise ValueError(f"invalid case on line {line_number}") from exc
        if not case_id or case_id in seen:
            raise ValueError(f"case id is empty or duplicated on line {line_number}")
        if not query or not gold:
            raise ValueError(f"query and gold_source_ids are required on line {line_number}")
        seen.add(case_id)
        cases.append(
            EvalCase(
                case_id=case_id,
                query=query,
                gold_source_ids=gold,
                language=str(value.get("language", "unknown")),
                short_cjk=bool(value.get("short_cjk", False)),
                course=(
                    str(value["course"]).strip()
                    if value.get("course") is not None
                    else None
                ),
                tags=tuple(str(item) for item in value.get("tags", [])),
            )
        )
    if not cases:
        raise ValueError("the evaluation file contains no cases")
    return cases


def _rate(values: Iterable[bool]) -> float | None:
    materialized = list(values)
    return (
        round(sum(materialized) / len(materialized), 6) if materialized else None
    )


def evaluate(store: LibraryStore, cases: list[EvalCase]) -> dict[str, Any]:
    retriever = Retriever(store)
    rows: list[dict[str, Any]] = []
    for case in cases:
        results = retriever.search(
            case.query,
            course=case.course,
            tags=list(case.tags),
            limit=20,
        )
        source_ids = [item.source.source_id for item in results]
        rows.append(
            {
                "id": case.case_id,
                "language": case.language,
                "short_cjk": case.short_cjk,
                "recall_at_8": bool(case.gold_source_ids.intersection(source_ids[:8])),
                "recall_at_20": bool(case.gold_source_ids.intersection(source_ids[:20])),
                "retrieved_source_ids": source_ids,
            }
        )

    by_language: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_language[str(row["language"])].append(row)

    return {
        "case_count": len(rows),
        "recall_at_8": _rate(row["recall_at_8"] for row in rows),
        "recall_at_20": _rate(row["recall_at_20"] for row in rows),
        "by_language": {
            language: {
                "case_count": len(group),
                "recall_at_8": _rate(row["recall_at_8"] for row in group),
                "recall_at_20": _rate(row["recall_at_20"] for row in group),
            }
            for language, group in sorted(by_language.items())
        },
        "short_cjk": {
            "case_count": sum(row["short_cjk"] for row in rows),
            "recall_at_8": _rate(
                row["recall_at_8"] for row in rows if row["short_cjk"]
            ),
            "recall_at_20": _rate(
                row["recall_at_20"] for row in rows if row["short_cjk"]
            ),
        },
        "cases": rows,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--database", required=True, type=Path)
    parser.add_argument("--cases", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()

    cases = load_cases(args.cases)
    with LibraryStore(args.database) as store:
        report = evaluate(store, cases)
    rendered = json.dumps(report, ensure_ascii=False, indent=2)
    if args.output is None:
        print(rendered)
    else:
        args.output.write_text(rendered + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
