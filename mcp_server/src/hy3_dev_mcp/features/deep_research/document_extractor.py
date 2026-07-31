"""HTML and Markdown extraction for official documentation pages."""

from __future__ import annotations

import re
import textwrap
from dataclasses import dataclass
from urllib.parse import urlparse

from bs4 import BeautifulSoup, Tag

from hy3_dev_mcp.features.deep_research.schemas import (
    DocumentPage,
    DocumentSection,
    SourceKind,
    SourceVerification,
)

_WHITESPACE = re.compile(r"\s+")
_VERSION_PATTERN = re.compile(
    r"\b(?:version|release|v)\s*([0-9]+(?:\.[0-9]+){0,3}(?:[-+][A-Za-z0-9.-]+)?)\b",
    re.IGNORECASE,
)
_DATE_PATTERN = re.compile(
    r"(?<!\d)(?:20\d{2}[-/.](?:0[1-9]|1[0-2])[-/.](?:0[1-9]|[12]\d|3[01]))"
)


@dataclass(frozen=True)
class ExtractedDocument:
    page: DocumentPage


class DocumentExtractor:
    """Extract readable page sections and document metadata."""

    def extract(
        self,
        html: str,
        url: str,
        verification: SourceVerification,
        source_kind: SourceKind,
    ) -> ExtractedDocument:
        """Return cleaned sections suitable for ranking and model context."""
        if not _looks_like_html(html):
            return _extract_markdown_document(
                markdown=html,
                url=url,
                verification=verification,
                source_kind=source_kind,
            )

        soup = BeautifulSoup(html, "html.parser")
        for element in soup(
            [
                "script",
                "style",
                "nav",
                "footer",
                "header",
                "aside",
                "form",
                "noscript",
                "svg",
                "canvas",
            ]
        ):
            element.decompose()

        title = _first_text(soup.title) or _first_text(soup.find("h1"))
        if not title:
            title = urlparse(url).netloc

        sections = _extract_sections(soup)
        if not sections:
            fallback = _clean_text(soup.get_text(" ", strip=True))
            if fallback:
                sections = [
                    DocumentSection(
                        heading=title,
                        anchor=None,
                        text=fallback[:20_000],
                    )
                ]

        combined_text = "\n".join(section.text for section in sections)
        version = _extract_version(title, combined_text, url)
        updated_at = _extract_updated_at(soup, combined_text)
        page = DocumentPage(
            url=url,
            title=title,
            version=version,
            updated_at=updated_at,
            sections=tuple(sections),
            verification=verification,
            source_kind=source_kind,
        )
        return ExtractedDocument(page=page)


def select_relevant_sections(
    page: DocumentPage,
    query: str,
    max_sections: int = 8,
    max_characters: int = 24_000,
) -> tuple[DocumentSection, ...]:
    """Rank sections by lexical relevance while preserving verified document text."""
    query_terms = _tokens(query)
    scored: list[tuple[int, int, DocumentSection]] = []
    for index, section in enumerate(page.sections):
        heading_terms = _tokens(section.heading)
        heading_score = sum(
            3 for term in query_terms if term in heading_terms
        )
        body_text = section.text.lower()
        body_score = sum(body_text.count(term) for term in query_terms)
        score = heading_score + body_score
        scored.append((score, -index, section))

    scored.sort(reverse=True, key=lambda item: (item[0], item[1]))
    selected: list[DocumentSection] = []
    total_characters = 0
    for score, _, section in scored:
        if query_terms and score == 0:
            break
        if len(selected) >= max_sections:
            break
        remaining = max_characters - total_characters
        if remaining <= 0:
            break
        text = section.text[:remaining]
        if not text:
            continue
        selected.append(
            DocumentSection(
                heading=section.heading,
                anchor=section.anchor,
                text=text,
            )
        )
        total_characters += len(text)

    return tuple(selected)


def _extract_sections(soup: BeautifulSoup) -> list[DocumentSection]:
    sections: list[DocumentSection] = []
    current_heading = "Document content"
    current_anchor: str | None = None
    current_blocks: list[str] = []
    seen_blocks: set[str] = set()

    def flush() -> None:
        nonlocal current_blocks
        text = "\n".join(current_blocks).strip()
        if text:
            sections.append(
                DocumentSection(
                    heading=current_heading,
                    anchor=current_anchor,
                    text=text,
                )
            )
        current_blocks = []

    for element in soup.find_all(["h1", "h2", "h3", "p", "li", "pre", "code"]):
        if not isinstance(element, Tag):
            continue
        if element.name == "code" and element.find_parent("pre"):
            continue
        text = _element_text(element)
        if not text:
            continue
        if element.name in {"h1", "h2", "h3"}:
            flush()
            current_heading = text
            current_anchor = element.get("id")
            continue
        if text in seen_blocks:
            continue
        seen_blocks.add(text)
        current_blocks.append(text)

    flush()
    return sections


