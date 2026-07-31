"""Python project inventory, snapshots, and safe scoped file updates."""

from __future__ import annotations

import ast
import builtins
import difflib
import hashlib
import os
import re
import subprocess
import sys
from fnmatch import fnmatch
from dataclasses import dataclass
from pathlib import Path

from hy3_dev_mcp.features.constrained_implementation.redaction import redacted_text
from hy3_dev_mcp.features.constrained_implementation.schemas import (
    FileEdit,
    ImplementationInputError,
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
_SUPPORTED_FILE_NAMES = {"pyproject.toml", "requirements.txt", "setup.cfg"}
_SUPPORTED_DOCUMENT_SUFFIXES = {".md", ".rst", ".txt"}
_DYNAMIC_CALLS = {
    "eval",
    "exec",
    "getattr",
    "globals",
    "locals",
    "setattr",
    "vars",
    "__import__",
}
_DYNAMIC_MODULE_CALLS = {
    "importlib": {"import_module"},
    "pkgutil": {"get_importer", "iter_importers", "iter_modules", "walk_packages"},
}


class WorkspaceError(RuntimeError):
    """Raised when a project workspace cannot be safely inspected or changed."""


@dataclass(frozen=True)
class FileState:
    """One file's content state retained only in process memory."""

    content: bytes
    digest: str


@dataclass(frozen=True)
class WorkspaceSnapshot:
    """A bounded, restorable project snapshot."""

    files: dict[str, FileState]


@dataclass(frozen=True)
class ProjectInventory:
    """Read-only project information safe to use during contract compilation."""

    files: tuple[str, ...]
    dependencies: tuple[str, ...]
    public_symbols: tuple[str, ...]
    test_commands: tuple[tuple[str, ...], ...]

    def to_prompt_payload(self) -> dict[str, object]:
        return {
            "files": list(self.files),
            "dependencies": list(self.dependencies),
            "public_symbols": list(self.public_symbols),
            "test_commands": [list(command) for command in self.test_commands],
        }


class ProjectWorkspace:
    """Operate only inside one user-selected Python project directory."""

    def __init__(self, root: Path) -> None:
        self.root = root

    @classmethod
    def from_user_path(cls, project_path: str) -> "ProjectWorkspace":
        root = Path(project_path).expanduser().resolve()
        if not root.is_dir():
            raise WorkspaceError("project_path must be an existing directory.")
        workspace = cls(root)
        if not any(workspace._iter_project_files("*.py")):
            raise WorkspaceError(
                "The first implementation version supports Python projects only."
            )
        workspace.git_status()
        return workspace

    def inventory(self) -> ProjectInventory:
        """Collect project metadata without sending file bodies to a model."""
        files = tuple(self._relative_path(path) for path in self._iter_project_files("*"))
        dependencies = tuple(sorted(self._declared_dependencies()))
        public_symbols = tuple(sorted(self.public_signatures()))
        return ProjectInventory(
            files=files,
            dependencies=dependencies,
            public_symbols=public_symbols,
            test_commands=self._detected_test_commands(files),
        )

    def snapshot(self) -> WorkspaceSnapshot:
        """Capture an in-memory snapshot for scope checks and rollback."""
        files: dict[str, FileState] = {}
        for path in self._iter_project_files("*"):
            content = path.read_bytes()
            relative = self._relative_path(path)
            files[relative] = FileState(
                content=content,
                digest=hashlib.sha256(content).hexdigest(),
            )
        return WorkspaceSnapshot(files=files)

    def matches_snapshot(self, snapshot: WorkspaceSnapshot) -> bool:
        """Return whether every tracked file remains exactly unchanged."""
        current = self.snapshot()
        if current.files.keys() != snapshot.files.keys():
            return False
        return all(
            current.files[path].digest == snapshot.files[path].digest
            for path in snapshot.files
        )

    def changed_paths(self, before: WorkspaceSnapshot) -> tuple[str, ...]:
        """Return created, removed, and content-changed paths since a snapshot."""
        after = self.snapshot()
        paths = set(before.files) | set(after.files)
        return tuple(
            sorted(
                path
                for path in paths
                if path not in before.files
                or path not in after.files
                or before.files[path].digest != after.files[path].digest
            )
        )

    def restore(self, snapshot: WorkspaceSnapshot) -> None:
        """Restore a pre-attempt snapshot after a rejected generated change."""
        current = self.snapshot()
        for relative in sorted(set(current.files) - set(snapshot.files), reverse=True):
            path = self._path_for_relative(relative)
            path.unlink()
        for relative, state in snapshot.files.items():
            path = self._path_for_relative(relative)
            path.parent.mkdir(parents=True, exist_ok=True)
            if not path.exists() or path.read_bytes() != state.content:
                path.write_bytes(state.content)

    def apply_edits(
        self,
        edits: tuple[FileEdit, ...],
        allowed_files: tuple[str, ...],
        allow_new_files: bool,
    ) -> None:
        """Apply complete file replacements only after contract scope validation."""
        if not edits:
            raise WorkspaceError("Hy3 returned no file edits.")
        seen: set[str] = set()
        for edit in edits:
            if edit.path in seen:
                raise WorkspaceError(
                    f"Hy3 returned multiple edits for the same file: {edit.path}"
                )
            seen.add(edit.path)
            path = self._path_for_relative(edit.path)
            if edit.path not in allowed_files:
                raise WorkspaceError(
                    f"Hy3 attempted to edit a file outside the allowed scope: {edit.path}"
                )
            if not path.exists() and not allow_new_files:
                raise WorkspaceError(
                    f"Hy3 attempted to create a file without permission: {edit.path}"
                )
            if not _is_supported_change_path(edit.path):
                raise WorkspaceError(
                    "The first implementation version only changes Python files, "
                    "Python project configuration files, and approved UTF-8 text "
                    f"documentation: {edit.path}"
                )

        for edit in edits:
            path = self._path_for_relative(edit.path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(edit.content, encoding="utf-8", newline="\n")

    def context_for_files(self, paths: tuple[str, ...]) -> dict[str, str]:
        """Read redacted source context for files a contract permits."""
        context: dict[str, str] = {}
        for relative in paths:
            path = self._path_for_relative(relative)
            if not path.exists() or not path.is_file():
                continue
            try:
                text = _read_utf8_text(path)
            except UnicodeDecodeError as error:
                raise WorkspaceError(
                    f"Allowed file is not UTF-8 text: {relative}"
                ) from error
            redacted = _redact_sensitive_text(text)
            context[relative] = redacted
        return context

    def file_path(self, relative: str) -> Path:
        """Resolve one safe project-relative file path."""
        return self._path_for_relative(relative)

    def public_signatures(self) -> dict[str, str]:
        """Return public functions, classes, and methods with AST signatures."""
        signatures: dict[str, str] = {}
        for path in self._iter_project_files("*.py"):
            relative = self._relative_path(path)
            try:
                tree = ast.parse(_read_utf8_text(path), filename=relative)
            except (SyntaxError, UnicodeDecodeError) as error:
                raise WorkspaceError(
                    f"Cannot collect public signatures from {relative}: {error}"
                ) from error
            module_name = relative[:-3].replace("/", ".").replace("\\", ".")
            for node in tree.body:
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    if not node.name.startswith("_"):
                        signatures[f"{module_name}.{node.name}"] = _function_signature(node)
                elif isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
                    signatures[f"{module_name}.{node.name}"] = _class_signature(node)
                    for member in node.body:
                        if isinstance(member, (ast.FunctionDef, ast.AsyncFunctionDef)):
                            if not member.name.startswith("_"):
                                signatures[
                                    f"{module_name}.{node.name}.{member.name}"
                                ] = _function_signature(member)
        return signatures

    def imports_by_file(self) -> dict[str, set[str]]:
        """Collect imported root modules for each Python source file."""
        imports: dict[str, set[str]] = {}
        for path in self._iter_project_files("*.py"):
            relative = self._relative_path(path)
            try:
                tree = ast.parse(_read_utf8_text(path), filename=relative)
            except (SyntaxError, UnicodeDecodeError) as error:
                raise WorkspaceError(
                    f"Cannot inspect imports from {relative}: {error}"
                ) from error
            roots: set[str] = set()
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    roots.update(alias.name.split(".", 1)[0] for alias in node.names)
                elif isinstance(node, ast.ImportFrom) and node.module:
                    roots.add(node.module.split(".", 1)[0])
            imports[relative] = roots
        return imports

    def declared_dependencies(self) -> set[str]:
        """Return dependencies currently declared by project metadata."""
        return self._declared_dependencies()

    def dynamic_usage_paths(self, paths: tuple[str, ...]) -> tuple[str, ...]:
        """Find dynamic Python behavior that the first implementation cannot verify."""
        dynamic_paths: list[str] = []
        for relative in paths:
            if not relative.endswith(".py"):
                continue
            path = self._path_for_relative(relative)
            if not path.exists():
                continue
            try:
                tree = ast.parse(_read_utf8_text(path), filename=relative)
            except (SyntaxError, UnicodeDecodeError):
                continue
            if _uses_dynamic_behavior(tree):
                dynamic_paths.append(relative)
        return tuple(sorted(dynamic_paths))

    def unresolved_calls(self, paths: tuple[str, ...]) -> dict[str, tuple[str, ...]]:
        """Return suspicious unqualified calls in changed files."""
        known_global_names = self.project_symbol_names()
        unresolved: dict[str, tuple[str, ...]] = {}
        for relative in paths:
            if not relative.endswith(".py"):
                continue
            path = self._path_for_relative(relative)
            if not path.exists():
                continue
            try:
                tree = ast.parse(_read_utf8_text(path), filename=relative)
            except (SyntaxError, UnicodeDecodeError):
                continue
            names = _unresolved_call_names(tree, known_global_names)
            if names:
                unresolved[relative] = tuple(sorted(names))
        return unresolved

    def invalid_local_references(
        self,
        paths: tuple[str, ...],
    ) -> dict[str, tuple[str, ...]]:
        """Find imports or module attributes absent from local project modules."""
        exports = self._module_exports()
        invalid: dict[str, set[str]] = {}
        for relative in paths:
            if not relative.endswith(".py"):
                continue
            path = self._path_for_relative(relative)
            if not path.exists():
                continue
            try:
                tree = ast.parse(_read_utf8_text(path), filename=relative)
            except (SyntaxError, UnicodeDecodeError):
                continue
            aliases: dict[str, str] = {}
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        module = alias.name
                        if module in exports:
                            aliases[alias.asname or module.split(".", 1)[0]] = module
                elif isinstance(node, ast.ImportFrom) and node.module in exports:
                    module_exports = exports[node.module]
                    for alias in node.names:
                        if alias.name != "*" and alias.name not in module_exports:
                            invalid.setdefault(relative, set()).add(
                                f"{node.module}.{alias.name}"
                            )
            for node in ast.walk(tree):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Attribute)
                    and isinstance(node.func.value, ast.Name)
                    and node.func.value.id in aliases
                ):
                    module = aliases[node.func.value.id]
                    if node.func.attr not in exports[module]:
                        invalid.setdefault(relative, set()).add(
                            f"{module}.{node.func.attr}"
                        )
        return {
            path: tuple(sorted(names))
            for path, names in sorted(invalid.items())
        }

    def project_symbol_names(self) -> set[str]:
        """Return all project-defined symbols for internal API validation."""
        names: set[str] = set()
        for path in self._iter_project_files("*.py"):
            relative = self._relative_path(path)
            try:
                tree = ast.parse(_read_utf8_text(path), filename=relative)
            except (SyntaxError, UnicodeDecodeError) as error:
                raise WorkspaceError(
                    f"Cannot collect project symbols from {relative}: {error}"
                ) from error
            names.update(
                node.name
                for node in ast.walk(tree)
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            )
        return names

    def git_status(self) -> tuple[str, ...]:
        """Read Git status with a fixed command, never model-provided shell text."""
        result = subprocess.run(
            ["git", "-C", str(self.root), "status", "--short"],
            stdin=subprocess.DEVNULL,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            env=_non_interactive_git_environment(),
        )
        if result.returncode != 0:
            raise WorkspaceError(
                "project_path must be a Git worktree for constrained implementation."
            )
        return tuple(line for line in result.stdout.splitlines() if line)

    def unified_diff(
        self,
        before: WorkspaceSnapshot,
        changed_paths: tuple[str, ...],
    ) -> str:
        """Build an operation-scoped unified diff from the verified snapshot."""
        after = self.snapshot()
        lines: list[str] = []
        for relative in changed_paths:
            before_text = _decode_snapshot_content(before.files.get(relative))
            after_text = _decode_snapshot_content(after.files.get(relative))
            lines.extend(
                difflib.unified_diff(
                    before_text.splitlines(keepends=True),
                    after_text.splitlines(keepends=True),
                    fromfile=f"a/{relative}",
                    tofile=f"b/{relative}",
                )
            )
        return "".join(lines)

    def _iter_project_files(self, pattern: str) -> tuple[Path, ...]:
        files: list[Path] = []
        for directory, child_directories, child_files in os.walk(
            self.root,
            topdown=True,
            followlinks=False,
        ):
            directory_path = Path(directory)
            child_directories[:] = [
                name
                for name in child_directories
                if name.lower() not in _IGNORED_DIRECTORY_NAMES
                and not (directory_path / name).is_symlink()
            ]
            for name in child_files:
                path = directory_path / name
                if path.is_symlink() or not fnmatch(name, pattern):
                    continue
                relative = path.relative_to(self.root)
                if name.lower() in _SENSITIVE_FILE_NAMES:
                    continue
                files.append(path)
        return tuple(sorted(files))

    def _path_for_relative(self, relative: str) -> Path:
        candidate = self.root / relative
        resolved = candidate.resolve(strict=False)
        try:
            resolved.relative_to(self.root)
        except ValueError as error:
            raise WorkspaceError(
                "Requested file path escapes the user-selected project directory."
            ) from error
        if any(
            part.lower() in _IGNORED_DIRECTORY_NAMES for part in Path(relative).parts
        ):
            raise WorkspaceError("Requested file path is inside a protected directory.")
        if Path(relative).name in _SENSITIVE_FILE_NAMES:
            raise WorkspaceError("Requested file path is a protected sensitive file.")
        return resolved

    def _relative_path(self, path: Path) -> str:
        return os.fspath(path.relative_to(self.root)).replace("\\", "/")

    def _declared_dependencies(self) -> set[str]:
        dependencies: set[str] = set()
        requirements = self.root / "requirements.txt"
        if requirements.is_file():
            for line in _read_utf8_text(requirements).splitlines():
                value = line.strip()
                if value and not value.startswith(("#", "-", ".")):
                    dependencies.add(
                        re.split(r"[<>=!~\[]", value, maxsplit=1)[0].strip()
                    )
        pyproject = self.root / "pyproject.toml"
        if pyproject.is_file():
            try:
                import tomllib

                data = tomllib.loads(_read_utf8_text(pyproject))
            except (ImportError, OSError, ValueError):
                data = {}
            project = data.get("project", {}) if isinstance(data, dict) else {}
            for value in project.get("dependencies", []) if isinstance(project, dict) else []:
                if isinstance(value, str):
                    dependencies.add(
                        re.split(r"[<>=!~\[]", value, maxsplit=1)[0].strip()
                    )
        return {dependency for dependency in dependencies if dependency}

    def _detected_test_commands(
        self,
        files: tuple[str, ...],
    ) -> tuple[tuple[str, ...], ...]:
        if any(path.startswith("tests/") for path in files):
            return ((sys.executable, "-m", "pytest", "-q"),)
        return ()

    def _module_exports(self) -> dict[str, set[str]]:
        modules: dict[str, set[str]] = {}
        for path in self._iter_project_files("*.py"):
            relative = self._relative_path(path)
            module = _module_name(relative)
            if not module:
                continue
            try:
                tree = ast.parse(_read_utf8_text(path), filename=relative)
            except (SyntaxError, UnicodeDecodeError):
                continue
            modules[module] = {
                node.name
                for node in tree.body
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            }
            modules[module].update(
                target.id
                for node in tree.body
                if isinstance(node, (ast.Assign, ast.AnnAssign))
                for target in _assignment_targets(node)
                if isinstance(target, ast.Name)
            )
        return modules


