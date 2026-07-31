"""Deterministic contract checks for constrained Python implementation."""

from __future__ import annotations

import ast
import subprocess
import sys
from pathlib import Path

from hy3_dev_mcp.features.constrained_implementation.redaction import redacted_text
from hy3_dev_mcp.features.constrained_implementation.schemas import (
    ChangeContract,
    ConstraintEvidence,
    FileEdit,
    ValidationIssue,
)
from hy3_dev_mcp.features.constrained_implementation.workspace import (
    ProjectInventory,
    ProjectWorkspace,
    WorkspaceSnapshot,
)

_DANGEROUS_SMOKE_EXECUTABLES = {
    "cmd",
    "cmd.exe",
    "del",
    "erase",
    "pip",
    "pip.exe",
    "pip3",
    "pip3.exe",
    "powershell",
    "pwsh",
    "rm",
    "rmdir",
    "sh",
    "uv",
    "uv.exe",
}
_ALLOWED_SMOKE_EXECUTABLES = {
    "pytest",
    "pytest.exe",
}
_ALLOWED_PYTHON_TEST_MODULES = {"pytest", "unittest"}
_WRITE_CAPABLE_SMOKE_ARGUMENTS = {
    "--basetemp",
    "--cache-clear",
    "--cov",
    "--cov-append",
    "--cov-config",
    "--cov-report",
    "--html",
    "--junitxml",
    "--lf",
    "--last-failed",
    "--log-file",
    "--resultlog",
}
_WRITE_CAPABLE_SMOKE_PREFIXES = (
    "--basetemp=",
    "--cov=",
    "--cov-append=",
    "--cov-config=",
    "--cov-report=",
    "--html=",
    "--junitxml=",
    "--last-failed=",
    "--log-file=",
    "--resultlog=",
)
_WRITE_CAPABLE_SMOKE_OPTIONS = {"cache_dir", "junit_family", "log_file"}


def validate_contract(
    contract: ChangeContract,
    inventory: ProjectInventory,
) -> tuple[ValidationIssue, ...]:
    """Reject contract scope that conflicts with the actual project inventory."""
    issues: list[ValidationIssue] = []
    known_files = set(inventory.files)
    unknown_allowed = sorted(set(contract.allowed_files) - known_files)
    if unknown_allowed and not contract.allow_new_files:
        issues.append(
            ValidationIssue(
                check="contract_scope",
                message=(
                    "Contract permits files that do not exist while allow_new_files "
                    "is false."
                ),
                paths=tuple(unknown_allowed),
            )
        )
    if contract.allowed_new_dependencies and not contract.allow_new_dependencies:
        issues.append(
            ValidationIssue(
                check="dependency_policy",
                message=(
                    "Contract names allowed new dependencies while "
                    "allow_new_dependencies is false."
                ),
            )
        )
    forbidden_allowed = sorted(
        set(contract.forbidden_dependencies) & set(contract.allowed_new_dependencies)
    )
    if forbidden_allowed:
        issues.append(
            ValidationIssue(
                check="dependency_policy",
                message="Contract lists dependencies as both allowed and forbidden.",
                paths=tuple(forbidden_allowed),
            )
        )
    if contract.smoke_test_command:
        smoke_issue = _validate_smoke_test_command(contract.smoke_test_command)
        if smoke_issue:
            issues.append(smoke_issue)
    return tuple(issues)


