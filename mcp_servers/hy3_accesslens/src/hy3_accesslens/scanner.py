import re

from bs4 import BeautifulSoup, NavigableString, Tag

from .models import Evidence, Finding, ScanReport

WCAG_BY_RULE = {
    "aria-reference": ["1.3.1", "4.1.2"],
    "button-name": ["4.1.2"],
    "document-language": ["3.1.1"],
    "document-title": ["2.4.2"],
    "duplicate-id": ["4.1.2"],
    "focusable-aria-hidden": ["4.1.2"],
    "form-control-label": ["1.3.1", "3.3.2"],
    "heading-order": ["1.3.1", "2.4.6"],
    "iframe-title": ["2.4.1", "4.1.2"],
    "image-alt": ["1.1.1"],
    "link-name": ["2.4.4", "4.1.2"],
    "positive-tabindex": ["2.4.3"],
    "video-captions": ["1.2.2"],
}

FRAMEWORK_COMPONENT = re.compile(r"(<\s*/?\s*)([A-Z][A-Za-z0-9_.:$-]*)")


def _neutralize_framework_components(markup: str) -> str:
    """Keep component children while preventing native-element false positives."""

    return FRAMEWORK_COMPONENT.sub(r"\1accesslens-component", markup)


def _evidence(tag: Tag) -> Evidence:
    snippet = " ".join(str(tag).split())
    return Evidence(line=max(1, tag.sourceline or 1), snippet=snippet[:500])


def _finding(
    rule_id: str,
    severity: str,
    message: str,
    tag: Tag,
    *,
    manual_check: bool = False,
) -> Finding:
    return Finding(
        rule_id=rule_id,
        severity=severity,
        message=message,
        evidence=_evidence(tag),
        manual_check=manual_check,
    )


def _has_accessible_name(tag: Tag) -> bool:
    if tag.get("aria-label") or tag.get("aria-labelledby") or tag.get("title"):
        return True
    visible_strings = []
    for value in tag.descendants:
        if not isinstance(value, NavigableString) or not value.strip():
            continue
        parent = value.parent
        if isinstance(parent, Tag) and any(
            ancestor.get("aria-hidden") == "true"
            for ancestor in (parent, *parent.parents)
            if isinstance(ancestor, Tag) and ancestor is not tag
        ):
            continue
        visible_strings.append(value.strip())
    if " ".join(visible_strings).strip():
        return True
    if any(str(image.get("alt", "")).strip() for image in tag.find_all("img")):
        return True
    if tag.name == "input":
        input_type = str(tag.get("type", "text")).lower()
        if input_type in {"submit", "reset"}:
            return True
        if input_type in {"button", "image"}:
            return bool(tag.get("value") or tag.get("alt"))
    return False


def _has_label(control: Tag, soup: BeautifulSoup) -> bool:
    if control.get("aria-label") or control.get("aria-labelledby"):
        return True
    if control.find_parent("label") is not None:
        return True
    control_id = control.get("id")
    if not control_id:
        return False
    return soup.find(
        "label", attrs={"for": control_id}
    ) is not None or soup.find("label", attrs={"htmlfor": control_id}) is not None


def _is_focusable(element: Tag) -> bool:
    native_focusable = {"button", "input", "select", "textarea"}
    tabindex = element.get("tabindex")
    return bool(
        element.name in native_focusable
        or (element.name == "a" and element.get("href"))
        or (
            tabindex is not None
            and str(tabindex).lstrip("-").isdigit()
            and int(tabindex) >= 0
        )
    )


def _inside_aria_hidden(element: Tag) -> bool:
    return any(
        str(ancestor.get("aria-hidden", "")).lower() == "true"
        for ancestor in (element, *element.parents)
        if isinstance(ancestor, Tag)
    )