def _is_supported_change_path(relative: str) -> bool:
    path = Path(relative)
    return (
        path.suffix == ".py"
        or path.name in _SUPPORTED_FILE_NAMES
        or path.suffix.lower() in _SUPPORTED_DOCUMENT_SUFFIXES
    )


def _read_utf8_text(path: Path) -> str:
    """Read UTF-8 project text while accepting a Windows UTF-8 BOM."""
    return path.read_text(encoding="utf-8-sig")


def _module_name(relative: str) -> str | None:
    path = Path(relative)
    if path.name == "__init__.py":
        return ".".join(path.parent.parts) or None
    return ".".join(path.with_suffix("").parts)


def _assignment_targets(node: ast.Assign | ast.AnnAssign) -> tuple[ast.expr, ...]:
    if isinstance(node, ast.Assign):
        return tuple(node.targets)
    return (node.target,)


def _function_signature(node: ast.FunctionDef | ast.AsyncFunctionDef) -> str:
    return (
        f"{'async ' if isinstance(node, ast.AsyncFunctionDef) else ''}"
        f"{node.name}{ast.unparse(node.args)}"
        f" -> {ast.unparse(node.returns) if node.returns else 'None'}"
    )


def _class_signature(node: ast.ClassDef) -> str:
    bases = ", ".join(ast.unparse(base) for base in node.bases)
    return f"class {node.name}({bases})"


