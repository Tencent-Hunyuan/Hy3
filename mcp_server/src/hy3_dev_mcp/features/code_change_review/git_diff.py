"""Read-only Git diff access for the code-change review tool."""

from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from hy3_dev_mcp.features.code_change_review.redaction import redacted_text
from hy3_dev_mcp.features.code_change_review.schemas import (
    ChangedFile,
    ChangedFileStatus,
    ReviewInputError,
    ReviewRequest,
    validate_relative_path,
)

_IGNORED_DIRECTORY_NAMES = {
    ".git",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    ".tox",
    "__pycache__",
    "env",
    "node_modules",
    "site-packages",
    "venv",
}
_SENSITIVE_FILE_NAMES = {".env", ".env.local", ".env.production", ".env.development"}
_CONFIG_SUFFIXES = {
    ".cfg",
    ".conf",
    ".ini",
    ".json",
    ".toml",
    ".yaml",
    ".yml",
}
_DATA_SUFFIXES = {".csv", ".json", ".jsonl", ".parquet", ".tsv"}
_REVIEWABLE_TEXT_SUFFIXES = _CONFIG_SUFFIXES | _DATA_SUFFIXES | {
    ".md",
    ".py",
    ".txt",
}


class GitDiffError(RuntimeError):
    """Raised when Git diff evidence cannot be safely collected."""


@dataclass(frozen=True)
class RepositorySnapshot:
    """File and Git state used to prove the review remained read-only."""

    status: tuple[str, ...]
    head_ref: str
    digests: dict[str, str] | None


@dataclass(frozen=True)
class GitDiffResult:
    """A redacted Git diff and its changed-file inventory."""

    project_root: Path
    diff: str
    changed_files: tuple[ChangedFile, ...]
    git_status: tuple[str, ...]
    snapshot: RepositorySnapshot


@dataclass(frozen=True)
class ChangedFileContent:
    """Before/after text for one path at the reviewed Git states."""

    before: str
    after: str


