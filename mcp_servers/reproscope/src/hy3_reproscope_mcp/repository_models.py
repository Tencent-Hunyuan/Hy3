"""Structured models for deterministic repository reproducibility audits."""

from __future__ import annotations

from enum import StrEnum
from typing import Literal

from pydantic import Field

from .models import StrictModel, ToolResultBase


class RepositoryFileKind(StrEnum):
    PROJECT_MANIFEST = "project_manifest"
    DEPENDENCY_SPEC = "dependency_spec"
    LOCKFILE = "lockfile"
    PYTHON_SOURCE = "python_source"
    DOCUMENTATION = "documentation"
    ENVIRONMENT_EXAMPLE = "environment_example"
    TEST_CONFIGURATION = "test_configuration"
    OTHER_CONFIGURATION = "other_configuration"


class RepositoryGapSeverity(StrEnum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class RepositoryInspectedFile(StrictModel):
    source_id: str = Field(min_length=1)
    relative_path: str = Field(min_length=1)
    kind: RepositoryFileKind
    content_hash: str = Field(pattern=r"^[0-9a-f]{64}$")
    size_bytes: int = Field(ge=0)
    parsed: bool


class RepositoryDependency(StrictModel):
    name: str = Field(min_length=1)
    constraint: str | None = None
    group: str = Field(default="runtime", min_length=1)
    source_path: str = Field(min_length=1)
    pinned: bool = False


class RepositoryEntrypoint(StrictModel):
    name: str = Field(min_length=1)
    target: str = Field(min_length=1)
    kind: str = Field(min_length=1)
    source_path: str = Field(min_length=1)


class EnvironmentVariableSignal(StrictModel):
    name: str = Field(pattern=r"^[A-Za-z_][A-Za-z0-9_]*$")
    source_paths: list[str] = Field(min_length=1)


class RepositoryAuditGap(StrictModel):
    code: str = Field(min_length=1)
    severity: RepositoryGapSeverity
    message: str = Field(min_length=1)
    remediation: str = Field(min_length=1)


class RepositoryReadinessMetrics(StrictModel):
    metadata_file_count: int = Field(ge=0)
    python_file_count: int = Field(ge=0)
    dependency_count: int = Field(ge=0)
    pinned_dependency_ratio: float = Field(ge=0, le=1)
    has_lockfile: bool
    has_python_requirement: bool
    has_install_instructions: bool
    has_test_configuration: bool
    has_test_instructions: bool
    has_declared_entrypoint: bool
    environment_example_present: bool
    scan_truncated: bool


class RepositoryAuditResult(ToolResultBase):
    repository_root: str = Field(min_length=1)
    summary: str = Field(min_length=1)
    package_managers: list[str] = Field(default_factory=list)
    python_requirement: str | None = None
    dependencies: list[RepositoryDependency] = Field(default_factory=list)
    entrypoints: list[RepositoryEntrypoint] = Field(default_factory=list)
    environment_variables: list[EnvironmentVariableSignal] = Field(default_factory=list)
    install_commands: list[str] = Field(default_factory=list)
    test_commands: list[str] = Field(default_factory=list)
    inspected_files: list[RepositoryInspectedFile] = Field(default_factory=list)
    gaps: list[RepositoryAuditGap] = Field(default_factory=list)
    metrics: RepositoryReadinessMetrics
    executed_repository_code: Literal[False] = False
