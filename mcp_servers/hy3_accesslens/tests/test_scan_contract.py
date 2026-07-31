from pathlib import Path

from hy3_accesslens import AccessLensService, Settings


def test_user_can_scan_a_page_and_receive_evidence_backed_findings(tmp_path: Path) -> None:
    page = tmp_path / "checkout.html"
    page.write_text(
        """
        <html>
          <head><title>Checkout</title></head>
          <body>
            <h1>Checkout</h1><h3>Payment</h3>
            <img src="card.png">
            <label>Email</label><input id="email">
            <button></button>
            <a href="/help"></a>
            <div tabindex="2">Coupon</div>
          </body>
        </html>
        """,
        encoding="utf-8",
    )

    service = AccessLensService(Settings(allowed_roots=(tmp_path,)))
    report = service.scan_file(page)

    assert report.source == "checkout.html"
    assert {finding.rule_id for finding in report.findings} == {
        "document-language",
        "form-control-label",
        "heading-order",
        "image-alt",
        "link-name",
        "button-name",
        "positive-tabindex",
    }
    assert all(finding.evidence.line >= 1 for finding in report.findings)
    assert all(finding.evidence.snippet for finding in report.findings)


def test_user_receives_structural_and_aria_findings_without_running_page_code(
    tmp_path: Path,
) -> None:
    page = tmp_path / "dashboard.tsx"
    page.write_text(
        """
        <html lang="en">
          <head></head>
          <body>
            <main id="content"><div id="content">Duplicate</div></main>
            <button aria-describedby="missing-help">Save</button>
            <iframe src="preview.html"></iframe>
            <a href="/hidden" aria-hidden="true">Hidden focus</a>
            <video src="welcome.mp4"></video>
          </body>
        </html>
        """,
        encoding="utf-8",
    )

    report = AccessLensService(Settings(allowed_roots=(tmp_path,))).scan_file(page)

    assert {finding.rule_id for finding in report.findings} == {
        "aria-reference",
        "document-title",
        "duplicate-id",
        "focusable-aria-hidden",
        "iframe-title",
        "video-captions",
    }
    caption_finding = next(
        finding for finding in report.findings if finding.rule_id == "video-captions"
    )
    assert caption_finding.manual_check is True


def test_user_receives_no_static_failures_for_a_small_accessible_page(tmp_path: Path) -> None:
    page = tmp_path / "profile.html"
    page.write_text(
        """
        <html lang="en">
          <head><title>Profile</title></head>
          <body>
            <h1>Profile</h1>
            <img src="avatar.png" alt="User avatar">
            <label for="name">Name</label><input id="name">
            <button>Save</button><a href="/help">Help</a>
            <iframe src="preview.html" title="Profile preview"></iframe>
            <video src="intro.mp4"><track kind="captions" src="intro.vtt"></video>
          </body>
        </html>
        """,
        encoding="utf-8",
    )

    report = AccessLensService(Settings(allowed_roots=(tmp_path,))).scan_file(page)

    assert report.findings == []


def test_framework_components_are_not_misclassified_as_native_controls(
    tmp_path: Path,
) -> None:
    page = tmp_path / "components.tsx"
    page.write_text(
        "<html lang='en'><head><title>Components</title></head>"
        "<body><Button /><Input /></body></html>",
        encoding="utf-8",
    )

    report = AccessLensService(Settings(allowed_roots=(tmp_path,))).scan_file(page)

    assert report.findings == []


def test_native_image_and_input_names_follow_static_html_semantics(tmp_path: Path) -> None:
    page = tmp_path / "actions.html"
    page.write_text(
        "<html lang='en'><head><title>Actions</title></head><body>"
        "<input type='submit' value='Save'>"
        "<a href='/home'><img src='home.png' alt='Home'></a>"
        "</body></html>",
        encoding="utf-8",
    )

    report = AccessLensService(Settings(allowed_roots=(tmp_path,))).scan_file(page)

    assert report.findings == []


def test_focusable_descendant_of_aria_hidden_container_is_reported(tmp_path: Path) -> None:
    page = tmp_path / "hidden.html"
    page.write_text(
        "<html lang='en'><head><title>Hidden</title></head>"
        "<body><div aria-hidden='true'><button>Continue</button></div></body></html>",
        encoding="utf-8",
    )

    report = AccessLensService(Settings(allowed_roots=(tmp_path,))).scan_file(page)

    assert [finding.rule_id for finding in report.findings] == [
        "focusable-aria-hidden"
    ]


def test_finding_output_is_bounded_and_reports_truncation(tmp_path: Path) -> None:
    page = tmp_path / "many.html"
    page.write_text(
        "<html lang='en'><head><title>Many</title></head>"
        "<body><img src='one'><img src='two'><button></button></body></html>",
        encoding="utf-8",
    )
    settings = Settings(allowed_roots=(tmp_path,), max_findings=2)

    report = AccessLensService(settings).scan_file(page)

    assert len(report.findings) == 2
    assert report.total_findings == 3
    assert report.truncated is True
