"""Safe HTTP fetching for documentation pages."""

from __future__ import annotations

import http.client
import ipaddress
import socket
import ssl
import zlib
from urllib.parse import ParseResult, urljoin, urlparse

import httpx


class DocumentFetchError(RuntimeError):
    """Raised when a documentation page cannot be safely fetched."""


class DocumentFetcher:
    """Fetch public documentation pages with size, scheme, and address restrictions."""

    def __init__(
        self,
        timeout_seconds: float = 20.0,
        max_response_bytes: int = 1_500_000,
        http_client: httpx.Client | None = None,
    ) -> None:
        self._timeout_seconds = timeout_seconds
        self._max_response_bytes = max_response_bytes
        self._http_client = http_client

    def fetch(self, url: str) -> str:
        """Fetch a public HTML or Markdown page without allowing local network access."""
        if self._http_client:
            return self._fetch_with_client(self._http_client, url)
        return self._fetch_with_pinned_connections(url)

    def _fetch_with_client(self, client: httpx.Client, url: str) -> str:
        current_url = url
        for _ in range(6):
            _validate_public_url(current_url)
            response = self._request(client, current_url)
            try:
                if response.is_redirect:
                    location = response.headers.get("location")
                    if not location:
                        raise DocumentFetchError(
                            "Documentation page returned a redirect without a location."
                        )
                    current_url = urljoin(current_url, location)
                    _validate_public_url(current_url)
                    continue

                response.raise_for_status()
                return _read_document_response(
                    response=response,
                    max_response_bytes=self._max_response_bytes,
                )
            except httpx.HTTPError as error:
                raise DocumentFetchError(
                    "Failed to fetch documentation page."
                ) from error
            finally:
                response.close()

        raise DocumentFetchError("Documentation page exceeded the redirect limit.")

    def _request(self, client: httpx.Client, url: str) -> httpx.Response:
        try:
            return client.send(
                client.build_request("GET", url),
                stream=True,
                follow_redirects=False,
            )
        except httpx.HTTPError as error:
            raise DocumentFetchError("Failed to fetch documentation page.") from error

    def _fetch_with_pinned_connections(self, url: str) -> str:
        current_url = url
        for _ in range(6):
            parsed = _validated_url(current_url)
            try:
                response, connection = _request_pinned_url(
                    parsed=parsed,
                    timeout_seconds=self._timeout_seconds,
                )
            except (OSError, http.client.HTTPException, ssl.SSLError) as error:
                raise DocumentFetchError("Failed to fetch documentation page.") from error

            try:
                if response.status in {301, 302, 303, 307, 308}:
                    location = response.getheader("location")
                    if not location:
                        raise DocumentFetchError(
                            "Documentation page returned a redirect without a location."
                        )
                    current_url = urljoin(current_url, location)
                    _validate_public_url(current_url)
                    continue

                if response.status < 200 or response.status >= 300:
                    raise DocumentFetchError("Failed to fetch documentation page.")
                return _read_pinned_document_response(
                    response=response,
                    max_response_bytes=self._max_response_bytes,
                )
            finally:
                response.close()
                connection.close()

        raise DocumentFetchError("Documentation page exceeded the redirect limit.")


def _validate_public_url(url: str) -> None:
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise DocumentFetchError("Only complete HTTP and HTTPS documentation URLs are allowed.")
    if parsed.username is not None or parsed.password is not None:
        raise DocumentFetchError(
            "Documentation URLs with embedded credentials are not allowed."
        )

    hostname = parsed.hostname.lower()
    if hostname == "localhost" or hostname.endswith(".local"):
        raise DocumentFetchError("Local documentation URLs are not allowed.")

    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        _resolve_public_addresses(hostname)
        return

    if not address.is_global:
        raise DocumentFetchError("Private or reserved network addresses are not allowed.")


def _validated_url(url: str) -> ParseResult:
    _validate_public_url(url)
    return urlparse(url)


def _resolve_public_addresses(hostname: str) -> tuple[str, ...]:
    try:
        addresses = socket.getaddrinfo(hostname, None, type=socket.SOCK_STREAM)
    except socket.gaierror as error:
        raise DocumentFetchError(
            f"Unable to resolve documentation host: {hostname}"
        ) from error

    resolved_ips = {entry[4][0] for entry in addresses}
    if not resolved_ips:
        raise DocumentFetchError(f"Unable to resolve documentation host: {hostname}")

    for value in resolved_ips:
        if not ipaddress.ip_address(value).is_global:
            raise DocumentFetchError(
                "Documentation host resolves to a private or reserved network address."
            )
    return tuple(sorted(resolved_ips))


def _request_pinned_url(
    parsed: ParseResult,
    timeout_seconds: float,
) -> tuple[http.client.HTTPResponse, http.client.HTTPConnection]:
    hostname = parsed.hostname
    if not hostname:
        raise DocumentFetchError("Only complete HTTP and HTTPS documentation URLs are allowed.")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    addresses = _pinned_addresses(hostname)
    target = parsed.path or "/"
    if parsed.query:
        target = f"{target}?{parsed.query}"

    last_error: OSError | http.client.HTTPException | ssl.SSLError | None = None
    for address in addresses:
        connection = _pinned_connection(
            scheme=parsed.scheme,
            hostname=hostname,
            address=address,
            port=port,
            timeout_seconds=timeout_seconds,
        )
        try:
            connection.request(
                "GET",
                target,
                headers={
                    "User-Agent": "hy3-dev-mcp/0.1",
                    "Accept-Encoding": "identity",
                },
            )
            response = connection.getresponse()
            return response, connection
        except (OSError, http.client.HTTPException, ssl.SSLError) as error:
            connection.close()
            last_error = error

    if last_error:
        raise last_error
    raise DocumentFetchError("Unable to resolve documentation host.")


