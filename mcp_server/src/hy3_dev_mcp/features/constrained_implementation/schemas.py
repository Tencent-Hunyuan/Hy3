"""Data models for the constrained implementation tool."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path, PurePath


class ImplementationInputError(ValueError):
    """Raised when a constrained implementation request is invalid."""


@dataclass(frozen=True)
class ImplementationRequest:
    """One MCP invocation for contract compilation or confirmed execution."""

    request: str
    project_path: str = ""
    constraints: tuple[str, ...] = ()
    contract_id: str | None = None
    confirm: bool = False
    smoke_test_command: tuple[str, ...] | None = None
    expected_output_paths: tuple[str, ...] = ()
    expected_output_text: tuple[tuple[str, tuple[str, ...]], ...] = ()

    def __post_init__(self) -> None:
        if not self.confirm and not self.request.strip():
            raise ImplementationInputError(
                "request is required when compiling a change contract."
            )
        if self.confirm and not self.contract_id:
            raise ImplementationInputError(
                "contract_id is required when confirm is true."
            )
        if self.smoke_test_command is not None and not self.smoke_test_command:
            raise ImplementationInputError(
                "smoke_test_command must contain an executable and arguments."
            )
        _validate_relative_paths(
            self.expected_output_paths,
            "expected_output_paths",
        )
        output_text_paths = tuple(path for path, _ in self.expected_output_text)
        _validate_relative_paths(output_text_paths, "expected_output_text")
        if any(not values for _, values in self.expected_output_text):
            raise ImplementationInputError(
                "expected_output_text entries must contain at least one expected text value."
            )
        if any(
            not value.strip()
            for _, values in self.expected_output_text
            for value in values
        ):
            raise ImplementationInputError(
                "expected_output_text values must not contain empty text."
            )
        if any(not item.strip() for item in self.constraints):
            raise ImplementationInputError("constraints must not contain empty values.")


@dataclass(frozen=True)
class ChangeContract:
    """The user-confirmable, machine-verifiable implementation contract."""

    goal: str
    inputs: tuple[str, ...]
    outputs: tuple[str, ...]
    steps: tuple[str, ...]
    allowed_files: tuple[str, ...]
    forbidden_files: tuple[str, ...]
    allow_new_files: bool
    allow_delete_files: bool
    allow_new_dependencies: bool
    allowed_new_dependencies: tuple[str, ...]
    forbidden_dependencies: tuple[str, ...]
    lock_public_interfaces: bool
    validation_checks: tuple[str, ...]
    allow_dependency_install: bool = False
    allow_smoke_test: bool = False
    smoke_test_command: tuple[str, ...] = ()
    allow_output_files: bool = False
    expected_output_paths: tuple[str, ...] = ()
    expected_output_text: tuple[tuple[str, tuple[str, ...]], ...] = ()
    ambiguities: tuple[str, ...] = ()
    conflicts: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if not self.goal.strip():
            raise ImplementationInputError("Change contract goal must not be empty.")
        if not self.steps and not (self.ambiguities or self.conflicts):
            raise ImplementationInputError(
                "Change contract must contain at least one implementation step."
            )
        if not self.allowed_files and not (self.ambiguities or self.conflicts):
            raise ImplementationInputError(
                "Change contract must name at least one allowed file."
            )
        if not self.validation_checks and not (self.ambiguities or self.conflicts):
            raise ImplementationInputError(
                "Change contract must contain at least one validation check."
            )
        _validate_relative_paths(self.allowed_files, "allowed_files")
        _validate_relative_paths(self.forbidden_files, "forbidden_files")
        overlap = set(self.allowed_files) & set(self.forbidden_files)
        if overlap:
            raise ImplementationInputError(
                "Change contract has files that are both allowed and forbidden: "
                + ", ".join(sorted(overlap))
            )
        if self.allow_delete_files:
            raise ImplementationInputError(
                "File deletion is not supported by the first Python implementation."
            )
        if self.allow_dependency_install:
            raise ImplementationInputError(
                "Dependency installation is not supported by the first Python implementation."
            )
        if self.smoke_test_command and not self.allow_smoke_test:
            raise ImplementationInputError(
                "Change contract cannot name a smoke test while allow_smoke_test is false."
            )
        if (self.expected_output_paths or self.expected_output_text) and (
            not self.allow_output_files
        ):
            raise ImplementationInputError(
                "Change contract cannot name output files while allow_output_files is false."
            )
        if self.allow_output_files and not (
            self.expected_output_paths or self.expected_output_text
        ):
            raise ImplementationInputError(
                "Change contract must name expected output files when allow_output_files is true."
            )
        _validate_relative_paths(
            self.expected_output_paths,
            "expected_output_paths",
        )
        output_text_paths = tuple(path for path, _ in self.expected_output_text)
        _validate_relative_paths(output_text_paths, "expected_output_text")
        if any(not values for _, values in self.expected_output_text):
            raise ImplementationInputError(
                "expected_output_text entries must contain at least one expected text value."
            )
        if any(
            not value.strip()
            for _, values in self.expected_output_text
            for value in values
        ):
            raise ImplementationInputError(
                "expected_output_text values must not contain empty text."
            )

    @property
    def is_ready_for_confirmation(self) -> bool:
        return not self.ambiguities and not self.conflicts

    def to_dict(self) -> dict[str, object]:
        return {
            "goal": self.goal,
            "inputs": list(self.inputs),
            "outputs": list(self.outputs),
            "steps": list(self.steps),
            "allowed_files": list(self.allowed_files),
            "forbidden_files": list(self.forbidden_files),
            "allow_new_files": self.allow_new_files,
            "allow_delete_files": self.allow_delete_files,
            "allow_new_dependencies": self.allow_new_dependencies,
            "allowed_new_dependencies": list(self.allowed_new_dependencies),
            "forbidden_dependencies": list(self.forbidden_dependencies),
            "lock_public_interfaces": self.lock_public_interfaces,
            "validation_checks": list(self.validation_checks),
            "allow_dependency_install": self.allow_dependency_install,
            "allow_smoke_test": self.allow_smoke_test,
            "smoke_test_command": list(self.smoke_test_command),
            "allow_output_files": self.allow_output_files,
            "expected_output_paths": list(self.expected_output_paths),
            "expected_output_text": {
                path: list(values)
                for path, values in self.expected_output_text
            },
            "ambiguities": list(self.ambiguities),
            "conflicts": list(self.conflicts),
        }


@dataclass(frozen=True)
class FileEdit:
    """A complete replacement for one allowed UTF-8 text file."""

    path: str
    content: str

    def __post_init__(self) -> None:
        _validate_relative_paths((self.path,), "file edit path")


@dataclass(frozen=True)
class ValidationIssue:
    """One deterministic contract violation or failed validation."""

    check: str
    message: str
    paths: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "check": self.check,
            "message": self.message,
            "paths": list(self.paths),
        }


@dataclass(frozen=True)
class ConstraintEvidence:
    """Evidence that one confirmed contract constraint passed or failed."""

    requirement: str
    passed: bool
    evidence: str

    def to_dict(self) -> dict[str, object]:
        return {
            "requirement": self.requirement,
            "passed": self.passed,
            "evidence": self.evidence,
        }


@dataclass(frozen=True)
class ImplementationReport:
    """The final result of an accepted constrained implementation attempt."""

    status: str
    contract_id: str
    contract: ChangeContract
    attempts: int
    diff: str
    changed_files: tuple[str, ...]
    validation_issues: tuple[ValidationIssue, ...]
    constraint_evidence: tuple[ConstraintEvidence, ...]
    git_status_before: tuple[str, ...]
    git_status_after: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "status": self.status,
            "contract_id": self.contract_id,
            "contract": self.contract.to_dict(),
            "attempts": self.attempts,
            "diff": self.diff,
            "changed_files": list(self.changed_files),
            "validation_issues": [
                issue.to_dict() for issue in self.validation_issues
            ],
            "constraint_evidence": [
                evidence.to_dict() for evidence in self.constraint_evidence
            ],
            "git_status_before": list(self.git_status_before),
            "git_status_after": list(self.git_status_after),
        }


def _validate_relative_paths(paths: tuple[str, ...], field_name: str) -> None:
    for value in paths:
        path = PurePath(value)
        if not value.strip() or path.is_absolute() or ".." in path.parts:
            raise ImplementationInputError(
                f"{field_name} must contain project-relative paths."
            )


def resolve_project_path(project_path: str) -> str:
    if project_path.strip():
        return project_path
    current = Path.cwd().resolve()
    for candidate in (current, *current.parents):
        if (candidate / ".git").exists():
            return str(candidate)
    raise ImplementationInputError(
        "project_path was not provided and the server cwd is not inside a Git project."
    )