class GitDiffReader:
    """Collect Git evidence with fixed read-only commands."""

    def collect(self, request: ReviewRequest) -> GitDiffResult:
        root = Path(request.project_path).expanduser().resolve()
        if not root.is_dir():
            raise GitDiffError("project_path must be an existing directory.")
        if not self._is_git_worktree(root):
            raise GitDiffError("project_path must be a Git worktree.")

        status = self.git_status(root)
        snapshot = RepositorySnapshot(
            status=status,
            head_ref=self._head_ref(root),
            digests=_file_digests(root) if request.check_commands else None,
        )
        diff = self._diff(root, request)
        if request.review_scope == "uncommitted":
            diff = diff + self._untracked_diff(root)
        changed_files = self._changed_files(root, request, diff)
        return GitDiffResult(
            project_root=root,
            diff=redacted_text(diff),
            changed_files=changed_files,
            git_status=status,
            snapshot=snapshot,
        )

    def assert_unchanged(
        self,
        root: Path,
        snapshot: RepositorySnapshot,
    ) -> tuple[str, ...]:
        """Return current status, raising when review/checks mutated the project."""
        current_status = self.git_status(root)
        if current_status != snapshot.status or self._head_ref(root) != snapshot.head_ref:
            raise GitDiffError(
                "Tool 3 read-only boundary was violated: project files or Git status changed."
            )
        if snapshot.digests is not None and _file_digests(root) != snapshot.digests:
            raise GitDiffError(
                "Tool 3 read-only boundary was violated: project files or Git status changed."
            )
        return current_status

    def git_status(self, root: Path) -> tuple[str, ...]:
        result = _run_git(root, ("status", "--short"))
        return tuple(
            line
            for line in result.stdout.splitlines()
            if line and not _is_ignored_status_line(line)
        )

    def _head_ref(self, root: Path) -> str:
        result = _run_git(root, ("rev-parse", "HEAD"), check=False)
        return result.stdout.strip() if result.returncode == 0 else ""

    def file_at_ref(self, root: Path, ref: str, relative: str) -> str:
        validate_relative_path(relative)
        result = _run_git(root, ("show", f"{ref}:{relative}"), check=False)
        if result.returncode != 0:
            return ""
        return redacted_text(result.stdout)

    def content_for_changed_file(
        self,
        root: Path,
        request: ReviewRequest,
        changed_file: ChangedFile,
    ) -> ChangedFileContent:
        """Read before and after content from the exact reviewed states."""
        old_path = changed_file.old_path or changed_file.path
        before = ""
        after = ""
        if changed_file.status != "added":
            if request.review_scope in {"uncommitted", "staged"}:
                before = self.file_at_ref(root, "HEAD", old_path)
            else:
                before = self.file_at_ref(root, request.base_ref or "HEAD", old_path)
        if changed_file.status != "deleted":
            if request.review_scope == "uncommitted":
                after = self._working_tree_file(root, changed_file.path)
            elif request.review_scope == "staged":
                after = self._index_file(root, changed_file.path)
            else:
                after = self.file_at_ref(
                    root,
                    request.head_ref or "HEAD",
                    changed_file.path,
                )
        return ChangedFileContent(before=before, after=after)

    def content_for_review_path(
        self,
        root: Path,
        request: ReviewRequest,
        relative: str,
    ) -> str:
        """Read one related file from the exact state selected for review."""
        _reject_unsafe_changed_path(relative)
        if request.review_scope == "uncommitted":
            return self._working_tree_file(root, relative)
        if request.review_scope == "staged":
            return self._index_file(root, relative)
        return self.file_at_ref(root, request.head_ref or "HEAD", relative)

    def reviewable_paths(
        self,
        root: Path,
        request: ReviewRequest,
    ) -> tuple[str, ...]:
        """Return text paths available from the exact state selected for review."""
        if request.review_scope == "commit_range":
            result = _run_git(
                root,
                (
                    "ls-tree",
                    "-r",
                    "--name-only",
                    request.head_ref or "HEAD",
                ),
                check=False,
            )
        else:
            args = ["ls-files", "--cached"]
            if request.review_scope == "uncommitted":
                args.extend(("--others", "--exclude-standard"))
            result = _run_git(root, tuple(args), check=False)
        if result.returncode != 0:
            return ()
        paths: list[str] = []
        for line in result.stdout.splitlines():
            relative = line.strip().replace("\\", "/")
            if not relative or not _is_reviewable_text_path(relative):
                continue
            try:
                _reject_unsafe_changed_path(relative)
            except ReviewInputError:
                continue
            paths.append(relative)
        return tuple(dict.fromkeys(paths))

    def _is_git_worktree(self, root: Path) -> bool:
        result = _run_git(
            root,
            ("rev-parse", "--is-inside-work-tree"),
            check=False,
        )
        return result.returncode == 0 and result.stdout.strip() == "true"

    def _diff(self, root: Path, request: ReviewRequest) -> str:
        if request.review_scope == "uncommitted":
            args = (
                "diff",
                "HEAD",
                "--no-ext-diff",
                "--src-prefix=a/",
                "--dst-prefix=b/",
            )
        elif request.review_scope == "staged":
            args = (
                "diff",
                "--cached",
                "--no-ext-diff",
                "--src-prefix=a/",
                "--dst-prefix=b/",
            )
        else:
            args = (
                "diff",
                "--no-ext-diff",
                "--src-prefix=a/",
                "--dst-prefix=b/",
                f"{request.base_ref}..{request.head_ref}",
            )
        result = _run_git(root, args)
        return result.stdout

    def _changed_files(
        self,
        root: Path,
        request: ReviewRequest,
        diff: str,
    ) -> tuple[ChangedFile, ...]:
        if request.review_scope == "uncommitted":
            numstat_args = ("diff", "HEAD", "--numstat", "--no-ext-diff")
            status_args = ("diff", "HEAD", "--name-status", "--no-ext-diff")
        elif request.review_scope == "staged":
            numstat_args = (
                "diff",
                "--cached",
                "--numstat",
                "--no-ext-diff",
            )
            status_args = (
                "diff",
                "--cached",
                "--name-status",
                "--no-ext-diff",
            )
        else:
            numstat_args = (
                "diff",
                "--numstat",
                "--no-ext-diff",
                f"{request.base_ref}..{request.head_ref}",
            )
            status_args = (
                "diff",
                "--name-status",
                "--no-ext-diff",
                f"{request.base_ref}..{request.head_ref}",
            )
        numstat = _run_git(root, numstat_args).stdout
        name_status = _run_git(root, status_args).stdout
        if request.review_scope == "uncommitted":
            untracked = self._untracked_files(root)
            numstat = numstat + _untracked_numstat(root, untracked)
            name_status = name_status + _untracked_name_status(untracked)
        additions, deletions = _parse_numstat(numstat)
        status_paths = _parse_name_status(name_status)
        diff_paths = _paths_from_diff(diff)
        changed: list[ChangedFile] = []
        seen: set[str] = set()
        for path, status, old_path in (*status_paths, *diff_paths):
            if path in seen:
                continue
            seen.add(path)
            _reject_unsafe_changed_path(path)
            if old_path:
                _reject_unsafe_changed_path(old_path)
            add_count, delete_count = additions.get(path, 0), deletions.get(path, 0)
            changed.append(
                ChangedFile(
                    path=path,
                    old_path=old_path,
                    status=status,
                    additions=add_count,
                    deletions=delete_count,
                    is_python=path.endswith(".py"),
                    is_test=_is_test_path(path),
                    is_config=_is_config_path(path),
                    is_data=_is_data_path(path),
                    is_sensitive=Path(path).name in _SENSITIVE_FILE_NAMES,
                )
            )
        return tuple(changed)

    def _index_file(self, root: Path, relative: str) -> str:
        validate_relative_path(relative)
        result = _run_git(root, ("show", f":{relative}"), check=False)
        if result.returncode != 0:
            return ""
        return redacted_text(result.stdout)

    def _working_tree_file(self, root: Path, relative: str) -> str:
        _reject_unsafe_changed_path(relative)
        path = (root / relative).resolve(strict=False)
        try:
            path.relative_to(root)
        except ValueError as error:
            raise GitDiffError("Changed file path escapes the project directory.") from error
        if not path.exists() or not path.is_file():
            return ""
        if not _is_reviewable_text_path(relative):
            return ""
        try:
            return redacted_text(path.read_text(encoding="utf-8"))
        except UnicodeDecodeError:
            return ""

    def _untracked_files(self, root: Path) -> tuple[str, ...]:
        result = _run_git(
            root,
            ("ls-files", "--others", "--exclude-standard"),
            check=False,
        )
        if result.returncode != 0:
            return ()
        paths: list[str] = []
        for line in result.stdout.splitlines():
            relative = line.strip()
            if not relative:
                continue
            _reject_unsafe_changed_path(relative)
            path = root / relative
            if path.is_file() and _is_reviewable_text_path(relative):
                paths.append(relative)
        return tuple(sorted(paths))

    def _untracked_diff(self, root: Path) -> str:
        chunks: list[str] = []
        for relative in self._untracked_files(root):
            content = self._working_tree_file(root, relative)
            chunks.append(f"diff --git a/{relative} b/{relative}\n")
            chunks.append("new file mode 100644\n")
            chunks.append("--- /dev/null\n")
            chunks.append(f"+++ b/{relative}\n")
            for line in content.splitlines():
                chunks.append("+" + line + "\n")
        return "".join(chunks)


