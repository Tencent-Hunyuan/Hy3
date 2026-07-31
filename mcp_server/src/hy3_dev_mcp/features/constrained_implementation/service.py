"""Complete contract-confirmed constrained implementation workflow."""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path

from hy3_dev_mcp.features.constrained_implementation.contract_store import (
    ContractStore,
    ContractStoreError,
)
from hy3_dev_mcp.features.constrained_implementation.hy3_implementation import (
    ImplementationAnalysisError,
    ImplementationAnalyzer,
)
from hy3_dev_mcp.features.constrained_implementation.redaction import redacted_text
from hy3_dev_mcp.features.constrained_implementation.schemas import (
    ChangeContract,
    ImplementationReport,
    ImplementationRequest,
    ValidationIssue,
    resolve_project_path,
)
from hy3_dev_mcp.features.constrained_implementation.validators import (
    build_constraint_evidence,
    validate_contract,
    validate_proposed_edits,
    validate_workspace_change,
)
from hy3_dev_mcp.features.constrained_implementation.workspace import (
    ProjectWorkspace,
    WorkspaceError,
)


class ConstrainedImplementationError(RuntimeError):
    """Raised when the confirmed implementation cannot be completed safely."""


@dataclass(frozen=True)
class ContractReview:
    """The response returned before any project file is changed."""

    status: str
    contract: ChangeContract
    contract_id: str | None
    issues: tuple[ValidationIssue, ...]

    def to_dict(self) -> dict[str, object]:
        return {
            "status": self.status,
            "contract_id": self.contract_id,
            "contract": self.contract.to_dict(),
            "issues": [issue.to_dict() for issue in self.issues],
            "message": (
                "Review the contract_id, then call again with confirm=true."
                if self.status == "confirmation_required"
                else (
                    "The contract has ambiguity, conflict, or validation issues; "
                    "revise the request and compile again. No project files were written."
                )
            ),
        }