def _pinned_addresses(hostname: str) -> tuple[str, ...]:
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        return _resolve_public_addresses(hostname)
    return (str(address),)


def _pinned_connection(
    scheme: str,
    hostname: str,
    address: str,
    port: int,
    timeout_seconds: float,
) -> http.client.HTTPConnection:
    if scheme == "https":
        return _PinnedHTTPSConnection(
            hostname=hostname,
            address=address,
            port=port,
            timeout=timeout_seconds,
        )
    return _PinnedHTTPConnection(
        hostname=hostname,
        address=address,
        port=port,
        timeout=timeout_seconds,
    )


class _PinnedHTTPConnection(http.client.HTTPConnection):
    def __init__(
        self,
        hostname: str,
        address: str,
        port: int,
        timeout: float,
    ) -> None:
        super().__init__(host=hostname, port=port, timeout=timeout)
        self._address = address

    def connect(self) -> None:
        self.sock = socket.create_connection(
            (self._address, self.port),
            self.timeout,
        )


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(
        self,
        hostname: str,
        address: str,
        port: int,
        timeout: float,
    ) -> None:
        super().__init__(
            host=hostname,
            port=port,
            timeout=timeout,
            context=ssl.create_default_context(),
        )
        self._address = address

    def connect(self) -> None:
        raw_socket = socket.create_connection(
            (self._address, self.port),
            self.timeout,
        )
        self.sock = self._context.wrap_socket(
            raw_socket,
            server_hostname=self.host,
        )


def _read_document_response(
    response: httpx.Response,
    max_response_bytes: int,
) -> str:
    content_type = response.headers.get("content-type", "").lower()
    if content_type and not any(
        value in content_type
        for value in ("text/html", "text/plain", "text/markdown", "application/xhtml")
    ):
        raise DocumentFetchError("Documentation page returned an unsupported content type.")

    content = bytearray()
    for chunk in response.iter_bytes():
        content.extend(chunk)
        if len(content) > max_response_bytes:
            raise DocumentFetchError("Documentation page is too large to process safely.")

    encoding = response.encoding or "utf-8"
    return bytes(content).decode(encoding, errors="replace")


def _read_pinned_document_response(
    response: http.client.HTTPResponse,
    max_response_bytes: int,
) -> str:
    content_type = response.getheader("content-type", "").lower()
    if content_type and not any(
        value in content_type
        for value in ("text/html", "text/plain", "text/markdown", "application/xhtml")
    ):
        raise DocumentFetchError("Documentation page returned an unsupported content type.")

    content = bytearray()
    while True:
        chunk = response.read(65_536)
        if not chunk:
            break
        content.extend(chunk)
        if len(content) > max_response_bytes:
            raise DocumentFetchError("Documentation page is too large to process safely.")

    content_encoding = response.getheader("content-encoding", "").lower().strip()
    decoded_content = _decode_content(
        bytes(content),
        content_encoding,
        max_response_bytes,
    )
    charset = response.headers.get_content_charset() or "utf-8"
    return decoded_content.decode(charset, errors="replace")


def _decode_content(
    content: bytes,
    content_encoding: str,
    max_response_bytes: int,
) -> bytes:
    encodings = tuple(
        encoding.strip()
        for encoding in content_encoding.split(",")
        if encoding.strip() and encoding.strip() != "identity"
    )
    decoded = content
    for encoding in reversed(encodings):
        if encoding in {"gzip", "x-gzip"}:
            decoded = _bounded_decompress(
                decoded,
                wbits=16 + zlib.MAX_WBITS,
                max_response_bytes=max_response_bytes,
            )
        elif encoding == "deflate":
            try:
                decoded = _bounded_decompress(
                    decoded,
                    wbits=zlib.MAX_WBITS,
                    max_response_bytes=max_response_bytes,
                )
            except zlib.error:
                decoded = _bounded_decompress(
                    decoded,
                    wbits=-zlib.MAX_WBITS,
                    max_response_bytes=max_response_bytes,
                )
        else:
            raise DocumentFetchError(
                "Documentation page returned an unsupported content encoding."
            )
    return decoded


def _bounded_decompress(
    content: bytes,
    wbits: int,
    max_response_bytes: int,
) -> bytes:
    decompressor = zlib.decompressobj(wbits)
    output = bytearray()
    pending = content
    while pending:
        remaining = max_response_bytes + 1 - len(output)
        if remaining <= 0:
            raise DocumentFetchError(
                "Documentation page is too large to process safely."
            )
        output.extend(decompressor.decompress(pending, remaining))
        if len(output) > max_response_bytes:
            raise DocumentFetchError(
                "Documentation page is too large to process safely."
            )
        pending = decompressor.unconsumed_tail

    remaining = max_response_bytes + 1 - len(output)
    if remaining <= 0:
        raise DocumentFetchError("Documentation page is too large to process safely.")
    output.extend(decompressor.flush(remaining))
    if len(output) > max_response_bytes or not decompressor.eof:
        raise DocumentFetchError("Documentation page returned invalid compressed content.")
    return bytes(output)


def redact_document_url(url: str) -> str:
    """Remove query parameters and fragments before URLs reach logs or reports."""
    parsed = urlparse(url)
    netloc = parsed.netloc
    if parsed.username is not None or parsed.password is not None:
        hostname = parsed.hostname or ""
        if ":" in hostname and not hostname.startswith("["):
            hostname = f"[{hostname}]"
        try:
            port = parsed.port
        except ValueError:
            port = None
        netloc = f"{hostname}:{port}" if port is not None else hostname
    return parsed._replace(netloc=netloc, query="", fragment="").geturl()