def validate_workspace_change(
    workspace: ProjectWorkspace,
    before: WorkspaceSnapshot,
    before_signatures: dict[str, str],
    before_imports: dict[str, set[str]],
    contract: ChangeContract,
    inventory: ProjectInventory,
    smoke_test_command: tuple[str, ...] | None,
    expected_output_paths: tuple[str, ...],
    expected_output_text: tuple[tuple[str, tuple[str, ...]], ...],
) -> tuple[ValidationIssue, ...]:
    """Run all deterministic checks after one generated candidate is applied."""
    changed_paths = workspace.changed_paths(before)
    issues: list[ValidationIssue] = []
    issues.extend(_validate_change_scope(changed_paths, before, workspace, contract))
    issues.extend(_validate_forbidden_files(changed_paths, contract))
    issues.extend(_validate_dynamic_behavior(workspace, changed_paths))
    issues.extend(_validate_python_syntax(workspace, changed_paths))
    if issues:
        return tuple(issues)
    issues.extend(_validate_public_signatures(workspace, before_signatures, contract))
    issues.extend(
        _validate_imports(
            workspace,
            before_imports,
            changed_paths,
            contract,
            inventory,
        )
    )
    issues.extend(_validate_internal_api_calls(workspace, changed_paths))
    if smoke_test_command:
        issues.extend(_run_smoke_test(workspace.root, smoke_test_command))
    if not issues and (expected_output_paths or expected_output_text):
        issues.extend(
            _validate_output_contract(
                workspace,
                expected_output_paths,
                expected_output_text,
            )
        )
    return tuple(issues)


def validate_proposed_edits(
    edits: tuple[FileEdit, ...],
    contract: ChangeContract,
) -> tuple[ValidationIssue, ...]:
    """Reject a model proposal before it can touch an out-of-scope file."""
    if not edits:
        return (
            ValidationIssue(
                check="change_application",
                message="Hy3 returned no file edits.",
            ),
        )

    seen: set[str] = set()
    issues: list[ValidationIssue] = []
    for edit in edits:
        if edit.path in seen:
            issues.append(
                ValidationIssue(
                    check="change_scope",
                    message="Hy3 returned multiple edits for the same file.",
                    paths=(edit.path,),
                )
            )
        seen.add(edit.path)
        if edit.path in contract.forbidden_files:
            issues.append(
                ValidationIssue(
                    check="forbidden_files",
                    message="Hy3 attempted to edit a forbidden file.",
                    paths=(edit.path,),
                )
            )
        elif edit.path not in contract.allowed_files:
            issues.append(
                ValidationIssue(
                    check="change_scope",
                    message="Hy3 attempted to edit a file outside allowed_files.",
                    paths=(edit.path,),
                )
            )
    return tuple(issues)


