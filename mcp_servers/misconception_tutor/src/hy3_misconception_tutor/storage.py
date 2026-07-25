"""SQLite source-of-truth store and script-specific FTS indexes."""

from __future__ import annotations

import hashlib
import re
import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Literal

from .parsers import ParsedChunk, ParsedDocument

IndexName = Literal["latin", "cjk", "bigram"]
_INDEX_TABLES: dict[IndexName, str] = {
    "latin": "chunks_fts_latin",
    "cjk": "chunks_fts_cjk",
    "bigram": "chunks_fts_bigram",
}
_CJK_SEQUENCE = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]+")


class StorageError(RuntimeError):
    """The local library could not complete a safe storage operation."""


@dataclass(frozen=True, slots=True)
class DocumentRecord:
    document_id: str
    title: str
    path: str
    course: str
    tags: tuple[str, ...]
    media_type: str
    content_hash: str
    parser_version: str
    chunk_count: int
    imported_at: str

    def to_dict(self) -> dict[str, object]:
        return {
            "document_id": self.document_id,
            "title": self.title,
            "file_name": Path(self.path).name,
            "course": self.course,
            "tags": list(self.tags),
            "media_type": self.media_type,
            "content_hash": self.content_hash,
            "parser_version": self.parser_version,
            "chunk_count": self.chunk_count,
            "imported_at": self.imported_at,
        }


@dataclass(frozen=True, slots=True)
class ImportRecord:
    document: DocumentRecord
    deduplicated: bool
    updated: bool

    def to_dict(self) -> dict[str, object]:
        return {
            **self.document.to_dict(),
            "deduplicated": self.deduplicated,
            "updated": self.updated,
        }


@dataclass(frozen=True, slots=True)
class SourceRecord:
    source_id: str
    document_id: str
    document_title: str
    path: str
    course: str
    tags: tuple[str, ...]
    ordinal: int
    text: str
    location: str
    page: int | None
    heading: str | None
    start_line: int | None
    end_line: int | None

    def to_dict(self, *, include_text: bool = True) -> dict[str, object]:
        result: dict[str, object] = {
            "source_id": self.source_id,
            "document_id": self.document_id,
            "document_title": self.document_title,
            "file_name": Path(self.path).name,
            "course": self.course,
            "tags": list(self.tags),
            "ordinal": self.ordinal,
            "location": self.location,
            "page": self.page,
            "heading": self.heading,
            "start_line": self.start_line,
            "end_line": self.end_line,
        }
        if include_text:
            result["text"] = self.text
        return result


def cjk_bigrams(text: str) -> str:
    """Pre-tokenize adjacent CJK pairs for exact two-character lookup."""

    tokens: list[str] = []
    for sequence in _CJK_SEQUENCE.findall(text):
        tokens.extend(sequence[index : index + 2] for index in range(len(sequence) - 1))
    return " ".join(tokens)


def _source_id(parsed: ParsedDocument, chunk: ParsedChunk) -> str:
    material = "\0".join(
        (
            parsed.content_hash,
            parsed.parser_version,
            str(chunk.ordinal),
            chunk.location,
            chunk.text,
        )
    )
    digest = hashlib.sha256(material.encode("utf-8")).hexdigest()
    return f"src_{digest[:24]}"


def _clean_course(course: str) -> str:
    cleaned = " ".join(course.split())
    if not cleaned:
        raise ValueError("course cannot be empty")
    if len(cleaned) > 200:
        raise ValueError("course cannot exceed 200 characters")
    return cleaned


def _clean_tags(tags: list[str] | tuple[str, ...] | None) -> tuple[str, ...]:
    cleaned: list[str] = []
    for value in tags or ():
        tag = " ".join(value.split())
        if not tag:
            continue
        if len(tag) > 100:
            raise ValueError("a tag cannot exceed 100 characters")
        if tag.casefold() not in {item.casefold() for item in cleaned}:
            cleaned.append(tag)
    if len(cleaned) > 30:
        raise ValueError("at most 30 tags are allowed")
    return tuple(cleaned)


