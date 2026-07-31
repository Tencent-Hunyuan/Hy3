from dataclasses import dataclass
from pathlib import Path

from .config import Settings

SUPPORTED_SUFFIXES = frozenset({".htm", ".html", ".jsx", ".svelte", ".tsx", ".vue"})


class SourceAccessError(ValueError):
    """Raised when a requested source violates the local read policy."""


@dataclass(frozen=True)
class SafeSource:
    path: Path
    content: str


def read_safe_source(path: Path | str, settings: Settings) -> SafeSource:
    requested = Path(path).expanduser().absolute()

    if any(candidate.is_symlink() for candidate in (requested, *requested.parents)):
        raise SourceAccessError("Symbolic links are not allowed")

    try:
        resolved = requested.resolve(strict=True)
    except FileNotFoundError as exc:
        raise SourceAccessError(f"Source file does not exist: {requested}") from exc

    allowed_roots = tuple(root.expanduser().resolve(strict=True) for root in settings.allowed_roots)
    if not any(resolved == root or root in resolved.parents for root in allowed_roots):
        raise SourceAccessError("Source is outside allowed roots")
    if not resolved.is_file():
        raise SourceAccessError("Source must be a regular file")
    if resolved.suffix.lower() not in SUPPORTED_SUFFIXES:
        supported = ", ".join(sorted(SUPPORTED_SUFFIXES))
        raise SourceAccessError(f"Unsupported source type; expected one of: {supported}")

    size = resolved.stat().st_size
    if size > settings.max_file_bytes:
        raise SourceAccessError(
            f"Source is {size} bytes and exceeds the {settings.max_file_bytes}-byte limit"
        )
    try:
        content = resolved.read_text(encoding="utf-8")
    except UnicodeDecodeError as exc:
        raise SourceAccessError("Source must be valid UTF-8 text") from exc
    return SafeSource(path=resolved, content=content)