class ConstrainedImplementationService:
    """Compile, confirm, implement, validate, and repair one change contract."""

    def __init__(
        self,
        analyzer: ImplementationAnalyzer,
        contract_store: ContractStore,
    ) -> None:
        self._analyzer = analyzer
        self._contract_store = contract_store

    def handle(
        self,
        request: ImplementationRequest,
    ) -> ContractReview | ImplementationReport:
        """Compile a contract or execute a previously confirmed contract."""
        if not request.confirm:
            workspace = ProjectWorkspace.from_user_path(
                resolve_project_path(request.project_path)
            )
            return self._compile_contract(request, workspace)
        return self._execute_confirmed_contract(request)

    def _compile_contract(
        self,
        request: ImplementationRequest,
        workspace: ProjectWorkspace,
    ) -> ContractReview:
        inventory = workspace.inventory()
        contract = self._analyzer.compile_contract(
            request=request.request,
            constraints=request.constraints,
            inventory=inventory,
        )
        contract, runtime_issues = _contract_with_explicit_runtime_checks(
            contract,
            request,
        )
        issues = (*runtime_issues, *validate_contract(contract, inventory))
        dynamic_paths = workspace.dynamic_usage_paths(contract.allowed_files)
        if dynamic_paths:
            issues = (
                *issues,
                ValidationIssue(
                    check="dynamic_python",
                    message=(
                        "Allowed files already use dynamic Python behavior that the "
                        "first implementation cannot safely verify."
                    ),
                    paths=dynamic_paths,
                ),
            )
        if contract.ambiguities or contract.conflicts or issues:
            return ContractReview(
                status="contract_review_required",
                contract=contract,
                contract_id=None,
                issues=issues,
            )

        contract_id = self._contract_store.save(
            contract=contract,
            project_root=str(workspace.root),
            inventory=inventory,
            snapshot=workspace.snapshot(),
            git_status=workspace.git_status(),
        )
        return ContractReview(
            status="confirmation_required",
            contract=contract,
            contract_id=contract_id,
            issues=(),
        )

    def _execute_confirmed_contract(
        self,
        request: ImplementationRequest,
    ) -> ImplementationReport:
        requested_project_root = _resolved_project_root(request.project_path)
        try:
            pending = self._contract_store.consume(
                request.contract_id or "",
                requested_project_root,
            )
        except ContractStoreError as error:
            raise ConstrainedImplementationError(str(error)) from error
        try:
            workspace = ProjectWorkspace.from_user_path(pending.project_root)
        except WorkspaceError as error:
            raise ConstrainedImplementationError(str(error)) from error

        if (
            not workspace.matches_snapshot(pending.snapshot)
            or workspace.git_status() != pending.git_status
        ):
            raise ConstrainedImplementationError(
                "Project files or Git status changed after contract compilation. "
                "Recompile and confirm a new contract; no generated edits were applied."
            )

        self._validate_confirmed_runtime_contract(request, pending.contract)
        before = pending.snapshot
        before_signatures = workspace.public_signatures()
        before_imports = workspace.imports_by_file()
        git_status_before = pending.git_status
        source_context = workspace.context_for_files(pending.contract.allowed_files)
        previous_issues: tuple[ValidationIssue, ...] = ()
        previous_changed_paths: tuple[str, ...] = ()

        for attempt in range(1, 4):
            attempt_snapshot = workspace.snapshot()
            try:
                edits = self._analyzer.generate_edits(
                    contract=pending.contract,
                    source_context=source_context,
                    issues=previous_issues,
                    attempt=attempt,
                )
                issues = validate_proposed_edits(edits, pending.contract)
                if not issues:
                    workspace.apply_edits(
                        edits=edits,
                        allowed_files=pending.contract.allowed_files,
                        allow_new_files=pending.contract.allow_new_files,
                    )
                    runtime_snapshot = workspace.snapshot()
                    try:
                        issues = validate_workspace_change(
                            workspace=workspace,
                            before=before,
                            before_signatures=before_signatures,
                            before_imports=before_imports,
                            contract=pending.contract,
                            inventory=pending.inventory,
                            smoke_test_command=(
                                pending.contract.smoke_test_command or None
                            ),
                            expected_output_paths=(
                                pending.contract.expected_output_paths
                            ),
                            expected_output_text=(
                                pending.contract.expected_output_text
                            ),
                        )
                    finally:
                        workspace.restore(runtime_snapshot)
            except (ImplementationAnalysisError, WorkspaceError) as error:
                issues = (
                    ValidationIssue(
                        check="change_application",
                        message=str(error),
                    ),
                )

            changed_paths = workspace.changed_paths(before)
            targeted_issues = _validate_targeted_repair(
                attempt=attempt,
                previous_issues=previous_issues,
                previous_changed_paths=previous_changed_paths,
                changed_paths=changed_paths,
            )
            if targeted_issues:
                issues = (*issues, *targeted_issues)
            if not issues and changed_paths:
                return ImplementationReport(
                    status="implemented",
                    contract_id=request.contract_id or "",
                    contract=pending.contract,
                    attempts=attempt,
                    diff=redacted_text(workspace.unified_diff(before, changed_paths)),
                    changed_files=changed_paths,
                    validation_issues=(),
                    constraint_evidence=build_constraint_evidence(
                        pending.contract,
                        changed_paths,
                        (),
                        pending.contract.smoke_test_command or None,
                    ),
                    git_status_before=git_status_before,
                    git_status_after=workspace.git_status(),
                )

            workspace.restore(attempt_snapshot)
            if changed_paths and not targeted_issues:
                previous_changed_paths = changed_paths
            previous_issues = _redact_issues(
                issues
                or (
                    ValidationIssue(
                        check="change_application",
                        message="Hy3 returned no effective file changes.",
                    ),
                )
            )

        workspace.restore(before)
        return ImplementationReport(
            status="implementation_failed",
            contract_id=request.contract_id or "",
            contract=pending.contract,
            attempts=3,
            diff="",
            changed_files=(),
            validation_issues=previous_issues,
            constraint_evidence=build_constraint_evidence(
                pending.contract,
                (),
                previous_issues,
                pending.contract.smoke_test_command or None,
            ),
            git_status_before=git_status_before,
            git_status_after=workspace.git_status(),
        )

    def _validate_confirmed_runtime_contract(
        self,
        request: ImplementationRequest,
        contract: ChangeContract,
    ) -> None:
        if request.smoke_test_command and (
            tuple(request.smoke_test_command) != contract.smoke_test_command
        ):
            raise ConstrainedImplementationError(
                "smoke_test_command must match the user-confirmed change contract."
            )
        if request.expected_output_paths and (
            tuple(request.expected_output_paths) != contract.expected_output_paths
        ):
            raise ConstrainedImplementationError(
                "expected_output_paths must match the user-confirmed change contract."
            )
        if request.expected_output_text and (
            tuple(request.expected_output_text) != contract.expected_output_text
        ):
            raise ConstrainedImplementationError(
                "expected_output_text must match the user-confirmed change contract."
            )