def _first_text(element: Tag | None) -> str | None:
    if not element:
        return None
    text = _clean_text(element.get_text(" ", strip=True))
    return text or None


def _clean_text(value: str) -> str:
    return _WHITESPACE.sub(" ", value).strip()


def _element_text(element: Tag) -> str:
    if element.name == "pre":
        # Keep code examples as code. BeautifulSoup's strip=True removes the
        # leading whitespace that often carries meaningful indentation.
        raw = element.get_text("", strip=False)
        lines = raw.replace("\r\n", "\n").replace("\r", "\n").split("\n")
        while lines and not lines[0].strip():
            lines.pop(0)
        while lines and not lines[-1].strip():
            lines.pop()
        return textwrap.dedent("\n".join(lines))
    return _clean_text(element.get_text(" ", strip=True))


def _extract_version(title: str, content: str, url: str) -> str | None:
    for value in (title, url, content[:4_000]):
        match = _VERSION_PATTERN.search(value)
        if match:
            return match.group(1)
    return None


def _extract_updated_at(soup: BeautifulSoup, content: str) -> str | None:
    for selector, attribute in (
        ("meta[property='article:modified_time']", "content"),
        ("meta[name='last-modified']", "content"),
        ("meta[name='updated']", "content"),
        ("meta[name='date']", "content"),
        ("time[datetime]", "datetime"),
    ):
        element = soup.select_one(selector)
        value = element.get(attribute) if element else None
        if value:
            match = _DATE_PATTERN.search(value)
            if match:
                return match.group(0)
    return _extract_date(content)


def _extract_date(content: str) -> str | None:
    match = _DATE_PATTERN.search(content[:6_000])
    return match.group(0) if match else None


def _tokens(text: str) -> set[str]:
    latin_tokens = {
        token.lower()
        for token in re.findall(r"[A-Za-z0-9_./:-]{2,}", text)
    }
    chinese_tokens: set[str] = set()
    for sequence in re.findall(r"[\u4e00-\u9fff]{2,}", text):
        chinese_tokens.add(sequence)
        chinese_tokens.update(
            sequence[index : index + 2]
            for index in range(len(sequence) - 1)
        )
    return latin_tokens | chinese_tokens


def _looks_like_html(content: str) -> bool:
    return bool(re.search(r"<\s*(?:html|head|body|main|article|h[1-6]|p)\b", content, re.I))


def _extract_markdown_document(
    markdown: str,
    url: str,
    verification: SourceVerification,
    source_kind: SourceKind,
) -> ExtractedDocument:
    lines = markdown.splitlines()
    title = urlparse(url).netloc
    current_heading = title
    current_anchor: str | None = None
    current_lines: list[str] = []
    sections: list[DocumentSection] = []

    def flush() -> None:
        nonlocal current_lines
        text = "\n".join(current_lines).strip()
        if text:
            sections.append(
                DocumentSection(
                    heading=current_heading,
                    anchor=current_anchor,
                    text=text,
                )
            )
        current_lines = []

    for line in lines:
        heading_match = re.match(r"^(#{1,3})\s+(.+?)\s*$", line)
        if heading_match:
            flush()
            current_heading, current_anchor = _markdown_heading(
                heading_match.group(2)
            )
            if heading_match.group(1) == "#" and current_heading:
                title = current_heading
            continue
        if line.strip():
            current_lines.append(line)
    flush()

    combined_text = "\n".join(section.text for section in sections)
    if not sections and _clean_text(markdown):
        sections = [
            DocumentSection(
                heading=title,
                anchor=None,
                text=_clean_text(markdown)[:20_000],
            )
        ]
        combined_text = sections[0].text

    page = DocumentPage(
        url=url,
        title=title,
        version=_extract_version(title, combined_text, url),
        updated_at=_extract_date(combined_text),
        sections=tuple(sections),
        verification=verification,
        source_kind=source_kind,
    )
    return ExtractedDocument(page=page)


def _markdown_heading(value: str) -> tuple[str, str | None]:
    match = re.match(r"^(.*?)(?:\s+\{#([A-Za-z0-9_.:-]+)\})?$", value.strip())
    if not match:
        return _clean_text(value), None
    return _clean_text(match.group(1)), match.group(2)
