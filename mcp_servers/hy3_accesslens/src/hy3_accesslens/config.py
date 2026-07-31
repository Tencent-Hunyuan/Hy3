import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


@dataclass(frozen=True)
class Settings:
    """Runtime limits for local source inspection."""

    allowed_roots: tuple[Path, ...]
    max_file_bytes: int = 512_000
    max_findings: int = 200
    max_finding_ids: int = 50
    max_hy3_response_chars: int = 100_000
    api_key: str | None = None
    base_url: str = "http://127.0.0.1:8000/v1"
    model: str = "hy3"
    reasoning_effort: str = "no_think"
    timeout_seconds: float = 60.0

    def __post_init__(self) -> None:
        if not self.allowed_roots:
            raise ValueError("At least one allowed root is required")
        positive_limits = {
            "ACCESSLENS_MAX_FILE_BYTES": self.max_file_bytes,
            "ACCESSLENS_MAX_FINDINGS": self.max_findings,
            "ACCESSLENS_MAX_FINDING_IDS": self.max_finding_ids,
            "HY3_MAX_RESPONSE_CHARS": self.max_hy3_response_chars,
        }
        for name, value in positive_limits.items():
            if value < 1:
                raise ValueError(f"{name} must be greater than zero")
        if self.timeout_seconds <= 0:
            raise ValueError("HY3_TIMEOUT_SECONDS must be greater than zero")
        parsed = urlparse(self.base_url)
        local_hosts = {"127.0.0.1", "localhost", "::1"}
        if parsed.scheme != "https" and not (
            parsed.scheme == "http" and parsed.hostname in local_hosts
        ):
            raise ValueError("HY3_BASE_URL must use HTTPS unless it targets localhost")
        if self.reasoning_effort not in {"no_think", "low", "high"}:
            raise ValueError("HY3_REASONING_EFFORT must be no_think, low, or high")

    @classmethod
    def from_env(cls) -> "Settings":
        roots_value = os.getenv("ACCESSLENS_ALLOWED_ROOTS", str(Path.cwd()))
        roots = tuple(Path(value) for value in roots_value.split(os.pathsep) if value)
        return cls(
            allowed_roots=roots,
            max_file_bytes=int(os.getenv("ACCESSLENS_MAX_FILE_BYTES", "512000")),
            max_findings=int(os.getenv("ACCESSLENS_MAX_FINDINGS", "200")),
            max_finding_ids=int(os.getenv("ACCESSLENS_MAX_FINDING_IDS", "50")),
            max_hy3_response_chars=int(os.getenv("HY3_MAX_RESPONSE_CHARS", "100000")),
            api_key=os.getenv("HY3_API_KEY"),
            base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
            model=os.getenv("HY3_MODEL", "hy3"),
            reasoning_effort=os.getenv("HY3_REASONING_EFFORT", "no_think"),
            timeout_seconds=float(os.getenv("HY3_TIMEOUT_SECONDS", "60")),
        )