def build_constraint_evidence(
    contract: ChangeContract,
    changed_paths: tuple[str, ...],
    issues: tuple[ValidationIssue, ...],
    smoke_test_command: tuple[str, ...] | None,
) -> tuple[ConstraintEvidence, ...]:
    """Produce a user-visible proof table from deterministic validation results."""
    issue_checks = {issue.check for issue in issues}
    evidence = [
        ConstraintEvidence(
            requirement="目标: " + contract.goal,
            passed=bool(changed_paths) and not issue_checks,
            evidence=(
                "已生成通过验证的 diff。"
                if changed_paths and not issue_checks
                else "未生成通过验证的最终 diff。"
            ),
        ),
        ConstraintEvidence(
            requirement="输入: " + ", ".join(contract.inputs or ("未声明",)),
            passed=bool(changed_paths) and not issue_checks,
            evidence="输入约束已固定在用户确认的变更契约中。",
        ),
        ConstraintEvidence(
            requirement="输出: " + ", ".join(contract.outputs or ("未声明",)),
            passed=bool(changed_paths) and not issue_checks,
            evidence=(
                "输出行为由最终 diff"
                + (
                    " 和输出契约检查共同约束。"
                    if contract.expected_output_paths or contract.expected_output_text
                    else " 约束。"
                )
            ),
        ),
        ConstraintEvidence(
            requirement=(
                "执行步骤: " + " | ".join(contract.steps or ("未声明",))
            ),
            passed=bool(changed_paths) and not issue_checks,
            evidence=(
                "步骤结果由最终 diff、静态检查和可选运行检查共同约束。"
                if changed_paths and not issue_checks
                else "实现步骤尚未通过验证。"
            ),
        ),
        ConstraintEvidence(
            requirement=(
                "仅允许修改: " + ", ".join(contract.allowed_files)
            ),
            passed="change_scope" not in issue_checks,
            evidence=(
                "本次变更文件: " + (", ".join(changed_paths) or "无")
            ),
        ),
        ConstraintEvidence(
            requirement=(
                "禁止修改: " + ", ".join(contract.forbidden_files or ("无",))
            ),
            passed="forbidden_files" not in issue_checks,
            evidence=(
                "禁止文件检查"
                + ("未发现违反项。" if "forbidden_files" not in issue_checks else "失败。")
            ),
        ),
        ConstraintEvidence(
            requirement="不得修改公开函数、类和方法签名",
            passed=(
                not contract.lock_public_interfaces
                or "public_signatures" not in issue_checks
            ),
            evidence=(
                "AST 公开接口对比"
                + (
                    "通过。"
                    if "public_signatures" not in issue_checks
                    else "发现变更。"
                )
            ),
        ),
        ConstraintEvidence(
            requirement=(
                "新增依赖: "
                + (
                    "允许 " + ", ".join(contract.allowed_new_dependencies)
                    if contract.allow_new_dependencies
                    else "禁止"
                )
                + "；禁止 "
                + ", ".join(contract.forbidden_dependencies or ("无",))
            ),
            passed=(
                "imports" not in issue_checks
                and "dependency_policy" not in issue_checks
            ),
            evidence=(
                "Python import 与依赖声明扫描"
                + (
                    "通过。"
                    if {"imports", "dependency_policy"}.isdisjoint(issue_checks)
                    else "发现违反项。"
                )
            ),
        ),
        ConstraintEvidence(
            requirement=(
                "新增文件: "
                + ("允许" if contract.allow_new_files else "禁止")
                + "；删除文件: 禁止"
            ),
            passed="change_scope" not in issue_checks,
            evidence="Git 快照对比已检查创建和删除路径。",
        ),
        ConstraintEvidence(
            requirement="安装依赖: 禁止",
            passed=not contract.allow_dependency_install,
            evidence="契约不允许依赖安装；smoke test 命令也拒绝 pip、uv 等安装器。",
        ),
        ConstraintEvidence(
            requirement="失败后只能定向修复，不能扩大候选变更路径",
            passed="targeted_repair" not in issue_checks,
            evidence=(
                "修复路径未扩张。"
                if "targeted_repair" not in issue_checks
                else "修复尝试扩大了候选变更路径。"
            ),
        ),
        ConstraintEvidence(
            requirement="内部 API 必须存在且不使用无法静态确认的动态调用",
            passed=(
                "internal_api" not in issue_checks
                and "dynamic_python" not in issue_checks
            ),
            evidence=(
                "AST 符号与动态调用检查"
                + (
                    "通过。"
                    if {
                        "internal_api",
                        "dynamic_python",
                    }.isdisjoint(issue_checks)
                    else "发现无法接受的调用。"
                )
            ),
        ),
        ConstraintEvidence(
            requirement="修改后的 Python 文件必须可解析",
            passed="python_syntax" not in issue_checks,
            evidence=(
                "Python AST 语法检查"
                + ("通过。" if "python_syntax" not in issue_checks else "失败。")
            ),
        ),
    ]
    if smoke_test_command:
        evidence.append(
            ConstraintEvidence(
                requirement="执行用户确认的 smoke test",
                passed="smoke_test" not in issue_checks,
                evidence=(
                    "命令: "
                    + redacted_text(" ".join(smoke_test_command))
                    + (
                        "；通过。"
                        if "smoke_test" not in issue_checks
                        else "；失败。"
                    )
                ),
            )
        )
    if contract.expected_output_paths or contract.expected_output_text:
        requirements = [
            *contract.expected_output_paths,
            *(path for path, _ in contract.expected_output_text),
        ]
        evidence.append(
            ConstraintEvidence(
                requirement="验证用户确认的最小输出契约: " + ", ".join(requirements),
                passed="output_contract" not in issue_checks,
                evidence=(
                    "输出文件与文本断言"
                    + (
                        "通过。"
                        if "output_contract" not in issue_checks
                        else "失败。"
                    )
                ),
            )
        )
    return tuple(evidence)