def _run_git(
    root: Path,
    args: tuple[str, ...],
    *,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        ["git", "-C", str(root), *args],
        stdin=subprocess.DEVNULL,
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        env=_non_interactive_git_environment(),
    )
    if check and result.returncode != 0:
        raise GitDiffError(
            "Git command failed while collecting read-only review evidence: "
            + redacted_text(result.stderr.strip() or result.stdout.strip())
        )
    return result


def _parse_numstat(output: str) -> tuple[dict[str, int], dict[str, int]]:
    additions: dict[str, int] = {}
    deletions: dict[str, int] = {}
    for line in output.splitlines():
        columns = line.split("\t")
        if len(columns) < 3 or not columns[0].isdigit() or not columns[1].isdigit():
            continue
        path = _normalize_numstat_path(columns[-1])
        additions[path] = int(columns[0])
        deletions[path] = int(columns[1])
    return additions, deletions


def _parse_name_status(
    output: str,
) -> tuple[tuple[str, ChangedFileStatus, str | None], ...]:
    changed: list[tuple[str, ChangedFileStatus, str | None]] = []
    for line in output.splitlines():
        columns = line.split("\t")
        if not columns:
            continue
        status_code = columns[0]
        if status_code.isdigit() or status_code == "-":
            continue
        status = _status_from_code(status_code)
        if not status:
            continue
        if status in {"renamed", "copied"} and len(columns) >= 3:
            changed.append((columns[2], status, columns[1]))
        elif len(columns) >= 2:
            changed.append((columns[1], status, None))
    return tuple(changed)


def _paths_from_diff(
    diff: str,
) -> tuple[tuple[str, ChangedFileStatus, str | None], ...]:
    paths: list[tuple[str, ChangedFileStatus, str | None]] = []
    current_old: str | None = None
    current_new: str | None = None
    for line in diff.splitlines():
        if line.startswith("--- "):
            current_old = _diff_path(line[4:])
        elif line.startswith("+++ "):
            current_new = _diff_path(line[4:])
            if current_new:
                status: ChangedFileStatus = "modified"
                if current_old is None:
                    status = "added"
                paths.append((current_new, status, current_old))
    return tuple(paths)