class LibraryStore:
    """Thread-safe single-user SQLite library."""

    def __init__(self, database_path: str | Path) -> None:
        self.database_path = Path(database_path)
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._connection = sqlite3.connect(
            self.database_path,
            check_same_thread=False,
            timeout=30,
        )
        self._connection.row_factory = sqlite3.Row
        with self._lock:
            self._connection.execute("PRAGMA foreign_keys = ON")
            self._connection.execute("PRAGMA journal_mode = WAL")
            self._connection.execute("PRAGMA busy_timeout = 30000")
            self._initialize()

    def _initialize(self) -> None:
        try:
            self._connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS documents (
                    document_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    path TEXT NOT NULL,
                    course TEXT NOT NULL COLLATE NOCASE,
                    media_type TEXT NOT NULL,
                    content_hash TEXT NOT NULL UNIQUE,
                    parser_version TEXT NOT NULL,
                    chunk_count INTEGER NOT NULL,
                    imported_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS document_tags (
                    document_id TEXT NOT NULL
                        REFERENCES documents(document_id) ON DELETE CASCADE,
                    tag TEXT NOT NULL COLLATE NOCASE,
                    PRIMARY KEY (document_id, tag)
                );

                CREATE TABLE IF NOT EXISTS chunks (
                    source_id TEXT PRIMARY KEY,
                    document_id TEXT NOT NULL
                        REFERENCES documents(document_id) ON DELETE CASCADE,
                    ordinal INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    location TEXT NOT NULL,
                    page INTEGER,
                    heading TEXT,
                    start_line INTEGER,
                    end_line INTEGER,
                    UNIQUE (document_id, ordinal)
                );

                CREATE INDEX IF NOT EXISTS idx_documents_course
                    ON documents(course);
                CREATE INDEX IF NOT EXISTS idx_document_tags_tag
                    ON document_tags(tag);
                CREATE INDEX IF NOT EXISTS idx_chunks_document
                    ON chunks(document_id, ordinal);

                CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts_latin
                    USING fts5(
                        source_id UNINDEXED,
                        body,
                        tokenize='porter unicode61 remove_diacritics 2'
                    );
                CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts_cjk
                    USING fts5(
                        source_id UNINDEXED,
                        body,
                        tokenize='trigram'
                    );
                CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts_bigram
                    USING fts5(
                        source_id UNINDEXED,
                        body,
                        tokenize='unicode61'
                    );
                """
            )
        except sqlite3.Error as exc:
            raise StorageError(
                "SQLite FTS5 with porter, unicode61, and trigram tokenizers is required."
            ) from exc

    def close(self) -> None:
        with self._lock:
            self._connection.close()

    def __enter__(self) -> LibraryStore:
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def import_document(
        self,
        parsed: ParsedDocument,
        *,
        course: str,
        tags: list[str] | tuple[str, ...] | None = None,
    ) -> ImportRecord:
        normalized_course = _clean_course(course)
        normalized_tags = _clean_tags(tags)
        with self._lock:
            try:
                # Serialize the read/compare/write sequence across processes.
                # A deferred transaction would allow a second process to
                # reindex after this SELECT and before our metadata update.
                self._connection.execute("BEGIN IMMEDIATE")
                existing = self._connection.execute(
                    "SELECT * FROM documents WHERE content_hash = ?",
                    (parsed.content_hash,),
                ).fetchone()
                if existing is not None:
                    record = self._update_existing_import(
                        existing,
                        parsed=parsed,
                        course=normalized_course,
                        tags=normalized_tags,
                    )
                    self._connection.commit()
                    return record

                document_id = f"doc_{parsed.content_hash[:24]}"
                imported_at = datetime.now(timezone.utc).isoformat()
                self._connection.execute(
                    """
                    INSERT INTO documents (
                        document_id, title, path, course, media_type,
                        content_hash, parser_version, chunk_count, imported_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        document_id,
                        parsed.title,
                        str(parsed.path),
                        normalized_course,
                        parsed.media_type,
                        parsed.content_hash,
                        parsed.parser_version,
                        len(parsed.chunks),
                        imported_at,
                    ),
                )
                self._connection.executemany(
                    "INSERT INTO document_tags (document_id, tag) VALUES (?, ?)",
                    [(document_id, tag) for tag in normalized_tags],
                )
                self._insert_chunks(parsed, document_id=document_id)
                row = self._connection.execute(
                    "SELECT * FROM documents WHERE document_id = ?",
                    (document_id,),
                ).fetchone()
                assert row is not None
                record = ImportRecord(
                    document=self._document_from_row(row),
                    deduplicated=False,
                    updated=False,
                )
                self._connection.commit()
                return record
            except sqlite3.Error as exc:
                self._connection.rollback()
                raise StorageError(f"Failed to import {parsed.path.name}.") from exc
            except Exception:
                self._connection.rollback()
                raise

    def _insert_chunks(self, parsed: ParsedDocument, *, document_id: str) -> None:
        for chunk in parsed.chunks:
            source_id = _source_id(parsed, chunk)
            self._connection.execute(
                """
                INSERT INTO chunks (
                    source_id, document_id, ordinal, text, location,
                    page, heading, start_line, end_line
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    source_id,
                    document_id,
                    chunk.ordinal,
                    chunk.text,
                    chunk.location,
                    chunk.page,
                    chunk.heading,
                    chunk.start_line,
                    chunk.end_line,
                ),
            )
            self._connection.execute(
                "INSERT INTO chunks_fts_latin (source_id, body) VALUES (?, ?)",
                (source_id, chunk.text),
            )
            self._connection.execute(
                "INSERT INTO chunks_fts_cjk (source_id, body) VALUES (?, ?)",
                (source_id, chunk.text),
            )
            bigrams = cjk_bigrams(chunk.text)
            if bigrams:
                self._connection.execute(
                    "INSERT INTO chunks_fts_bigram (source_id, body) VALUES (?, ?)",
                    (source_id, bigrams),
                )

    def _update_existing_import(
        self,
        existing: sqlite3.Row,
        *,
        parsed: ParsedDocument,
        course: str,
        tags: tuple[str, ...],
    ) -> ImportRecord:
        """Keep one content copy while making the latest classification explicit."""

        current = self._document_from_row(existing)
        normalized_current_tags = tuple(sorted(value.casefold() for value in current.tags))
        normalized_new_tags = tuple(sorted(value.casefold() for value in tags))
        reindex = (
            current.parser_version != parsed.parser_version
            or current.media_type != parsed.media_type
            or current.chunk_count != len(parsed.chunks)
        )
        updated = (
            current.title != parsed.title
            or current.path != str(parsed.path)
            or current.course.casefold() != course.casefold()
            or normalized_current_tags != normalized_new_tags
            or reindex
        )
        if not updated:
            return ImportRecord(
                document=current,
                deduplicated=True,
                updated=False,
            )

        if reindex:
            source_rows = self._connection.execute(
                "SELECT source_id FROM chunks WHERE document_id = ?",
                (current.document_id,),
            ).fetchall()
            source_ids = [str(row["source_id"]) for row in source_rows]
            for table in _INDEX_TABLES.values():
                self._connection.executemany(
                    f"DELETE FROM {table} WHERE source_id = ?",
                    [(source_id,) for source_id in source_ids],
                )
            self._connection.execute(
                "DELETE FROM chunks WHERE document_id = ?",
                (current.document_id,),
            )
        self._connection.execute(
            """
            UPDATE documents
            SET title = ?, path = ?, course = ?, media_type = ?,
                parser_version = ?, chunk_count = ?
            WHERE document_id = ?
            """,
            (
                parsed.title,
                str(parsed.path),
                course,
                parsed.media_type,
                parsed.parser_version,
                len(parsed.chunks),
                current.document_id,
            ),
        )
        self._connection.execute(
            "DELETE FROM document_tags WHERE document_id = ?",
            (current.document_id,),
        )
        self._connection.executemany(
            "INSERT INTO document_tags (document_id, tag) VALUES (?, ?)",
            [(current.document_id, tag) for tag in tags],
        )
        if reindex:
            self._insert_chunks(parsed, document_id=current.document_id)

        row = self._connection.execute(
            "SELECT * FROM documents WHERE document_id = ?",
            (current.document_id,),
        ).fetchone()
        assert row is not None
        return ImportRecord(
            document=self._document_from_row(row),
            deduplicated=True,
            updated=True,
        )

    def _tags_for(self, document_id: str) -> tuple[str, ...]:
        rows = self._connection.execute(
            """
            SELECT tag FROM document_tags
            WHERE document_id = ?
            ORDER BY tag COLLATE NOCASE
            """,
            (document_id,),
        ).fetchall()
        return tuple(str(row["tag"]) for row in rows)

    def _document_from_row(self, row: sqlite3.Row) -> DocumentRecord:
        return DocumentRecord(
            document_id=str(row["document_id"]),
            title=str(row["title"]),
            path=str(row["path"]),
            course=str(row["course"]),
            tags=self._tags_for(str(row["document_id"])),
            media_type=str(row["media_type"]),
            content_hash=str(row["content_hash"]),
            parser_version=str(row["parser_version"]),
            chunk_count=int(row["chunk_count"]),
            imported_at=str(row["imported_at"]),
        )

    @staticmethod
    def _filter_sql(
        *,
        course: str | None,
        tags: list[str] | tuple[str, ...] | None,
        document_alias: str = "d",
    ) -> tuple[list[str], list[object]]:
        clauses: list[str] = []
        params: list[object] = []
        if course and course.strip():
            clauses.append(f"{document_alias}.course = ? COLLATE NOCASE")
            params.append(_clean_course(course))
        for tag in _clean_tags(tags):
            clauses.append(
                "EXISTS (SELECT 1 FROM document_tags filter_tag "
                f"WHERE filter_tag.document_id = {document_alias}.document_id "
                "AND filter_tag.tag = ? COLLATE NOCASE)"
            )
            params.append(tag)
        return clauses, params

    def list_documents(
        self,
        *,
        course: str | None = None,
        tags: list[str] | tuple[str, ...] | None = None,
        limit: int = 100,
    ) -> list[DocumentRecord]:
        if not 1 <= limit <= 200:
            raise ValueError("limit must be between 1 and 200")
        clauses, params = self._filter_sql(course=course, tags=tags)
        sql = "SELECT d.* FROM documents d"
        if clauses:
            sql += " WHERE " + " AND ".join(clauses)
        sql += " ORDER BY d.course COLLATE NOCASE, d.title COLLATE NOCASE LIMIT ?"
        params.append(limit)
        with self._lock:
            rows = self._connection.execute(sql, params).fetchall()
            return [self._document_from_row(row) for row in rows]

    def search_index(
        self,
        index: IndexName,
        match_query: str,
        *,
        course: str | None = None,
        tags: list[str] | tuple[str, ...] | None = None,
        limit: int = 20,
    ) -> list[tuple[SourceRecord, float]]:
        if index not in _INDEX_TABLES:
            raise ValueError(f"unknown index: {index}")
        if not 1 <= limit <= 100:
            raise ValueError("limit must be between 1 and 100")
        table = _INDEX_TABLES[index]
        clauses, params = self._filter_sql(course=course, tags=tags)
        clauses.insert(0, f"{table} MATCH ?")
        params.insert(0, match_query)
        params.append(limit)
        sql = f"""
            SELECT
                c.*, d.title AS document_title, d.path, d.course,
                bm25({table}) AS fts_rank
            FROM {table}
            JOIN chunks c ON c.source_id = {table}.source_id
            JOIN documents d ON d.document_id = c.document_id
            WHERE {" AND ".join(clauses)}
            ORDER BY fts_rank, d.title COLLATE NOCASE, c.ordinal, c.source_id
            LIMIT ?
        """
        with self._lock:
            try:
                rows = self._connection.execute(sql, params).fetchall()
            except sqlite3.Error as exc:
                raise StorageError("The lexical query could not be executed.") from exc
            return [(self._source_from_row(row), float(row["fts_rank"])) for row in rows]

    def resolve_sources(self, source_ids: list[str]) -> list[SourceRecord]:
        if not source_ids:
            return []
        placeholders = ",".join("?" for _ in source_ids)
        with self._lock:
            rows = self._connection.execute(
                f"""
                SELECT c.*, d.title AS document_title, d.path, d.course
                FROM chunks c
                JOIN documents d ON d.document_id = c.document_id
                WHERE c.source_id IN ({placeholders})
                """,
                source_ids,
            ).fetchall()
            by_id = {
                source.source_id: source for source in (self._source_from_row(row) for row in rows)
            }
            return [by_id[value] for value in source_ids if value in by_id]

    def _source_from_row(self, row: sqlite3.Row) -> SourceRecord:
        return SourceRecord(
            source_id=str(row["source_id"]),
            document_id=str(row["document_id"]),
            document_title=str(row["document_title"]),
            path=str(row["path"]),
            course=str(row["course"]),
            tags=self._tags_for(str(row["document_id"])),
            ordinal=int(row["ordinal"]),
            text=str(row["text"]),
            location=str(row["location"]),
            page=int(row["page"]) if row["page"] is not None else None,
            heading=str(row["heading"]) if row["heading"] is not None else None,
            start_line=(int(row["start_line"]) if row["start_line"] is not None else None),
            end_line=int(row["end_line"]) if row["end_line"] is not None else None,
        )

    def diagnostics(self) -> dict[str, Any]:
        """Return non-sensitive counts and SQLite feature information."""

        with self._lock:
            document_count = int(
                self._connection.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
            )
            chunk_count = int(self._connection.execute("SELECT COUNT(*) FROM chunks").fetchone()[0])
            compile_options = [
                str(row[0])
                for row in self._connection.execute("PRAGMA compile_options").fetchall()
                if "FTS" in str(row[0]).upper()
            ]
        return {
            "database_path": str(self.database_path),
            "sqlite_version": sqlite3.sqlite_version,
            "fts_compile_options": compile_options,
            "document_count": document_count,
            "chunk_count": chunk_count,
        }
