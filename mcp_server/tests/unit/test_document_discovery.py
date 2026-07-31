import pytest

from hy3_dev_mcp.features.deep_research.document_discovery import (
    DiscoveryError,
    OfficialDocumentDiscovery,
)
from hy3_dev_mcp.features.deep_research.research_plan import build_research_plan
from hy3_dev_mcp.features.deep_research.schemas import (
    ResearchInputError,
    ResearchRequest,
)


class FakeMessage:
    def __init__(
        self,
        search_results: list[dict[str, object]] | object | None,
        content: str = "",
    ) -> None:
        self.search_results = search_results
        self.content = content


class FakeChoice:
    def __init__(self, message: object) -> None:
        self.message = message


class FakeResponse:
    def __init__(self, message: object) -> None:
        self.choices = [FakeChoice(message)]


class FakeCompletions:
    def __init__(
        self,
        search_results: list[dict[str, object]] | object | None,
        content: str = "",
    ) -> None:
        self.search_results = search_results
        self.content = content
        self.calls: list[dict[str, object]] = []

    def create(self, **kwargs: object) -> FakeResponse:
        self.calls.append(kwargs)
        return FakeResponse(FakeMessage(self.search_results, self.content))


class FakeChat:
    def __init__(self, completions: FakeCompletions) -> None:
        self.completions = completions


class FakeHy3Client:
    def __init__(
        self,
        search_results: list[dict[str, object]] | object | None,
        content: str = "",
    ) -> None:
        self.completions = FakeCompletions(search_results, content)
        self.chat = FakeChat(self.completions)


def _discovery(
    search_results: list[dict[str, object]] | object | None,
    content: str = "",
) -> tuple[OfficialDocumentDiscovery, FakeHy3Client]:
    client = FakeHy3Client(search_results, content)
    return (
        OfficialDocumentDiscovery(
            api_key=None,
            base_url=None,
            model="hy3",
            client=client,
        ),
        client,
    )


def test_user_provided_document_url_is_used_without_hy3_search() -> None:
    discovery, client = _discovery(
        [{"url": "https://docs.acme.example/unused", "name": "Unused"}]
    )

    candidates = discovery.discover(
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
            official_docs_url="https://docs.acme.example/sdk",
        )
    )

    assert client.completions.calls == []
    assert [candidate.url for candidate in candidates] == [
        "https://docs.acme.example/sdk",
    ]
    assert candidates[0].verification == "user_confirmed_url"


def test_primary_stage_does_not_search_when_user_confirms_a_document_url() -> None:
    discovery, client = _discovery(
        [{"url": "https://docs.acme.example/releases", "name": "Releases"}]
    )

    request = ResearchRequest(
        question="How does the current stable release differ?",
        technology="Acme SDK",
        official_docs_url="https://docs.acme.example/sdk",
    )
    candidates = discovery.discover_primary(request, build_research_plan(request))

    assert client.completions.calls == []
    assert [candidate.url for candidate in candidates] == [
        "https://docs.acme.example/sdk",
    ]
    assert candidates[0].verification == "user_confirmed_url"


def test_hy3_search_is_enabled_for_primary_discovery_without_url() -> None:
    discovery, client = _discovery(
        [
            {
                "url": "https://docs.acme.example/api/timeout",
                "name": "Timeout API reference",
            }
        ]
    )

    candidates = discovery.discover(
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
        )
    )

    call = client.completions.calls[0]
    assert call["model"] == "hy3"
    assert call["extra_body"] == {
        "web_search_options": {
            "enable": True,
            "search_source": "lite",
        }
    }
    assert candidates[0].url == "https://docs.acme.example/api/timeout"
    assert candidates[0].verification == "auto_discovered"
    assert candidates[0].source_kind == "api_reference"


def test_hy3_search_uses_the_configured_search_model() -> None:
    discovery, client = _discovery(
        [
            {
                "url": "https://docs.acme.example/api/timeout",
                "name": "Timeout API reference",
            }
        ]
    )
    discovery._model = "hy3-preview"

    discovery.discover(
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
        )
    )

    assert client.completions.calls[0]["model"] == "hy3-preview"


def test_supplemental_stage_searches_confirmed_domain_for_release_evidence() -> None:
    discovery, client = _discovery(
        [
            {
                "url": "https://docs.acme.example/releases",
                "name": "Release notes",
            },
            {
                "url": "https://third-party.example/acme",
                "name": "Mirror",
            },
        ]
    )

    request = ResearchRequest(
        question="What changed in the latest release?",
        technology="Acme SDK",
        official_docs_url="https://docs.acme.example/sdk",
        official_domain="acme.example",
    )
    candidates = discovery.discover_supplemental(
        request,
        build_research_plan(request),
    )

    prompt = client.completions.calls[0]["messages"][1]["content"]
    assert "acme.example" in prompt
    assert [candidate.url for candidate in candidates] == [
        "https://docs.acme.example/releases"
    ]
    assert candidates[0].verification == "user_confirmed_domain"


def test_mismatched_official_url_and_domain_is_rejected() -> None:
    with pytest.raises(ResearchInputError):
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
            official_docs_url="https://docs.acme.example/sdk",
            official_domain="other.example",
        )


@pytest.mark.parametrize(
    ("field_name", "kwargs"),
    [
        (
            "official_docs_url",
            {"official_docs_url": "https://person:secret@docs.example/sdk"},
        ),
        (
            "trusted_supplement_urls",
            {
                "trusted_supplement_urls": (
                    "https://person:secret@docs.example/announcement",
                )
            },
        ),
    ],
)
def test_document_urls_with_embedded_credentials_are_rejected(
    field_name: str,
    kwargs: dict[str, object],
) -> None:
    with pytest.raises(ResearchInputError, match=field_name):
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
            **kwargs,
        )


