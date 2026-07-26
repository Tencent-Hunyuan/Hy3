from pathlib import Path

import pytest

from hy3_misconception_tutor.security import (
    MaterialSecurityError,
    resolve_material_paths,
    validate_material_file,
)


def test_file_inside_allowed_root_is_accepted(tmp_path: Path) -> None:
    root = tmp_path / "materials"
    root.mkdir()
    document = root / "notes.md"
    document.write_text("# Notes", encoding="utf-8")

    assert validate_material_file(document, allowed_roots=[root]) == document.resolve()


def test_outside_file_is_rejected(tmp_path: Path) -> None:
    root = tmp_path / "materials"
    root.mkdir()
    outside = tmp_path / "outside.txt"
    outside.write_text("secret", encoding="utf-8")

    with pytest.raises(MaterialSecurityError, match="outside HY3_ALLOWED_ROOTS"):
        validate_material_file(outside, allowed_roots=[root])


def test_directory_expansion_is_sorted_bounded_and_filtered(tmp_path: Path) -> None:
    root = tmp_path / "materials"
    root.mkdir()
    (root / "b.txt").write_text("b", encoding="utf-8")
    (root / "a.md").write_text("a", encoding="utf-8")
    (root / "ignored.csv").write_text("x", encoding="utf-8")

    paths = resolve_material_paths([root], allowed_roots=[root])

    assert [path.name for path in paths] == ["a.md", "b.txt"]


def test_file_size_limit_is_enforced(tmp_path: Path) -> None:
    root = tmp_path / "materials"
    root.mkdir()
    document = root / "large.txt"
    document.write_text("12345", encoding="utf-8")

    with pytest.raises(MaterialSecurityError, match="exceeds"):
        validate_material_file(
            document,
            allowed_roots=[root],
            max_file_bytes=4,
        )


def test_empty_allowlist_fails_closed(tmp_path: Path) -> None:
    document = tmp_path / "notes.txt"
    document.write_text("notes", encoding="utf-8")

    with pytest.raises(MaterialSecurityError, match="HY3_ALLOWED_ROOTS"):
        validate_material_file(document, allowed_roots=[])


def test_directory_walk_stops_at_file_limit(tmp_path: Path) -> None:
    root = tmp_path / "materials"
    root.mkdir()
    for index in range(3):
        (root / f"{index}.txt").write_text("x", encoding="utf-8")

    with pytest.raises(MaterialSecurityError, match="file limit"):
        resolve_material_paths([root], allowed_roots=[root], max_files=2)


def test_batch_byte_limit_is_enforced(tmp_path: Path) -> None:
    root = tmp_path / "materials"
    root.mkdir()
    for index in range(2):
        (root / f"{index}.txt").write_text("12345", encoding="utf-8")

    with pytest.raises(MaterialSecurityError, match="batch limit"):
        resolve_material_paths(
            [root],
            allowed_roots=[root],
            max_batch_bytes=9,
        )


def test_directory_scan_entry_limit_is_enforced(tmp_path: Path) -> None:
    root = tmp_path / "materials"
    root.mkdir()
    for index in range(3):
        (root / f"{index}.csv").write_text("ignored", encoding="utf-8")

    with pytest.raises(MaterialSecurityError, match="entry limit"):
        resolve_material_paths(
            [root],
            allowed_roots=[root],
            max_scan_entries=2,
        )