def _uses_dynamic_behavior(tree: ast.AST) -> bool:
    dynamic_module_aliases = _dynamic_module_aliases(tree)
    if _has_top_level_attribute_assignment(tree):
        return True
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and any(
            alias.name == "*" for alias in node.names
        ):
            return True
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in _DYNAMIC_CALLS:
                return True
            if isinstance(node.func, ast.Subscript):
                return True
            if (
                isinstance(node.func, ast.Attribute)
                and isinstance(node.func.value, ast.Name)
                and node.func.value.id in dynamic_module_aliases
                and node.func.attr
                in _DYNAMIC_MODULE_CALLS[dynamic_module_aliases[node.func.value.id]]
            ):
                return True
    return False


def _has_top_level_attribute_assignment(tree: ast.AST) -> bool:
    for node in tree.body if isinstance(tree, ast.Module) else ():
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)):
            targets = _dynamic_assignment_targets(node)
            if any(isinstance(target, ast.Attribute) for target in targets):
                return True
    return False


def _dynamic_module_aliases(tree: ast.AST) -> dict[str, str]:
    aliases: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_name = alias.name.split(".", 1)[0]
                if root_name in _DYNAMIC_MODULE_CALLS:
                    aliases[alias.asname or root_name] = root_name
    return aliases


def _dynamic_assignment_targets(
    node: ast.Assign | ast.AnnAssign | ast.AugAssign,
) -> tuple[ast.expr, ...]:
    if isinstance(node, ast.Assign):
        return tuple(node.targets)
    if isinstance(node, ast.AnnAssign):
        return (node.target,)
    return (node.target,)


def _unresolved_call_names(tree: ast.AST, known_global_names: set[str]) -> set[str]:
    defined = {
        node.name
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    }
    imported = {
        alias.asname or alias.name.split(".", 1)[0]
        for node in ast.walk(tree)
        if isinstance(node, ast.Import)
        for alias in node.names
    }
    imported.update(
        alias.asname or alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
    )
    assigned = {
        node.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store)
    }
    known = set(dir(builtins)) | defined | imported | assigned | known_global_names
    return {
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id not in known
    }


def _redact_sensitive_text(value: str) -> str:
    return redacted_text(value)


def _decode_snapshot_content(state: FileState | None) -> str:
    if not state:
        return ""
    return state.content.decode("utf-8", errors="replace")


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