def _contract_with_explicit_runtime_checks(
    contract: ChangeContract,
    request: ImplementationRequest,
) -> tuple[ChangeContract, tuple[ValidationIssue, ...]]:
    """Fold explicit MCP parameters into the user-confirmable contract."""
    issues: list[ValidationIssue] = []
    updated = contract
    if contract.smoke_test_command and not request.smoke_test_command:
        issues.append(
            ValidationIssue(
                check="contract_runtime",
                message=(
                    "Hy3 produced a smoke_test_command, but smoke tests must be "
                    "provided explicitly by the MCP caller before confirmation."
                ),
            )
        )
    if (
        contract.expected_output_paths
        or contract.expected_output_text
        or contract.allow_output_files
    ) and not (request.expected_output_paths or request.expected_output_text):
        issues.append(
            ValidationIssue(
                check="contract_runtime",
                message=(
                    "Hy3 produced output contract checks, but output checks must be "
                    "provided explicitly by the MCP caller before confirmation."
                ),
            )
        )

    if request.smoke_test_command:
        if (
            contract.smoke_test_command
            and contract.smoke_test_command != request.smoke_test_command
        ):
            issues.append(
                ValidationIssue(
                    check="contract_runtime",
                    message=(
                        "Hy3 produced a smoke_test_command that does not match "
                        "the explicit MCP parameter. Recompile after confirming "
                        "which command should be part of the contract."
                    ),
                )
            )
        updated = replace(
            updated,
            allow_smoke_test=True,
            smoke_test_command=tuple(request.smoke_test_command),
        )

    if request.expected_output_paths or request.expected_output_text:
        if (
            contract.expected_output_paths
            and contract.expected_output_paths != request.expected_output_paths
        ):
            issues.append(
                ValidationIssue(
                    check="contract_runtime",
                    message=(
                        "Hy3 produced expected_output_paths that do not match "
                        "the explicit MCP parameter."
                    ),
                )
            )
        if (
            contract.expected_output_text
            and contract.expected_output_text != request.expected_output_text
        ):
            issues.append(
                ValidationIssue(
                    check="contract_runtime",
                    message=(
                        "Hy3 produced expected_output_text that does not match "
                        "the explicit MCP parameter."
                    ),
                )
            )
        updated = replace(
            updated,
            allow_output_files=True,
            expected_output_paths=tuple(request.expected_output_paths),
            expected_output_text=tuple(request.expected_output_text),
        )

    return updated, tuple(issues)


def _validate_targeted_repair(
    attempt: int,
    previous_issues: tuple[ValidationIssue, ...],
    previous_changed_paths: tuple[str, ...],
    changed_paths: tuple[str, ...],
) -> tuple[ValidationIssue, ...]:
    """Keep retries focused on files already touched by the prior failed candidate."""
    if attempt <= 1 or not previous_changed_paths or not changed_paths:
        return ()

    if set(changed_paths).issubset(set(previous_changed_paths)):
        return ()
    if (
        len(changed_paths) == 1
        and len(previous_changed_paths) == 1
        and _previous_failure_allows_single_path_swap(previous_issues)
    ):
        return ()
    expanded_paths = tuple(sorted(set(changed_paths) - set(previous_changed_paths)))
    return (
        ValidationIssue(
            check="targeted_repair",
            message=(
                "A repair attempt changed files that were not part of the previous "
                "failed candidate; retries must address deterministic failures "
                "without expanding the edit path set."
            ),
            paths=expanded_paths,
        ),
    )


def _previous_failure_allows_single_path_swap(
    previous_issues: tuple[ValidationIssue, ...],
) -> bool:
    path_related_checks = {
        "change_application",
        "change_scope",
        "dependency_policy",
        "forbidden_files",
        "imports",
    }
    return any(issue.check in path_related_checks for issue in previous_issues)


def _redact_issues(
    issues: tuple[ValidationIssue, ...],
) -> tuple[ValidationIssue, ...]:
    return tuple(
        ValidationIssue(
            check=issue.check,
            message=redacted_text(issue.message),
            paths=issue.paths,
        )
        for issue in issues
    )


def _resolved_project_root(project_path: str) -> str | None:
    """Resolve an optional confirmation path without defaulting to server cwd."""
    if not project_path.strip():
        return None
    return str(Path(project_path).expanduser().resolve())