@pytest.mark.parametrize("official_domain", ["https://", "not a domain"])
def test_invalid_official_domain_is_rejected(official_domain: str) -> None:
    with pytest.raises(ResearchInputError, match="official_domain"):
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
            official_domain=official_domain,
        )


def test_search_rejects_invalid_provider_response() -> None:
    discovery, _client = _discovery({"results": []})

    with pytest.raises(DiscoveryError, match="invalid structured search results"):
        discovery.discover(
            ResearchRequest(
                question="What changed in the latest release?",
                technology="Acme SDK",
                official_domain="acme.example",
            )
        )


def test_hy3_search_without_results_returns_no_candidates() -> None:
    discovery, _client = _discovery([])

    with pytest.raises(DiscoveryError, match="no usable candidates"):
        discovery.discover(
            ResearchRequest(
                question="What changed in the latest release?",
                technology="Acme SDK",
            )
        )


def test_hy3_search_results_are_marked_auto_discovered() -> None:
    discovery, _client = _discovery(
        [
            {
                "url": "https://community.example/acme-sdk/release-notes",
                "name": "Acme SDK release notes",
            }
        ]
    )

    candidates = discovery.discover(
        ResearchRequest(
            question="What changed in the latest release?",
            technology="Acme SDK",
        )
    )

    assert len(candidates) == 1
    assert candidates[0].verification == "auto_discovered"
    assert candidates[0].source_kind == "release_notes"


def test_hy3_text_response_urls_become_candidates_but_not_evidence() -> None:
    discovery, _client = _discovery(
        None,
        content=(
            "Official URL: https://docs.python.org/3/library/pathlib.html "
            "and mirror https://mirror.example/pathlib"
        ),
    )

    candidates = discovery.discover(
        ResearchRequest(
            question="Where is the Python pathlib documentation?",
            technology="Python pathlib",
            official_domain="docs.python.org",
        )
    )

    assert [candidate.url for candidate in candidates] == [
        "https://docs.python.org/3/library/pathlib.html"
    ]
    assert candidates[0].verification == "user_confirmed_domain"


def test_empty_structured_results_fall_back_to_content_urls() -> None:
    discovery, _client = _discovery(
        [],
        content="Official URL: https://docs.python.org/3/library/pathlib.html",
    )

    candidates = discovery.discover(
        ResearchRequest(
            question="Where is the Python pathlib documentation?",
            technology="Python pathlib",
        )
    )

    assert [candidate.url for candidate in candidates] == [
        "https://docs.python.org/3/library/pathlib.html"
    ]
    assert candidates[0].verification == "auto_discovered"


def test_hy3_text_without_urls_is_rejected() -> None:
    discovery, _client = _discovery(None, content="No document links were found.")

    with pytest.raises(DiscoveryError, match="usable documentation URLs"):
        discovery.discover(
            ResearchRequest(
                question="Where is the Python pathlib documentation?",
                technology="Python pathlib",
            )
        )


def test_confirmed_domain_limits_hy3_results_to_its_subdomains() -> None:
    discovery, _client = _discovery(
        [
            {
                "url": "https://docs.acme.example/releases",
                "name": "Release notes",
            },
            {
                "url": "https://third-party.example/acme",
                "name": "Mirror",
            },
        ]
    )

    candidates = discovery.discover(
        ResearchRequest(
            question="What changed in the latest release?",
            technology="Acme SDK",
            official_domain="acme.example",
        )
    )

    assert [candidate.url for candidate in candidates] == [
        "https://docs.acme.example/releases"
    ]
    assert candidates[0].verification == "user_confirmed_domain"


def test_primary_search_prioritizes_technical_docs_before_release_notes() -> None:
    discovery, _client = _discovery(
        [
            {
                "url": "https://docs.acme.example/releases",
                "name": "Release notes",
            },
            {
                "url": "https://docs.acme.example/api/timeout",
                "name": "Timeout API reference",
            },
            {
                "url": "https://docs.acme.example/guide",
                "name": "Configuration guide",
            },
        ]
    )

    candidates = discovery.discover(
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
            official_domain="acme.example",
        )
    )

    assert [candidate.source_kind for candidate in candidates] == [
        "api_reference",
        "official_docs",
        "release_notes",
    ]


def test_search_budget_is_shared_by_all_discovery_stages() -> None:
    discovery, client = _discovery(
        [{"url": "https://docs.acme.example/guide", "name": "Guide"}]
    )
    discovery._max_search_queries = 2
    request = ResearchRequest(
        question="How do I configure timeout?",
        technology="Acme SDK",
        official_domain="acme.example",
    )
    plan = build_research_plan(request)

    discovery.discover_primary(request, plan)
    discovery.discover_supplemental(request, plan)
    discovery.discover_follow_up(request, plan, ("timeout behavior",))

    assert len(client.completions.calls) == 2
    assert discovery.search_stats["queries_attempted"] == 2


def test_discovery_deduplicates_url_fragments_and_trailing_slashes() -> None:
    discovery, _client = _discovery(
        [
            {"url": "https://docs.acme.example/guide/", "name": "Guide"},
            {"url": "https://docs.acme.example/guide#timeout", "name": "Guide"},
        ]
    )

    candidates = discovery.discover(
        ResearchRequest(
            question="How do I configure timeout?",
            technology="Acme SDK",
            official_domain="acme.example",
        )
    )

    assert [candidate.url for candidate in candidates] == [
        "https://docs.acme.example/guide/"
    ]
