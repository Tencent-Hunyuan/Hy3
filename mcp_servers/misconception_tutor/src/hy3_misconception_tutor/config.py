"""Environment-backed configuration for the MCP server.

The server is launched by GUI clients whose current working directory is not
stable.  Configuration therefore uses explicit paths and the platform user-data
directory instead of relative paths.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit

from platformdirs import user_data_path


class ConfigError(ValueError):
    """Raised when an environment setting is invalid."""


_UNEXPANDED_PLACEHOLDER = re.compile(r"\$\{[^}]+\}|%[A-Za-z_][A-Za-z0-9_]*%")


def _reject_unexpanded(name: str, value: str) -> str:
    if _UNEXPANDED_PLACEHOLDER.search(value) or "REPLACE_WITH_" in value.upper():
        raise ConfigError(
            f"{name} contains an unexpanded or example placeholder; "
            "set the real local value before starting the MCP client"
        )
    return value


def _positive_int(
    env: Mapping[str, str],
    name: str,
    default: int,
    *,
    minimum: int = 1,
    maximum: int | None = None,
) -> int:
    raw = env.get(name)
    if raw is None or not raw.strip():
        return default
    raw = _reject_unexpanded(name, raw.strip())
    try:
        value = int(raw)
    except ValueError as exc:
        raise ConfigError(f"{name} must be an integer") from exc
    if value < minimum or (maximum is not None and value > maximum):
        upper = f" and <= {maximum}" if maximum is not None else ""
        raise ConfigError(f"{name} must be >= {minimum}{upper}")
    return value


def _allowed_roots(env: Mapping[str, str]) -> tuple[Path, ...]:
    raw = env.get("HY3_ALLOWED_ROOTS", "")
    roots: list[Path] = []
    for item in raw.split(os.pathsep):
        if not item.strip():
            continue
        value = _reject_unexpanded("HY3_ALLOWED_ROOTS", item.strip())
        expanded = Path(value).expanduser()
        if not expanded.is_absolute():
            raise ConfigError("HY3_ALLOWED_ROOTS entries must be absolute paths")
        root = expanded.resolve(strict=False)
        if root not in roots:
            roots.append(root)
    return tuple(roots)


@dataclass(frozen=True, slots=True)
class Settings:
    """Validated server settings.

    ``api_key`` is optional so local import and search remain usable offline.
    Hy3-backed tools call :meth:`require_api_key` before making a request.
    """

    api_key: str | None
    base_url: str
    model: str
    allowed_roots: tuple[Path, ...]
    data_dir: Path
    request_timeout_seconds: int
    reasoning_effort: str
    max_evidence_chars: int
    max_output_tokens: int

    @classmethod
    def from_env(cls, env: Mapping[str, str] | None = None) -> Settings:
        source = os.environ if env is None else env
        data_dir_raw = source.get("HY3_STUDY_DATA_DIR", "").strip()
        if data_dir_raw:
            data_dir_value = _reject_unexpanded("HY3_STUDY_DATA_DIR", data_dir_raw)
            expanded_data_dir = Path(data_dir_value).expanduser()
            if not expanded_data_dir.is_absolute():
                raise ConfigError("HY3_STUDY_DATA_DIR must be an absolute path")
            data_dir = expanded_data_dir.resolve(strict=False)
        else:
            data_dir = Path(
                user_data_path(
                    appname="hy3-misconception-tutor",
                    appauthor="Tencent-Hunyuan",
                    ensure_exists=False,
                )
            )

        base_url = _reject_unexpanded(
            "HY3_BASE_URL",
            source.get("HY3_BASE_URL", "https://tokenhub.tencentmaas.com/v1").strip(),
        )
        if not base_url:
            raise ConfigError("HY3_BASE_URL cannot be empty")
        parsed_base_url = urlsplit(base_url)
        if parsed_base_url.scheme not in {"http", "https"} or not parsed_base_url.netloc:
            raise ConfigError("HY3_BASE_URL must be an absolute http:// or https:// URL")

        model = _reject_unexpanded("HY3_MODEL", source.get("HY3_MODEL", "hy3").strip())
        if not model:
            raise ConfigError("HY3_MODEL cannot be empty")

        reasoning_effort = _reject_unexpanded(
            "HY3_REASONING_EFFORT",
            source.get("HY3_REASONING_EFFORT", "low").strip(),
        ).lower()
        if reasoning_effort not in {"low", "high"}:
            raise ConfigError("HY3_REASONING_EFFORT must be one of: low, high")

        api_key_raw = source.get("HY3_API_KEY", "").strip()
        api_key = _reject_unexpanded("HY3_API_KEY", api_key_raw) if api_key_raw else None
        return cls(
            api_key=api_key,
            base_url=base_url.rstrip("/"),
            model=model,
            allowed_roots=_allowed_roots(source),
            data_dir=data_dir,
            request_timeout_seconds=_positive_int(
                source,
                "HY3_REQUEST_TIMEOUT_SECONDS",
                120,
                minimum=5,
                maximum=600,
            ),
            reasoning_effort=reasoning_effort,
            max_evidence_chars=_positive_int(
                source,
                "HY3_MAX_EVIDENCE_CHARS",
                48_000,
                minimum=2_000,
                maximum=300_000,
            ),
            max_output_tokens=_positive_int(
                source,
                "HY3_MAX_OUTPUT_TOKENS",
                16_000,
                minimum=256,
                maximum=128_000,
            ),
        )

    @property
    def database_path(self) -> Path:
        return self.data_dir / "study_library.sqlite3"

    def require_api_key(self) -> str:
        if self.api_key is None:
            raise ConfigError(
                "HY3_API_KEY is required for this Hy3-backed tool. "
                "Local import and search remain available without it."
            )
        return self.api_key

    def check_summary(self) -> dict[str, object]:
        """Return a non-secret diagnostic summary for ``--check-config``."""

        return {
            "api_key_configured": self.api_key is not None,
            "base_url": self.base_url,
            "model": self.model,
            "allowed_roots": [str(path) for path in self.allowed_roots],
            "data_dir": str(self.data_dir),
            "request_timeout_seconds": self.request_timeout_seconds,
            "reasoning_effort": self.reasoning_effort,
            "max_evidence_chars": self.max_evidence_chars,
            "max_output_tokens": self.max_output_tokens,
        }
