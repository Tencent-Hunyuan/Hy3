import json

import pytest

from hy3_mcp.content import (
    collect_directory,
    read_structured_data,
    read_text_file,
    search_directory,
)


def test_read_text_file_truncates(tmp_path):
    source = tmp_path / "sample.txt"
    source.write_text("abcdefghij", encoding="utf-8")
    result = read_text_file(str(source), 5)
    assert result.startswith("abcde")
    assert "truncated" in result


def test_collect_and_search_directory(tmp_path):
    (tmp_path / "one.md").write_text("Hy3 supports MCP tools.", encoding="utf-8")
    (tmp_path / "two.md").write_text("Unrelated content.", encoding="utf-8")
    context = collect_directory(str(tmp_path))
    assert "one.md" in context
    result = search_directory(str(tmp_path), "Hy3 MCP")
    assert "one.md:1" in result


def test_read_csv_and_json(tmp_path):
    csv_path = tmp_path / "data.csv"
    csv_path.write_text("name,value\na,1\nb,2\n", encoding="utf-8")
    assert json.loads(read_structured_data(str(csv_path)))["rows"][1] == ["a", "1"]

    json_path = tmp_path / "data.json"
    json_path.write_text('[{"value": 1}, {"value": 2}]', encoding="utf-8")
    assert len(json.loads(read_structured_data(str(json_path), 1))["data"]) == 1


def test_structured_data_rejects_other_formats(tmp_path):
    source = tmp_path / "data.txt"
    source.write_text("x", encoding="utf-8")
    with pytest.raises(ValueError, match=r"\.csv"):
        read_structured_data(str(source))
