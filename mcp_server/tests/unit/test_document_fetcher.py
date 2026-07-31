import gzip
from email.message import Message

import httpx
import pytest

from hy3_dev_mcp.features.deep_research import document_fetcher
from hy3_dev_mcp.features.deep_research.document_fetcher import (
    DocumentFetcher,
    DocumentFetchError,
    _PinnedHTTPConnection,
    _read_pinned_document_response,
    _pinned_addresses,
    _validate_public_url,
    redact_document_url,
)


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:8000/docs",
        "http://localhost:8000/docs",
        "http://" + ".".join(("10", "0", "0", "8")) + "/docs",
    ],
)
def test_local_and_private_document_urls_are_rejected(url: str) -> None:
    with pytest.raises(DocumentFetchError):
        _validate_public_url(url)


def test_redirect_to_private_network_is_rejected_before_following() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            302,
            headers={"location": "http://127.0.0.1:8080/private"},
            request=request,
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    fetcher = DocumentFetcher(http_client=client)

    with pytest.raises(DocumentFetchError, match="Private or reserved"):
        fetcher.fetch("https://8.8.8.8/documentation")


def test_fetcher_rejects_oversized_response_while_streaming() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            content=b"x" * 32,
            headers={"content-type": "text/html"},
            request=request,
        )

    client = httpx.Client(transport=httpx.MockTransport(handler))
    fetcher = DocumentFetcher(http_client=client, max_response_bytes=16)

    with pytest.raises(DocumentFetchError, match="too large"):
        fetcher.fetch("https://8.8.8.8/documentation")


def test_document_url_redaction_removes_query_and_fragment() -> None:
    assert redact_document_url(
        "https://docs.acme.example/guide?temporary_token=secret#section"
    ) == "https://docs.acme.example/guide"


def test_document_urls_with_embedded_credentials_are_rejected_and_redacted() -> None:
    url = "https://person:secret@docs.acme.example/guide?token=value#section"

    with pytest.raises(DocumentFetchError, match="embedded credentials"):
        _validate_public_url(url)

    assert redact_document_url(url) == "https://docs.acme.example/guide"


def test_pinned_addresses_use_the_checked_dns_answers(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        "hy3_dev_mcp.features.deep_research.document_fetcher._resolve_public_addresses",
        lambda hostname: ("8.8.8.8", "1.1.1.1"),
    )

    assert _pinned_addresses("docs.example") == ("8.8.8.8", "1.1.1.1")


def test_default_fetch_path_uses_pinned_connections(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured: list[str] = []

    def fetch_with_pinned_connections(
        self: DocumentFetcher,
        url: str,
    ) -> str:
        captured.append(url)
        return "document"

    monkeypatch.setattr(
        document_fetcher.DocumentFetcher,
        "_fetch_with_pinned_connections",
        fetch_with_pinned_connections,
    )

    assert DocumentFetcher().fetch("https://docs.example/guide") == "document"
    assert captured == ["https://docs.example/guide"]


def test_pinned_http_connection_connects_to_the_checked_ip(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    connected_to: list[tuple[tuple[str, int], float]] = []

    class Socket:
        def close(self) -> None:
            pass

    def create_connection(address: tuple[str, int], timeout: float) -> Socket:
        connected_to.append((address, timeout))
        return Socket()

    monkeypatch.setattr(document_fetcher.socket, "create_connection", create_connection)
    connection = _PinnedHTTPConnection(
        hostname="docs.example",
        address="8.8.8.8",
        port=80,
        timeout=12.0,
    )

    connection.connect()

    assert connected_to == [(("8.8.8.8", 80), 12.0)]


def test_pinned_response_decodes_gzip_content() -> None:
    class Response:
        headers = Message()

        def __init__(self) -> None:
            self.headers["content-type"] = "text/html; charset=utf-8"
            self._body = gzip.compress(b"<html><body>official docs</body></html>")

        def getheader(
            self,
            name: str,
            default: str | None = None,
        ) -> str | None:
            if name.lower() == "content-type":
                return self.headers["content-type"]
            if name.lower() == "content-encoding":
                return "gzip"
            return default

        def read(self, size: int) -> bytes:
            body, self._body = self._body[:size], self._body[size:]
            return body

    assert (
        _read_pinned_document_response(Response(), max_response_bytes=1_024)
        == "<html><body>official docs</body></html>"
    )


def test_pinned_response_limits_decompressed_size() -> None:
    class Response:
        headers = Message()

        def __init__(self) -> None:
            self.headers["content-type"] = "text/html; charset=utf-8"
            self._body = gzip.compress(b"x" * 128)

        def getheader(
            self,
            name: str,
            default: str | None = None,
        ) -> str | None:
            if name.lower() == "content-type":
                return self.headers["content-type"]
            if name.lower() == "content-encoding":
                return "gzip"
            return default

        def read(self, size: int) -> bytes:
            body, self._body = self._body[:size], self._body[size:]
            return body

    with pytest.raises(DocumentFetchError, match="too large"):
        _read_pinned_document_response(Response(), max_response_bytes=32)


def test_pinned_response_rejects_unknown_content_encoding() -> None:
    class Response:
        headers = Message()

        def __init__(self) -> None:
            self._body = b"document"

        def getheader(
            self,
            name: str,
            default: str | None = None,
        ) -> str | None:
            if name.lower() == "content-type":
                return "text/html; charset=utf-8"
            if name.lower() == "content-encoding":
                return "br"
            return default

        def read(self, size: int) -> bytes:
            body, self._body = self._body[:size], self._body[size:]
            return body

    with pytest.raises(DocumentFetchError, match="unsupported content encoding"):
        _read_pinned_document_response(Response(), max_response_bytes=1_024)
