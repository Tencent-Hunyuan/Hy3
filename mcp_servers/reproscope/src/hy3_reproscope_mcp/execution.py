"""Default-deny preflight records for future third-party execution adapters.

This module intentionally has no subprocess, shell, network, or package
installation primitive.  It gives callers a stable, auditable refusal until
an independently reviewed sandbox adapter can enforce isolation outside the
ReproScope process.
"""

from __future__ import annotations

from .repository_models import ThirdPartyExecutionPreflight
from .workspace import sha256_text


def preflight_third_party_execution(
    command: str | None = None,
    *,
    allowed_root: str | None = None,
) -> ThirdPartyExecutionPreflight:
    """Return a deterministic default-deny preflight without executing anything."""

    normalized = command.strip() if isinstance(command, str) else ""
    if not normalized:
        return ThirdPartyExecutionPreflight(allowed_root=allowed_root)
    return ThirdPartyExecutionPreflight(
        status="denied",
        requested=True,
        command_hash=sha256_text(normalized),
        allowed_root=allowed_root,
    )


__all__ = ["preflight_third_party_execution"]
