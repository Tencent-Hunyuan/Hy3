import json
import sqlite3

import pytest

from hy3_mcp.datasources import _decode_bing_url, query_sqlite, web_fetch, web_search


class TestWebSearch:
    async def test_rejects_empty_query(self):
        with pytest.raises(ValueError, match="query must not be empty"):
            await web_search("  ")

    async def test_rejects_out_of_range_max_results(self):
        with pytest.raises(ValueError, match="max_results"):
            await web_search("test", max_results=0)
        with pytest.raises(ValueError, match="max_results"):
            await web_search("test", max_results=21)

    def test_decodes_bing_redirect_url(self):
        redirect = "https://www.bing.com/ck/a?u=a1aHR0cHM6Ly9leGFtcGxlLmNvbS9wYWdl"
        assert _decode_bing_url(redirect) == "https://example.com/page"


class TestWebFetch:
    async def test_rejects_non_http_url(self):
        with pytest.raises(ValueError, match="http:// or https://"):
            await web_fetch("ftp://example.com")

    async def test_rejects_out_of_range_max_chars(self):
        with pytest.raises(ValueError, match="max_chars"):
            await web_fetch("https://example.com", max_chars=0)
        with pytest.raises(ValueError, match="max_chars"):
            await web_fetch("https://example.com", max_chars=100_001)

    async def test_rejects_loopback_url(self):
        with pytest.raises(ValueError, match="non-public"):
            await web_fetch("http://127.0.0.1/private")


class TestQuerySQLite:
    def test_rejects_empty_sql(self):
        with pytest.raises(ValueError, match="query must not be empty"):
            query_sqlite("test.db", "   ")

    def test_rejects_write_operations(self):
        for forbidden in ["INSERT INTO t VALUES(1)", "DELETE FROM t", "DROP TABLE t",
                          "CREATE TABLE t(x)", "ALTER TABLE t ADD y", "UPDATE t SET x=1"]:
            with pytest.raises(ValueError, match="allowed"):
                query_sqlite("test.db", forbidden)

    def test_allows_select_and_with(self, tmp_path):
        db = tmp_path / "test.db"
        conn = sqlite3.connect(str(db))
        conn.execute("CREATE TABLE items (id INTEGER PRIMARY KEY, name TEXT)")
        conn.execute("INSERT INTO items VALUES (1, 'apple'), (2, 'banana')")
        conn.commit()
        conn.close()

        result = json.loads(query_sqlite(str(db), "SELECT * FROM items"))
        assert result["columns"] == ["id", "name"]
        assert result["rows"] == [[1, "apple"], [2, "banana"]]
        assert result["row_count"] == 2
        assert result["truncated"] is False

        commented = json.loads(query_sqlite(str(db), "-- safe query\nSELECT name FROM items"))
        assert commented["rows"] == [["apple"], ["banana"]]

    def test_rejects_missing_file(self):
        with pytest.raises(FileNotFoundError, match="Database file not found"):
            query_sqlite("nonexistent.db", "SELECT 1")

    def test_truncated_flag(self, tmp_path):
        db = tmp_path / "t.db"
        conn = sqlite3.connect(str(db))
        conn.execute("CREATE TABLE nums (n)")
        conn.executemany("INSERT INTO nums VALUES (?)", [(i,) for i in range(10)])
        conn.commit()
        conn.close()

        result = json.loads(query_sqlite(str(db), "SELECT * FROM nums", max_rows=5))
        assert result["truncated"] is True
        assert result["row_count"] == 5

    def test_out_of_range_max_rows(self):
        with pytest.raises(ValueError, match="max_rows"):
            query_sqlite("test.db", "SELECT 1", max_rows=0)
        with pytest.raises(ValueError, match="max_rows"):
            query_sqlite("test.db", "SELECT 1", max_rows=2001)

    def test_rejects_pragma_and_attach(self, tmp_path):
        db = tmp_path / "test.db"
        sqlite3.connect(str(db)).close()
        with pytest.raises(ValueError, match="Only read-only"):
            query_sqlite(str(db), "PRAGMA table_info(items)")
        with pytest.raises(ValueError, match="Only read-only"):
            query_sqlite(str(db), "ATTACH DATABASE 'other.db' AS other")
