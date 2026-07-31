from pathlib import Path

from hy3_dev_mcp.features.deep_research.document_extractor import (
    DocumentExtractor,
    select_relevant_sections,
)


FIXTURE_PATH = Path(__file__).resolve().parent.parent / "fixtures" / "official_docs_page.html"


def test_extractor_removes_navigation_and_preserves_anchored_sections() -> None:
    html = FIXTURE_PATH.read_text(encoding="utf-8")

    extracted = DocumentExtractor().extract(
        html=html,
        url="https://docs.acme.example/sdk/2.4",
        verification="user_confirmed_url",
        source_kind="official_docs",
    )

    page = extracted.page
    content = "\n".join(section.text for section in page.sections)

    assert page.title == "Acme SDK Documentation v2.4.0"
    assert page.version == "2.4.0"
    assert "Home Docs Community" not in content
    assert "Copyright Acme" not in content
    assert content.count("Acme SDK version 2.4.0") == 1
    assert any(
        section.anchor == "configuration" and "configure_client" in section.text
        for section in page.sections
    )


def test_section_selection_prefers_relevant_document_content() -> None:
    html = FIXTURE_PATH.read_text(encoding="utf-8")
    page = DocumentExtractor().extract(
        html=html,
        url="https://docs.acme.example/sdk/2.4",
        verification="user_confirmed_url",
        source_kind="official_docs",
    ).page

    sections = select_relevant_sections(
        page,
        "How do I configure configure_client timeout in Acme SDK version 2.4.0?",
        max_sections=1,
    )

    assert len(sections) == 1
    assert sections[0].anchor == "configuration"
    assert "configure_client" in sections[0].text


def test_extractor_preserves_markdown_headings_and_version_without_inventing_anchor() -> None:
    markdown = """
# Acme SDK v2.4.0

## Configuration

Use `configure_client(timeout=30)`.

## Limits

Timeout must be positive.
"""

    page = DocumentExtractor().extract(
        html=markdown,
        url="https://docs.acme.example/sdk/2.4.md",
        verification="user_confirmed_url",
        source_kind="official_docs",
    ).page

    assert page.title == "Acme SDK v2.4.0"
    assert page.version == "2.4.0"
    assert any(
        section.heading == "Configuration"
        and section.anchor is None
        and "configure_client" in section.text
        for section in page.sections
    )


def test_extractor_preserves_explicit_markdown_anchor() -> None:
    page = DocumentExtractor().extract(
        html="# Guide\n\n## Configuration {#configuration}\n\nUse timeout.",
        url="https://docs.acme.example/guide.md",
        verification="user_confirmed_domain",
        source_kind="candidate",
    ).page

    assert page.sections[0].anchor == "configuration"


def test_section_selection_supports_chinese_questions_and_headings() -> None:
    html = """
    <html><body>
      <h1 id="other">其他内容</h1><p>这段文字没有目标配置。</p>
      <h1 id="timeout">超时配置</h1><p>使用 timeout 参数控制请求超时。</p>
    </body></html>
    """
    page = DocumentExtractor().extract(
        html=html,
        url="https://docs.acme.example/guide",
        verification="user_confirmed_domain",
        source_kind="candidate",
    ).page

    sections = select_relevant_sections(page, "如何设置超时配置？", max_sections=1)

    assert len(sections) == 1
    assert sections[0].anchor == "timeout"


def test_extractor_reads_updated_date_from_document_metadata() -> None:
    html = """
    <html><head>
      <meta property="article:modified_time" content="2026-07-20T12:00:00Z">
    </head><body><h1>Guide</h1><p>Content.</p></body></html>
    """
    page = DocumentExtractor().extract(
        html=html,
        url="https://docs.acme.example/guide",
        verification="user_confirmed_domain",
        source_kind="candidate",
    ).page

    assert page.updated_at == "2026-07-20"


def test_extractor_preserves_code_block_newlines_and_indentation() -> None:
    page = DocumentExtractor().extract(
        html="""
        <html><body><h1 id="example">Example</h1><pre><code>client = Client(
    timeout=30,
)
</code></pre></body></html>
        """,
        url="https://docs.acme.example/guide",
        verification="user_confirmed_domain",
        source_kind="official_docs",
    ).page

    assert page.sections[0].text == "client = Client(\n    timeout=30,\n)"


def test_extractor_recognizes_release_version_metadata() -> None:
    page = DocumentExtractor().extract(
        html="<html><title>Release 2.4.0</title><body><p>Notes.</p></body></html>",
        url="https://docs.acme.example/releases",
        verification="user_confirmed_domain",
        source_kind="release_notes",
    ).page

    assert page.version == "2.4.0"