def _diff_path(raw_path: str) -> str | None:
    value = raw_path.strip()
    if value == "/dev/null":
        return None
    if value.startswith("a/") or value.startswith("b/"):
        value = value[2:]
    return value


def _status_from_code(value: str) -> ChangedFileStatus | None:
    first = value[:1]
    if first == "A":
        return "added"
    if first == "M":
        return "modified"
    if first == "D":
        return "deleted"
    if first == "R":
        return "renamed"
    if first == "C":
        return "copied"
    return None


def _normalize_numstat_path(value: str) -> str:
    match = re.match(r"\{(.+?) => (.+?)\}", value)
    if match:
        return match.group(2)
    if " => " in value:
        return value.rsplit(" => ", 1)[1]
    return value


def _untracked_numstat(root: Path, paths: tuple[str, ...]) -> str:
    lines: list[str] = []
    for relative in paths:
        path = root / relative
        try:
            line_count = len(path.read_text(encoding="utf-8").splitlines())
        except UnicodeDecodeError:
            continue
        lines.append(f"{line_count}\t0\t{relative}")
    return ("\n" + "\n".join(lines) + "\n") if lines else ""


def _untracked_name_status(paths: tuple[str, ...]) -> str:
    if not paths:
        return ""
    return "\n" + "\n".join(f"A\t{path}" for path in paths) + "\n"


def _reject_unsafe_changed_path(relative: str) -> None:
    validate_relative_path(relative)
    if Path(relative).name in _SENSITIVE_FILE_NAMES:
        raise ReviewInputError(
            "Changed diff includes a protected sensitive file that will not be sent to Hy3."
        )
    if any(part in _IGNORED_DIRECTORY_NAMES for part in Path(relative).parts):
        raise ReviewInputError(
            "Changed diff includes a protected directory that will not be reviewed."
        )


def _file_digests(root: Path) -> dict[str, str]:
    import hashlib

    digests: dict[str, str] = {}
    # Evidence excludes caches and dependency trees, but the read-only boundary
    # must still notice a confirmed command writing inside those directories.
    for current_root, directory_names, file_names in os.walk(root):
        directory_names[:] = sorted(name for name in directory_names if name != ".git")
        current = Path(current_root)
        for file_name in sorted(file_names):
            path = current / file_name
            if path.is_symlink():
                continue
            relative = path.relative_to(root)
            try:
                if path.name in _SENSITIVE_FILE_NAMES:
                    stat = path.stat()
                    content = f"metadata:{stat.st_size}:{stat.st_mtime_ns}".encode()
                else:
                    content = path.read_bytes()
            except OSError:
                continue
            digests[os.fspath(relative).replace("\\", "/")] = hashlib.sha256(
                content
            ).hexdigest()
    return digests


def _is_test_path(path: str) -> bool:
    parts = Path(path).parts
    return path.endswith("_test.py") or path.startswith("test_") or "tests" in parts


def _is_config_path(path: str) -> bool:
    return Path(path).suffix.lower() in _CONFIG_SUFFIXES or Path(path).name in {
        "requirements.txt",
        "Dockerfile",
        "Makefile",
    }


def _is_data_path(path: str) -> bool:
    return Path(path).suffix.lower() in _DATA_SUFFIXES


def _is_reviewable_text_path(path: str) -> bool:
    return Path(path).suffix.lower() in _REVIEWABLE_TEXT_SUFFIXES or Path(path).name in {
        "requirements.txt",
        "Dockerfile",
        "Makefile",
    }


def _is_ignored_status_line(line: str) -> bool:
    path_text = line[3:] if len(line) > 3 else line
    if " -> " in path_text:
        path_text = path_text.rsplit(" -> ", 1)[1]
    path = Path(path_text.strip())
    return any(part in _IGNORED_DIRECTORY_NAMES for part in path.parts) or any(
        part.endswith(".egg-info") for part in path.parts
    )


def _non_interactive_git_environment() -> dict[str, str]:
    """Prevent Git helpers from waiting for terminal input in an MCP process."""
    environment = os.environ.copy()
    environment.update(
        {
            "GCM_INTERACTIVE": "Never",
            "GIT_PAGER": "cat",
            "GIT_TERMINAL_PROMPT": "0",
            "PAGER": "cat",
        }
    )
    return environment