def _validate_change_scope(
    changed_paths: tuple[str, ...],
    before: WorkspaceSnapshot,
    workspace: ProjectWorkspace,
    contract: ChangeContract,
) -> tuple[ValidationIssue, ...]:
    unexpected = sorted(set(changed_paths) - set(contract.allowed_files))
    created = sorted(
        path for path in changed_paths if path not in before.files
    )
    deleted = sorted(
        path
        for path in before.files
        if path not in workspace.snapshot().files
    )
    issues: list[ValidationIssue] = []
    if unexpected:
        issues.append(
            ValidationIssue(
                check="change_scope",
                message="Generated change touched files outside allowed_files.",
                paths=tuple(unexpected),
            )
        )
    if created and not contract.allow_new_files:
        issues.append(
            ValidationIssue(
                check="change_scope",
                message="Generated change created files without permission.",
                paths=tuple(created),
            )
        )
    if deleted:
        issues.append(
            ValidationIssue(
                check="change_scope",
                message="Generated change deleted files, which is not supported.",
                paths=tuple(deleted),
            )
        )
    return tuple(issues)


def _validate_forbidden_files(
    changed_paths: tuple[str, ...],
    contract: ChangeContract,
) -> tuple[ValidationIssue, ...]:
    forbidden = tuple(sorted(set(changed_paths) & set(contract.forbidden_files)))
    if not forbidden:
        return ()
    return (
        ValidationIssue(
            check="forbidden_files",
            message="Generated change touched forbidden_files.",
            paths=forbidden,
        ),
    )


def _validate_dynamic_behavior(
    workspace: ProjectWorkspace,
    changed_paths: tuple[str, ...],
) -> tuple[ValidationIssue, ...]:
    paths = workspace.dynamic_usage_paths(changed_paths)
    if not paths:
        return ()
    return (
        ValidationIssue(
            check="dynamic_python",
            message=(
                "Dynamic Python behavior cannot be safely statically verified in "
                "the first implementation."
            ),
            paths=paths,
        ),
    )


def _validate_python_syntax(
    workspace: ProjectWorkspace,
    changed_paths: tuple[str, ...],
) -> tuple[ValidationIssue, ...]:
    issues: list[ValidationIssue] = []
    for relative in changed_paths:
        if not relative.endswith(".py"):
            continue
        path = workspace.root / relative
        if not path.exists():
            continue
        try:
            ast.parse(path.read_text(encoding="utf-8"), filename=relative)
        except (SyntaxError, UnicodeDecodeError) as error:
            issues.append(
                ValidationIssue(
                    check="python_syntax",
                    message=f"Python syntax check failed: {error}",
                    paths=(relative,),
                )
            )
    return tuple(issues)


def _validate_public_signatures(
    workspace: ProjectWorkspace,
    before_signatures: dict[str, str],
    contract: ChangeContract,
) -> tuple[ValidationIssue, ...]:
    if not contract.lock_public_interfaces:
        return ()
    after_signatures = workspace.public_signatures()
    changed_symbols = tuple(
        sorted(
            symbol
            for symbol in set(before_signatures) | set(after_signatures)
            if before_signatures.get(symbol) != after_signatures.get(symbol)
        )
    )
    if not changed_symbols:
        return ()
    return (
        ValidationIssue(
            check="public_signatures",
            message="Public function, class, or method signatures changed.",
            paths=changed_symbols,
        ),
    )


