"""Path allowlisting and bounded material discovery."""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from pathlib import Path

SUPPORTED_SUFFIXES = frozenset({".pdf", ".md", ".markdown", ".txt"})
DEFAULT_MAX_FILES = 50
DEFAULT_MAX_FILE_BYTES = 25 * 1024 * 1024
DEFAULT_MAX_BATCH_BYTES = 100 * 1024 * 1024
DEFAULT_MAX_SCAN_ENTRIES = 10_000


class MaterialSecurityError(ValueError):
    """A requested path violates the local material policy."""


def _resolved_roots(roots: Iterable[Path]) -> tuple[Path, ...]:
    resolved: list[Path] = []
    for value in roots:
        root = Path(value).expanduser().resolve(strict=False)
        if not root.exists() or not root.is_dir():
            raise MaterialSecurityError(f"Allowed root is not an existing directory: {root}")
        if root not in resolved:
            resolved.append(root)
    if not resolved:
        raise MaterialSecurityError(
            "No material roots are configured. Set HY3_ALLOWED_ROOTS first."
        )
    return tuple(resolved)


def _inside_any(path: Path, roots: Sequence[Path]) -> bool:
    return any(path == root or path.is_relative_to(root) for root in roots)


def validate_material_file(
    path: str | Path,
    *,
    allowed_roots: Iterable[Path],
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
) -> Path:
    """Resolve a file and ensure its final real path is safe and supported."""

    roots = _resolved_roots(allowed_roots)
    requested = Path(path).expanduser()
    try:
        resolved = requested.resolve(strict=True)
    except (FileNotFoundError, OSError) as exc:
        raise MaterialSecurityError(f"Material path does not exist: {requested}") from exc
    if not _inside_any(resolved, roots):
        raise MaterialSecurityError(f"Material path is outside HY3_ALLOWED_ROOTS: {resolved}")
    if not resolved.is_file():
        raise MaterialSecurityError(f"Material path is not a regular file: {resolved}")
    if resolved.suffix.lower() not in SUPPORTED_SUFFIXES:
        supported = ", ".join(sorted(SUPPORTED_SUFFIXES))
        raise MaterialSecurityError(
            f"Unsupported material type {resolved.suffix!r}; expected one of {supported}"
        )
    try:
        size = resolved.stat().st_size
    except OSError as exc:
        raise MaterialSecurityError(f"Cannot inspect material file: {resolved}") from exc
    if size > max_file_bytes:
        raise MaterialSecurityError(
            f"Material file exceeds the {max_file_bytes}-byte limit: {resolved}"
        )
    return resolved


def resolve_material_paths(
    paths: Sequence[str | Path],
    *,
    allowed_roots: Iterable[Path],
    max_files: int = DEFAULT_MAX_FILES,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,
    max_batch_bytes: int = DEFAULT_MAX_BATCH_BYTES,
    max_scan_entries: int = DEFAULT_MAX_SCAN_ENTRIES,
) -> list[Path]:
    """Expand allowed files/directories into a deterministic, bounded file list."""

    if not paths:
        raise MaterialSecurityError("At least one material path is required.")
    if max_files < 1 or max_batch_bytes < 1 or max_scan_entries < 1:
        raise ValueError("file, batch, and scan limits must be positive")

    roots = _resolved_roots(allowed_roots)
    discovered: list[Path] = []
    seen: set[Path] = set()
    total_bytes = 0
    scanned_entries = 0

    for raw in paths:
        requested = Path(raw).expanduser()
        try:
            resolved = requested.resolve(strict=True)
        except (FileNotFoundError, OSError) as exc:
            raise MaterialSecurityError(f"Material path does not exist: {requested}") from exc
        if not _inside_any(resolved, roots):
            raise MaterialSecurityError(f"Material path is outside HY3_ALLOWED_ROOTS: {resolved}")

        if resolved.is_file():
            candidates = [resolved]
        elif resolved.is_dir():
            candidates = []
            for item in resolved.rglob("*"):
                scanned_entries += 1
                if scanned_entries > max_scan_entries:
                    raise MaterialSecurityError(
                        f"Directory scan would exceed the {max_scan_entries}-entry limit."
                    )
                if not item.is_file() or item.suffix.lower() not in SUPPORTED_SUFFIXES:
                    continue
                candidate = item.resolve(strict=True)
                if candidate in seen or candidate in candidates:
                    continue
                if len(discovered) + len(candidates) >= max_files:
                    raise MaterialSecurityError(f"Import would exceed the {max_files}-file limit.")
                candidates.append(candidate)
            candidates.sort(key=lambda item: str(item).casefold())
        else:
            raise MaterialSecurityError(f"Unsupported material path: {resolved}")

        for candidate in candidates:
            safe = validate_material_file(
                candidate,
                allowed_roots=roots,
                max_file_bytes=max_file_bytes,
            )
            if safe in seen:
                continue
            if len(discovered) >= max_files:
                raise MaterialSecurityError(f"Import would exceed the {max_files}-file limit.")
            try:
                total_bytes += safe.stat().st_size
            except OSError as exc:
                raise MaterialSecurityError(f"Cannot inspect material file: {safe}") from exc
            if total_bytes > max_batch_bytes:
                raise MaterialSecurityError(
                    f"Import would exceed the {max_batch_bytes}-byte batch limit."
                )
            seen.add(safe)
            discovered.append(safe)

    if not discovered:
        raise MaterialSecurityError("No supported PDF, Markdown, or TXT files were found.")
    return discovered
