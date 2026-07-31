from pathlib import Path

import pytest

from hy3_accesslens import AccessLensService, Settings, SourceAccessError


def test_user_cannot_read_a_source_outside_allowed_roots(tmp_path: Path) -> None:
    allowed = tmp_path / "allowed"
    allowed.mkdir()
    outside = tmp_path / "outside.html"
    outside.write_text("<html lang='en'></html>", encoding="utf-8")
    service = AccessLensService(Settings(allowed_roots=(allowed,)))

    with pytest.raises(SourceAccessError, match="outside allowed roots"):
        service.scan_file(outside)


def test_user_receives_clear_errors_for_unsupported_and_oversized_files(tmp_path: Path) -> None:
    unsupported = tmp_path / "notes.txt"
    unsupported.write_text("not markup", encoding="utf-8")
    oversized = tmp_path / "large.html"
    oversized.write_text("<main>too large</main>", encoding="utf-8")
    service = AccessLensService(Settings(allowed_roots=(tmp_path,), max_file_bytes=8))

    with pytest.raises(SourceAccessError, match="Unsupported source type"):
        service.scan_file(unsupported)
    with pytest.raises(SourceAccessError, match="exceeds the 8-byte limit"):
        service.scan_file(oversized)


def test_user_cannot_follow_a_symbolic_link(tmp_path: Path) -> None:
    target = tmp_path / "target.html"
    target.write_text("<html lang='en'></html>", encoding="utf-8")
    link = tmp_path / "link.html"
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("Symbolic links are unavailable on this Windows installation")
    service = AccessLensService(Settings(allowed_roots=(tmp_path,)))

    with pytest.raises(SourceAccessError, match="Symbolic links are not allowed"):
        service.scan_file(link)