def _validate_imports(
    workspace: ProjectWorkspace,
    before_imports: dict[str, set[str]],
    changed_paths: tuple[str, ...],
    contract: ChangeContract,
    inventory: ProjectInventory,
) -> tuple[ValidationIssue, ...]:
    after_imports = workspace.imports_by_file()
    after_dependencies = workspace.declared_dependencies()
    known_imports = set().union(*before_imports.values()) if before_imports else set()
    known_imports.update(_local_module_roots(inventory.files))
    known_imports.update(inventory.dependencies)
    known_imports.update(sys.stdlib_module_names)
    allowed_new = set(contract.allowed_new_dependencies)
    issues: list[ValidationIssue] = []
    declared_new_dependencies = after_dependencies - set(inventory.dependencies)
    forbidden_declared = sorted(
        after_dependencies & set(contract.forbidden_dependencies)
    )
    if forbidden_declared:
        issues.append(
            ValidationIssue(
                check="dependency_policy",
                message="Project metadata declares forbidden dependencies: "
                + ", ".join(forbidden_declared),
                paths=tuple(
                    path
                    for path in ("requirements.txt", "pyproject.toml")
                    if (workspace.root / path).is_file()
                ),
            )
        )
    unapproved_declared = sorted(
        dependency
        for dependency in declared_new_dependencies
        if dependency not in forbidden_declared
        and (
            not contract.allow_new_dependencies
            or dependency not in allowed_new
        )
    )
    if unapproved_declared:
        issues.append(
            ValidationIssue(
                check="dependency_policy",
                message="Project metadata declares unapproved dependencies: "
                + ", ".join(unapproved_declared),
                paths=tuple(
                    path
                    for path in ("requirements.txt", "pyproject.toml")
                    if (workspace.root / path).is_file()
                ),
            )
        )
    for relative in changed_paths:
        imported = after_imports.get(relative, set())
        forbidden = sorted(imported & set(contract.forbidden_dependencies))
        if forbidden:
            issues.append(
                ValidationIssue(
                    check="imports",
                    message="Generated code imports forbidden dependencies: "
                    + ", ".join(forbidden),
                    paths=(relative,),
                )
            )
        new_roots = imported - known_imports - set(forbidden)
        unapproved = sorted(
            root
            for root in new_roots
            if not contract.allow_new_dependencies or root not in allowed_new
        )
        if unapproved:
            issues.append(
                ValidationIssue(
                    check="imports",
                    message=(
                        "Generated code imports dependencies that were not approved: "
                        + ", ".join(unapproved)
                    ),
                    paths=(relative,),
                )
            )
    return tuple(issues)


def _validate_internal_api_calls(
    workspace: ProjectWorkspace,
    changed_paths: tuple[str, ...],
) -> tuple[ValidationIssue, ...]:
    unresolved = workspace.unresolved_calls(changed_paths)
    invalid_references = workspace.invalid_local_references(changed_paths)
    issues = [
        ValidationIssue(
            check="internal_api",
            message=(
                "Generated code calls names not found in Python builtins, imports, "
                "or the project symbol table: " + ", ".join(names)
            ),
            paths=(path,),
        )
        for path, names in unresolved.items()
    ]
    issues.extend(
        ValidationIssue(
            check="internal_api",
            message=(
                "Generated code imports or calls local project symbols that do not "
                "exist: " + ", ".join(names)
            ),
            paths=(path,),
        )
        for path, names in invalid_references.items()
    )
    return tuple(issues)