def scan_markup(markup: str, source: str, *, max_findings: int = 200) -> ScanReport:
    """Run deterministic, evidence-carrying checks against static markup."""

    soup = BeautifulSoup(_neutralize_framework_components(markup), "html.parser")
    findings: list[Finding] = []

    html = soup.find("html")
    if html is not None and not html.get("lang"):
        findings.append(
            _finding(
                "document-language",
                "medium",
                "The document does not declare its primary language.",
                html,
            )
        )

    if html is not None:
        title = soup.find("title")
        if title is None or not title.get_text(strip=True):
            findings.append(
                _finding(
                    "document-title",
                    "medium",
                    "The document has no non-empty title element.",
                    soup.find("head") or html,
                )
            )

    seen_ids: set[str] = set()
    for element in soup.find_all(attrs={"id": True}):
        element_id = str(element.get("id", "")).strip()
        if element_id and element_id in seen_ids:
            findings.append(
                _finding(
                    "duplicate-id",
                    "high",
                    f"The id '{element_id}' is used more than once.",
                    element,
                )
            )
        seen_ids.add(element_id)

    available_ids = {
        str(element.get("id")) for element in soup.find_all(attrs={"id": True})
    }
    for element in soup.find_all(True):
        for attribute in ("aria-labelledby", "aria-describedby"):
            references = str(element.get(attribute, "")).split()
            missing = [reference for reference in references if reference not in available_ids]
            if missing:
                findings.append(
                    _finding(
                        "aria-reference",
                        "high",
                        f"{attribute} references missing id(s): {', '.join(missing)}.",
                        element,
                    )
                )

    for frame in soup.find_all("iframe"):
        if not str(frame.get("title", "")).strip():
            findings.append(
                _finding("iframe-title", "high", "Iframe has no accessible title.", frame)
            )

    for element in soup.find_all(True):
        if _inside_aria_hidden(element) and _is_focusable(element):
            findings.append(
                _finding(
                    "focusable-aria-hidden",
                    "high",
                    "Focusable element is hidden from assistive technology.",
                    element,
                )
            )

    for video in soup.find_all("video"):
        captions = video.find("track", attrs={"kind": lambda value: value == "captions"})
        if captions is None:
            findings.append(
                _finding(
                    "video-captions",
                    "low",
                    "Video has no static captions track; confirm whether spoken audio is present.",
                    video,
                    manual_check=True,
                )
            )

    for image in soup.find_all("img"):
        if _inside_aria_hidden(image):
            continue
        if not image.has_attr("alt"):
            findings.append(
                _finding("image-alt", "high", "Image is missing an alt attribute.", image)
            )

    for control in soup.find_all(["input", "select", "textarea"]):
        if _inside_aria_hidden(control):
            continue
        if control.name == "input":
            input_type = str(control.get("type", "text")).lower()
            if input_type == "hidden":
                continue
            if input_type in {"button", "submit", "reset", "image"}:
                if not _has_accessible_name(control):
                    findings.append(
                        _finding(
                            "button-name",
                            "high",
                            "Input button has no accessible name.",
                            control,
                        )
                    )
                continue
        if not _has_label(control, soup):
            findings.append(
                _finding(
                    "form-control-label",
                    "high",
                    "Form control has no programmatically associated label.",
                    control,
                )
            )

    for button in soup.find_all("button"):
        if _inside_aria_hidden(button):
            continue
        if not _has_accessible_name(button):
            findings.append(
                _finding("button-name", "high", "Button has no accessible name.", button)
            )

    for link in soup.find_all("a"):
        if _inside_aria_hidden(link):
            continue
        if link.get("href") and not _has_accessible_name(link):
            findings.append(
                _finding("link-name", "high", "Link has no accessible name.", link)
            )

    previous_level: int | None = None
    for heading in soup.find_all([f"h{level}" for level in range(1, 7)]):
        level = int(heading.name[1])
        if previous_level is not None and level > previous_level + 1:
            findings.append(
                _finding(
                    "heading-order",
                    "medium",
                    f"Heading level jumps from h{previous_level} to h{level}.",
                    heading,
                )
            )
        previous_level = level

    for element in soup.find_all(attrs={"tabindex": True}):
        try:
            tabindex = int(element["tabindex"])
        except (TypeError, ValueError):
            continue
        if tabindex > 0:
            findings.append(
                _finding(
                    "positive-tabindex",
                    "medium",
                    "Positive tabindex overrides the natural keyboard focus order.",
                    element,
                )
            )

    occurrences: dict[str, int] = {}
    for finding in findings:
        occurrences[finding.rule_id] = occurrences.get(finding.rule_id, 0) + 1
        finding.finding_id = (
            f"{finding.rule_id}:{finding.evidence.line}:{occurrences[finding.rule_id]}"
        )
        finding.wcag = WCAG_BY_RULE.get(finding.rule_id, [])

    total_findings = len(findings)
    return ScanReport(
        source=source,
        findings=findings[:max_findings],
        scanned_elements=len(soup.find_all(True)),
        total_findings=total_findings,
        truncated=total_findings > max_findings,
    )
