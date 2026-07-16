"""Safe local workspace and artifact utilities."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

from .config import Settings
from .errors import ArtifactNotFoundError, FileTooLargeError, ParseError, PathPolicyError, WorkspaceError
from .models import ArtifactReference


def sha256_bytes(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def sha256_text(content: str) -> str:
    return sha256_bytes(content.encode("utf-8"))


def make_relative_path(path: Path, roots: tuple[Path, ...]) -> str:
    resolved = path.resolve()
    for root in roots:
        try:
            return resolved.relative_to(root).as_posix()
        except ValueError:
            continue
    return resolved.as_posix()


class Workspace:
    """Read user-provided files and write generated artifacts under policy checks."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.allowed_roots = settings.allowed_roots()
        self.workspace_path = settings.reproscope_workspace.expanduser().resolve()

    def resolve_input_path(self, raw_path: str) -> Path:
        candidate = Path(raw_path).expanduser()
        if not candidate.is_absolute():
            candidate = Path.cwd() / candidate
        resolved = candidate.resolve()
        if not any(self._is_relative_to(resolved, root) for root in self.allowed_roots):
            roots = "; ".join(root.as_posix() for root in self.allowed_roots)
            raise PathPolicyError(
                f"Input path is outside REPROSCOPE_ALLOWED_ROOTS: {raw_path}",
                hint=f"Set REPROSCOPE_ALLOWED_ROOTS to include the directory. Current roots: {roots}",
            )
        if not resolved.is_file():
            raise PathPolicyError(f"Input path is not a readable file: {raw_path}")

        max_bytes = self.settings.reproscope_max_file_mb * 1024 * 1024
        file_size = resolved.stat().st_size
        if file_size > max_bytes:
            raise FileTooLargeError(
                f"Input file exceeds REPROSCOPE_MAX_FILE_MB: {raw_path}",
                hint=f"File size is {file_size} bytes; limit is {max_bytes} bytes.",
            )
        return resolved

    def read_bytes(self, raw_path: str) -> tuple[Path, bytes]:
        resolved = self.resolve_input_path(raw_path)
        return resolved, resolved.read_bytes()

    def write_json_artifact(self, run_id: str, name: str, payload: dict[str, Any]) -> ArtifactReference:
        safe_name = name.replace("/", "_").replace("\\", "_")
        artifact_dir = self.workspace_path / run_id
        artifact_path = artifact_dir / safe_name
        try:
            artifact_dir.mkdir(parents=True, exist_ok=True)
            content = json.dumps(payload, ensure_ascii=False, indent=2, sort_keys=True)
            artifact_path.write_text(content + "\n", encoding="utf-8")
        except OSError as exc:
            raise WorkspaceError(
                f"Could not write ReproScope artifact: {artifact_path}",
                hint="Check REPROSCOPE_WORKSPACE permissions.",
            ) from exc

        return ArtifactReference(
            artifact_type="json",
            relative_path=make_relative_path(artifact_path, (self.workspace_path,)),
            content_hash=sha256_text(content + "\n"),
        )

    def read_json_artifact(self, raw_path: str) -> dict[str, Any]:
        artifact_path = self.resolve_artifact_path(raw_path)
        try:
            payload = json.loads(artifact_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ParseError(f"Artifact is not valid JSON: {raw_path}") from exc
        except OSError as exc:
            raise WorkspaceError(f"Could not read ReproScope artifact: {raw_path}") from exc
        if not isinstance(payload, dict):
            raise ParseError(f"Artifact must contain a JSON object: {raw_path}")
        return payload

    def resolve_artifact_path(self, raw_path: str) -> Path:
        candidate = Path(raw_path).expanduser()
        if not candidate.is_absolute():
            candidate = self.workspace_path / candidate
        resolved = candidate.resolve()
        if not self._is_relative_to(resolved, self.workspace_path):
            raise PathPolicyError(
                f"Artifact path is outside REPROSCOPE_WORKSPACE: {raw_path}",
                hint=f"Use a path under {self.workspace_path.as_posix()}.",
            )
        if not resolved.is_file():
            raise ArtifactNotFoundError(f"ReproScope artifact was not found: {raw_path}")
        max_bytes = self.settings.reproscope_max_file_mb * 1024 * 1024
        file_size = resolved.stat().st_size
        if file_size > max_bytes:
            raise FileTooLargeError(
                f"Artifact exceeds REPROSCOPE_MAX_FILE_MB: {raw_path}",
                hint=f"File size is {file_size} bytes; limit is {max_bytes} bytes.",
            )
        return resolved

    def write_text_artifact(
        self,
        run_id: str,
        name: str,
        content: str,
        *,
        artifact_type: str,
    ) -> ArtifactReference:
        safe_name = name.replace("/", "_").replace("\\", "_")
        artifact_dir = self.workspace_path / run_id
        artifact_path = artifact_dir / safe_name
        normalized_content = content.rstrip() + "\n"
        try:
            artifact_dir.mkdir(parents=True, exist_ok=True)
            artifact_path.write_text(normalized_content, encoding="utf-8")
        except OSError as exc:
            raise WorkspaceError(
                f"Could not write ReproScope artifact: {artifact_path}",
                hint="Check REPROSCOPE_WORKSPACE permissions.",
            ) from exc
        return ArtifactReference(
            artifact_type=artifact_type,
            relative_path=make_relative_path(artifact_path, (self.workspace_path,)),
            content_hash=sha256_text(normalized_content),
        )

    @staticmethod
    def _is_relative_to(path: Path, root: Path) -> bool:
        try:
            path.relative_to(root)
            return True
        except ValueError:
            return False