def _run_smoke_test(
    project_root: Path,
    command: tuple[str, ...],
) -> tuple[ValidationIssue, ...]:
    command_issue = _validate_smoke_test_command(command)
    if command_issue:
        return (command_issue,)
    try:
        result = subprocess.run(
            list(command),
            cwd=project_root,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
    except (OSError, subprocess.TimeoutExpired) as error:
        return (
            ValidationIssue(
                check="smoke_test",
                message=f"Smoke test could not run: {_redact_output(str(error))}",
            ),
        )
    if result.returncode == 0:
        return ()
    output = _redact_output((result.stdout + "\n" + result.stderr).strip())
    return (
        ValidationIssue(
            check="smoke_test",
            message=(
                f"Smoke test failed with exit code {result.returncode}: "
                f"{output[:2_000]}"
            ),
        ),
    )


def _validate_smoke_test_command(
    command: tuple[str, ...],
) -> ValidationIssue | None:
    if not command:
        return ValidationIssue(
            check="smoke_test",
            message="Smoke test command must not be empty.",
        )
    argument_issue = _validate_smoke_test_arguments(command[1:])
    if argument_issue:
        return argument_issue
    executable = Path(command[0]).name.lower()
    if executable in _DANGEROUS_SMOKE_EXECUTABLES:
        return ValidationIssue(
            check="smoke_test",
            message="The requested smoke test command is not allowed.",
        )
    if executable in _ALLOWED_SMOKE_EXECUTABLES:
        return None
    if executable.startswith("python") or executable == "py.exe":
        if len(command) >= 3 and command[1] == "-m":
            module_name = command[2].split(".", 1)[0]
            if module_name in _ALLOWED_PYTHON_TEST_MODULES:
                return None
        return ValidationIssue(
            check="smoke_test",
            message=(
                "Python smoke tests must use a confirmed test runner module "
                "such as pytest or unittest; inline code is not allowed."
            ),
        )
    return ValidationIssue(
        check="smoke_test",
        message="Smoke test executable is not in the allowed test-runner list.",
    )


def _validate_smoke_test_arguments(
    arguments: tuple[str, ...],
) -> ValidationIssue | None:
    """Reject test-runner flags that can create reports, caches, or temp output."""
    for index, argument in enumerate(arguments):
        normalized = argument.lower()
        if normalized in _WRITE_CAPABLE_SMOKE_ARGUMENTS or normalized.startswith(
            _WRITE_CAPABLE_SMOKE_PREFIXES
        ):
            return ValidationIssue(
                check="smoke_test",
                message="Smoke test arguments must not write reports, caches, or temporary output.",
            )
        if normalized in {"-o", "--override-ini"}:
            if index + 1 < len(arguments):
                option = arguments[index + 1].split("=", 1)[0].strip().lower()
                if option in _WRITE_CAPABLE_SMOKE_OPTIONS:
                    return ValidationIssue(
                        check="smoke_test",
                        message="Smoke test arguments must not redirect cache, log, or report output.",
                    )
        if normalized.startswith(("-o", "--override-ini=")):
            option = normalized.split("=", 1)[-1].split("=", 1)[0].strip()
            if option in _WRITE_CAPABLE_SMOKE_OPTIONS:
                return ValidationIssue(
                    check="smoke_test",
                    message="Smoke test arguments must not redirect cache, log, or report output.",
                )
    return None


def _validate_output_contract(
    workspace: ProjectWorkspace,
    expected_output_paths: tuple[str, ...],
    expected_output_text: tuple[tuple[str, tuple[str, ...]], ...],
) -> tuple[ValidationIssue, ...]:
    issues: list[ValidationIssue] = []
    missing_paths: set[str] = set()
    for relative in expected_output_paths:
        path = workspace.file_path(relative)
        if not path.is_file():
            missing_paths.add(relative)
            issues.append(
                ValidationIssue(
                    check="output_contract",
                    message="Expected output file was not created: " + relative,
                    paths=(relative,),
                )
            )
    for relative, expected_texts in expected_output_text:
        path = workspace.file_path(relative)
        if not path.is_file():
            if relative in missing_paths:
                continue
            missing_paths.add(relative)
            issues.append(
                ValidationIssue(
                    check="output_contract",
                    message="Expected output file was not created: " + relative,
                    paths=(relative,),
                )
            )
            continue
        try:
            content = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            issues.append(
                ValidationIssue(
                    check="output_contract",
                    message="Expected text output is not UTF-8 text: " + relative,
                    paths=(relative,),
                )
            )
            continue
        missing = [value for value in expected_texts if value not in content]
        if missing:
            issues.append(
                ValidationIssue(
                    check="output_contract",
                    message=(
                        "Expected output text was not found in "
                        + relative
                        + ": "
                        + ", ".join(missing)
                    ),
                    paths=(relative,),
                )
            )
    return tuple(issues)


def _local_module_roots(files: tuple[str, ...]) -> set[str]:
    roots: set[str] = set()
    for relative in files:
        if not relative.endswith(".py"):
            continue
        path = Path(relative)
        if path.name == "__init__.py":
            if path.parent.parts:
                roots.add(path.parent.parts[0])
        else:
            roots.add(path.parts[0] if len(path.parts) > 1 else path.stem)
    return roots


def _redact_output(value: str) -> str:
    return redacted_text(value)
