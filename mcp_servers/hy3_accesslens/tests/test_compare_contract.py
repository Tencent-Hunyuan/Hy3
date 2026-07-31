from pathlib import Path

from hy3_accesslens import AccessLensService, Settings


def test_user_can_compare_before_and_after_files_without_sending_code_to_hy3(
    tmp_path: Path,
) -> None:
    before = tmp_path / "before.html"
    before.write_text(
        "<html lang='en'><head><title>Home</title></head>"
        "<body><img src='hero.png'><button></button></body></html>",
        encoding="utf-8",
    )
    after = tmp_path / "after.html"
    after.write_text(
        "<html lang='en'><head><title>Home</title></head>"
        "<body><img src='hero.png' alt='Team'><button>Open</button>"
        "<div tabindex='3'>Later</div></body></html>",
        encoding="utf-8",
    )
    service = AccessLensService(Settings(allowed_roots=(tmp_path,)))

    comparison = service.compare_files(before, after)

    assert comparison.verdict == "needs_review"
    assert comparison.resolved_rules == ["button-name", "image-alt"]
    assert comparison.introduced_rules == ["positive-tabindex"]
    assert comparison.before.findings != []
    assert comparison.after.findings != []


def test_new_high_severity_finding_cannot_be_hidden_by_resolving_low_findings(
    tmp_path: Path,
) -> None:
    before = tmp_path / "before.html"
    before.write_text(
        "<html lang='en'><head><title>Media</title></head><body>"
        "<video></video><video></video></body></html>",
        encoding="utf-8",
    )
    after = tmp_path / "after.html"
    after.write_text(
        "<html lang='en'><head><title>Media</title></head>"
        "<body><button></button></body></html>",
        encoding="utf-8",
    )
    service = AccessLensService(Settings(allowed_roots=(tmp_path,)))

    comparison = service.compare_files(before, after)

    assert comparison.resolved_rules == ["video-captions"]
    assert comparison.introduced_rules == ["button-name"]
    assert comparison.verdict == "regressed"
