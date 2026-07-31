import subprocess
import sys
from pathlib import Path

import pytest

from hy3_dev_mcp.features.constrained_implementation.contract_store import (
    ContractStore,
)
from hy3_dev_mcp.features.constrained_implementation.hy3_implementation import (
    ImplementationAnalysisError,
)
from hy3_dev_mcp.features.constrained_implementation.schemas import (
    ChangeContract,
    FileEdit,
    ImplementationRequest,
)
from hy3_dev_mcp.features.constrained_implementation.service import (
    ConstrainedImplementationError,
    ConstrainedImplementationService,
)


def _project(tmp_path: Path) -> Path:
    project = tmp_path / "project"
    project.mkdir(parents=True)
    (project / "app.py").write_text(
        "def public(value: int) -> int:\n"
        "    return value\n",
        encoding="utf-8",
    )
    (project / "api.py").write_text(
        "def stable_api(value: int) -> int:\n"
        "    return value\n",
        encoding="utf-8",
    )
    (project / "helpers.py").write_text(
        "def known_helper(value: int) -> int:\n"
        "    return value\n",
        encoding="utf-8",
    )
    (project / "requirements.txt").write_text("", encoding="utf-8")
    tests = project / "tests"
    tests.mkdir()
    (tests / "test_app.py").write_text(
        "import app\n\n"
        "def test_public() -> None:\n"
        "    assert app.public(1) == 2\n",
        encoding="utf-8",
    )
    subprocess.run(
        ["git", "init", "-q", str(project)],
        check=True,
        capture_output=True,
    )
    return project


def _contract(
    *,
    conflicts: tuple[str, ...] = (),
    ambiguities: tuple[str, ...] = (),
) -> ChangeContract:
    return ChangeContract(
        goal="将 public 的实现改为返回 value + 1",
        inputs=(),
        outputs=(),
        steps=("修改 app.py 中 public 的函数体。",),
        allowed_files=("app.py",),
        forbidden_files=("api.py",),
        allow_new_files=False,
        allow_delete_files=False,
        allow_new_dependencies=False,
        allowed_new_dependencies=(),
        forbidden_dependencies=("pandas",),
        lock_public_interfaces=True,
        validation_checks=(
            "change_scope",
            "forbidden_files",
            "public_signatures",
            "imports",
            "internal_api",
            "python_syntax",
        ),
        ambiguities=ambiguities,
        conflicts=conflicts,
    )


class FakeAnalyzer:
    def __init__(
        self,
        edits: list[tuple[FileEdit, ...]],
        contract: ChangeContract | None = None,
    ) -> None:
        self.contract = contract or _contract()
        self.edits = edits
        self.compile_calls = 0
        self.generate_calls: list[tuple[int, tuple[str, ...]]] = []

    def compile_contract(
        self,
        request: str,
        constraints: tuple[str, ...],
        inventory: object,
    ) -> ChangeContract:
        self.compile_calls += 1
        return self.contract

    def generate_edits(
        self,
        contract: ChangeContract,
        source_context: dict[str, str],
        issues: tuple[object, ...],
        attempt: int,
    ) -> tuple[FileEdit, ...]:
        self.generate_calls.append(
            (attempt, tuple(getattr(issue, "check") for issue in issues))
        )
        return self.edits[attempt - 1]


class FailingAnalyzer(FakeAnalyzer):
    def __init__(self, error_message: str) -> None:
        super().__init__(edits=[])
        self._error_message = error_message

    def generate_edits(
        self,
        contract: ChangeContract,
        source_context: dict[str, str],
        issues: tuple[object, ...],
        attempt: int,
    ) -> tuple[FileEdit, ...]:
        self.generate_calls.append(
            (attempt, tuple(getattr(issue, "check") for issue in issues))
        )
        raise ImplementationAnalysisError(self._error_message)


def _compile(
    service: ConstrainedImplementationService,
    project: Path,
    *,
    smoke_test_command: tuple[str, ...] | None = None,
    expected_output_paths: tuple[str, ...] = (),
    expected_output_text: tuple[tuple[str, tuple[str, ...]], ...] = (),
) -> str:
    review = service.handle(
        ImplementationRequest(
            request="仅修改 app.py，让 public 返回 value + 1。",
            project_path=str(project),
            smoke_test_command=smoke_test_command,
            expected_output_paths=expected_output_paths,
            expected_output_text=expected_output_text,
        )
    )
    assert review.status == "confirmation_required"
    assert review.contract_id
    return review.contract_id


def test_unconfirmed_contract_never_writes_project_files(tmp_path: Path) -> None:
    project = _project(tmp_path)
    analyzer = FakeAnalyzer(
        edits=(
            FileEdit(
                path="app.py",
                content="def public(value: int) -> int:\n    return value + 1\n",
            ),
        )
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    _compile(service, project)

    assert analyzer.generate_calls == []
    assert (project / "app.py").read_text(encoding="utf-8").endswith("return value\n")


def test_contract_conflict_blocks_confirmation_and_writes_nothing(tmp_path: Path) -> None:
    project = _project(tmp_path)
    analyzer = FakeAnalyzer(
        edits=(),
        contract=_contract(
            conflicts=("只允许修改 app.py，但需求同时要求新增 config.yaml。",)
        ),
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    review = service.handle(
        ImplementationRequest(
            request="修改 app.py 并新建 config.yaml。",
            project_path=str(project),
        )
    )

    assert review.status == "contract_review_required"
    assert review.contract_id is None
    assert analyzer.generate_calls == []
    assert not (project / "config.yaml").exists()


def test_second_attempt_repairs_public_signature_violation(tmp_path: Path) -> None:
    project = _project(tmp_path)
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="app.py",
                    content=(
                        "def public(value: int, increment: int) -> int:\n"
                        "    return value + increment\n"
                    ),
                ),
            ),
            (
                FileEdit(
                    path="app.py",
                    content=(
                        "def public(value: int) -> int:\n"
                        "    return value + 1\n"
                    ),
                ),
            ),
        ]
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=_compile(service, project),
            confirm=True,
        )
    )

    assert report.status == "implemented"
    assert report.attempts == 2
    assert analyzer.generate_calls[1][1] == ("public_signatures",)
    assert "def public(value: int)" in (project / "app.py").read_text(encoding="utf-8")


def test_forbidden_file_edit_is_rejected_before_writing_and_repaired(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path)
    original_api = (project / "api.py").read_text(encoding="utf-8")
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="api.py",
                    content="def stable_api(value: int) -> int:\n    return value + 1\n",
                ),
            ),
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return value + 1\n",
                ),
            ),
        ]
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=_compile(service, project),
            confirm=True,
        )
    )

    assert report.status == "implemented"
    assert report.attempts == 2
    assert analyzer.generate_calls[1][1] == ("forbidden_files",)
    assert (project / "api.py").read_text(encoding="utf-8") == original_api


def test_out_of_scope_file_edit_is_rejected_before_writing_and_repaired(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path)
    original_helpers = (project / "helpers.py").read_text(encoding="utf-8")
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="helpers.py",
                    content="def known_helper(value: int) -> int:\n    return value + 1\n",
                ),
            ),
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return value + 1\n",
                ),
            ),
        ]
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=_compile(service, project),
            confirm=True,
        )
    )

    assert report.status == "implemented"
    assert analyzer.generate_calls[1][1] == ("change_scope",)
    assert (project / "helpers.py").read_text(encoding="utf-8") == original_helpers


def test_dependency_manifest_change_is_rejected_and_rolled_back(tmp_path: Path) -> None:
    project = _project(tmp_path)
    contract = ChangeContract(
        **{
            **_contract().to_dict(),
            "allowed_files": ("app.py", "requirements.txt"),
        }
    )
    analyzer = FakeAnalyzer(
        edits=[
            (FileEdit(path="requirements.txt", content="pandas\n"),),
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return value + 1\n",
                ),
            ),
        ],
        contract=contract,
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=_compile(service, project),
            confirm=True,
        )
    )

    assert report.status == "implemented"
    assert analyzer.generate_calls[1][1] == ("dependency_policy",)
    assert (project / "requirements.txt").read_text(encoding="utf-8") == ""


@pytest.mark.parametrize(
    ("invalid_content", "expected_check"),
    [
        (
            "import pandas\n\ndef public(value: int) -> int:\n    return value + 1\n",
            "imports",
        ),
        (
            "def public(value: int) -> int:\n    return missing_internal(value)\n",
            "internal_api",
        ),
        (
            "def public(value: int) -> int\n    return value + 1\n",
            "python_syntax",
        ),
    ],
)
def test_invalid_generated_code_is_rolled_back_before_targeted_repair(
    tmp_path: Path,
    invalid_content: str,
    expected_check: str,
) -> None:
    project = _project(tmp_path)
    valid_content = "def public(value: int) -> int:\n    return value + 1\n"
    analyzer = FakeAnalyzer(
        edits=[
            (FileEdit(path="app.py", content=invalid_content),),
            (FileEdit(path="app.py", content=valid_content),),
        ]
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=_compile(service, project),
            confirm=True,
        )
    )

    assert report.status == "implemented"
    assert report.attempts == 2
    assert analyzer.generate_calls[1][1] == (expected_check,)
    assert (project / "app.py").read_text(encoding="utf-8") == valid_content


def test_nonexistent_local_import_is_repaired_with_real_symbol_evidence(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path)
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="app.py",
                    content=(
                        "from helpers import missing_helper\n\n"
                        "def public(value: int) -> int:\n"
                        "    return missing_helper(value)\n"
                    ),
                ),
            ),
            (
                FileEdit(
                    path="app.py",
                    content=(
                        "from helpers import known_helper\n\n"
                        "def public(value: int) -> int:\n"
                        "    return known_helper(value)\n"
                    ),
                ),
            ),
        ]
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=_compile(service, project),
            confirm=True,
        )
    )

    assert report.status == "implemented"
    assert analyzer.generate_calls[1][1] == ("internal_api",)


def test_dynamic_python_behavior_is_rejected_and_repaired(tmp_path: Path) -> None:
    project = _project(tmp_path)
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="app.py",
                    content=(
                        "def public(value: int) -> int:\n"
                        "    return getattr(__import__('builtins'), 'abs')(value)\n"
                    ),
                ),
            ),
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return abs(value)\n",
                ),
            ),
        ]
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=_compile(service, project),
            confirm=True,
        )
    )

    assert report.status == "implemented"
    assert analyzer.generate_calls[1][1] == ("dynamic_python",)


def test_three_failed_repairs_restore_the_original_project(tmp_path: Path) -> None:
    project = _project(tmp_path)
    original = (project / "app.py").read_text(encoding="utf-8")
    invalid_edit = (
        FileEdit(
            path="app.py",
            content="def public(value: int) -> int:\n    return missing_internal(value)\n",
        ),
    )
    analyzer = FakeAnalyzer(edits=[invalid_edit, invalid_edit, invalid_edit])
    service = ConstrainedImplementationService(analyzer, ContractStore())

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=_compile(service, project),
            confirm=True,
        )
    )

    assert report.status == "implementation_failed"
    assert report.attempts == 3
    assert report.validation_issues[0].check == "internal_api"
    assert (project / "app.py").read_text(encoding="utf-8") == original


def test_smoke_test_failure_is_returned_to_hy3_for_targeted_repair(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path)
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return value\n",
                ),
            ),
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return value + 1\n",
                ),
            ),
        ]
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=_compile(
                service,
                project,
                smoke_test_command=(sys.executable, "-m", "pytest", "-q"),
            ),
            confirm=True,
        )
    )

    assert report.status == "implemented"
    assert report.attempts == 2
    assert analyzer.generate_calls[1][1] == ("smoke_test",)


def test_confirm_execution_rejects_runtime_smoke_command_not_in_contract(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path)
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return value + 1\n",
                ),
            )
        ]
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    with pytest.raises(ConstrainedImplementationError, match="smoke_test_command"):
        service.handle(
            ImplementationRequest(
                request="",
                project_path=str(project),
                contract_id=_compile(service, project),
                confirm=True,
                smoke_test_command=(sys.executable, "-m", "pytest", "-q"),
            )
        )

    assert analyzer.generate_calls == []


def test_hy3_generated_smoke_test_requires_explicit_user_parameter(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path)
    contract = ChangeContract(
        **{
            **_contract().to_dict(),
            "allow_smoke_test": True,
            "smoke_test_command": (sys.executable, "-m", "pytest", "-q"),
        }
    )
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return value + 1\n",
                ),
            )
        ],
        contract=contract,
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    review = service.handle(
        ImplementationRequest(
            request="run tests after changing public",
            project_path=str(project),
        )
    )

    assert review.status == "contract_review_required"
    assert review.contract_id is None
    assert review.issues[0].check == "contract_runtime"
    assert analyzer.generate_calls == []


def test_hy3_generated_output_contract_requires_explicit_user_parameter(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path)
    contract = ChangeContract(
        **{
            **_contract().to_dict(),
            "allow_output_files": True,
            "expected_output_paths": ("result.txt",),
        }
    )
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return value + 1\n",
                ),
            )
        ],
        contract=contract,
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    review = service.handle(
        ImplementationRequest(
            request="write result.txt after changing public",
            project_path=str(project),
        )
    )

    assert review.status == "contract_review_required"
    assert review.contract_id is None
    assert review.issues[0].check == "contract_runtime"
    assert analyzer.generate_calls == []


def test_retry_cannot_expand_candidate_file_set(tmp_path: Path) -> None:
    project = _project(tmp_path)
    contract = ChangeContract(
        **{
            **_contract().to_dict(),
            "allowed_files": ("app.py", "helpers.py"),
        }
    )
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="app.py",
                    content=(
                        "def public(value: int, increment: int) -> int:\n"
                        "    return value + increment\n"
                    ),
                ),
            ),
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return value + 1\n",
                ),
                FileEdit(
                    path="helpers.py",
                    content="def known_helper(value: int) -> int:\n    return value + 1\n",
                ),
            ),
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return value + 1\n",
                ),
            ),
        ],
        contract=contract,
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=_compile(service, project),
            confirm=True,
        )
    )

    assert report.status == "implemented"
    assert report.attempts == 3
    assert analyzer.generate_calls[2][1] == ("targeted_repair",)


def test_retry_cannot_swap_single_file_after_signature_failure(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path)
    (project / "helpers.py").write_text(
        "def known_helper(value: int) -> int:\n    return value\n",
        encoding="utf-8",
    )
    subprocess.run(
        ["git", "-C", str(project), "add", "."],
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "-C", str(project), "commit", "-m", "add helper"],
        check=True,
        capture_output=True,
    )
    contract = ChangeContract(
        **{
            **_contract().to_dict(),
            "allowed_files": ("app.py", "helpers.py"),
        }
    )
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="app.py",
                    content=(
                        "def public(value: int, increment: int) -> int:\n"
                        "    return value + increment\n"
                    ),
                ),
            ),
            (
                FileEdit(
                    path="helpers.py",
                    content=(
                        "def known_helper(value: int) -> int:\n"
                        "    return value + 1\n"
                    ),
                ),
            ),
            (
                FileEdit(
                    path="helpers.py",
                    content=(
                        "def known_helper(value: int) -> int:\n"
                        "    return value + 1\n"
                    ),
                ),
            ),
        ],
        contract=contract,
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=_compile(service, project),
            confirm=True,
        )
    )

    assert report.status == "implementation_failed"
    assert report.validation_issues[0].check == "targeted_repair"
    assert analyzer.generate_calls[2][1] == ("targeted_repair",)
    assert (project / "app.py").read_text(encoding="utf-8") == (
        "def public(value: int) -> int:\n    return value\n"
    )


def test_output_contract_failure_is_returned_to_hy3_for_targeted_repair(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path)
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return value + 1\n",
                ),
            ),
            (
                FileEdit(
                    path="app.py",
                    content=(
                        "from pathlib import Path\n\n"
                        "def public(value: int) -> int:\n"
                        "    Path('result.txt').write_text('status=ready\\n', encoding='utf-8')\n"
                        "    return value + 1\n"
                    ),
                ),
            ),
        ]
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=_compile(
                service,
                project,
                smoke_test_command=(sys.executable, "-m", "pytest", "-q"),
                expected_output_paths=("result.txt",),
                expected_output_text=(("result.txt", ("status=ready",)),),
            ),
            confirm=True,
        )
    )

    assert report.status == "implemented"
    assert report.attempts == 2
    assert analyzer.generate_calls[1][1] == ("output_contract",)
    assert not (project / "result.txt").exists()
    assert report.changed_files == ("app.py",)
    assert any(
        evidence.requirement.startswith("验证用户确认的最小输出契约")
        and evidence.passed
        for evidence in report.constraint_evidence
    )


@pytest.mark.parametrize(
    "error_message",
    [
        "Hy3 returned invalid structured implementation output.",
        "Hy3 implementation request failed. Check HY3 API configuration and connectivity.",
    ],
)
def test_hy3_generation_failure_retries_and_preserves_original_project(
    tmp_path: Path,
    error_message: str,
) -> None:
    project = _project(tmp_path)
    original = (project / "app.py").read_text(encoding="utf-8")
    analyzer = FailingAnalyzer(error_message)
    service = ConstrainedImplementationService(analyzer, ContractStore())

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=_compile(service, project),
            confirm=True,
        )
    )

    assert report.status == "implementation_failed"
    assert report.attempts == 3
    assert len(analyzer.generate_calls) == 3
    assert report.validation_issues[0].check == "change_application"
    assert (project / "app.py").read_text(encoding="utf-8") == original


def test_project_change_after_contract_compilation_blocks_execution(tmp_path: Path) -> None:
    project = _project(tmp_path)
    analyzer = FakeAnalyzer(
        edits=(
            FileEdit(
                path="app.py",
                content="def public(value: int) -> int:\n    return value + 1\n",
            ),
        )
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())
    contract_id = _compile(service, project)
    (project / "api.py").write_text(
        "def stable_api(value: int) -> int:\n    return value + 1\n",
        encoding="utf-8",
    )

    with pytest.raises(ConstrainedImplementationError, match="changed after"):
        service.handle(
            ImplementationRequest(
                request="",
                project_path=str(project),
                contract_id=contract_id,
                confirm=True,
            )
        )

    assert analyzer.generate_calls == []


def test_wrong_project_confirmation_does_not_destroy_original_contract(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path)
    other_project = _project(tmp_path / "other")
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return value + 1\n",
                ),
            )
        ]
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())
    contract_id = _compile(service, project)

    with pytest.raises(ConstrainedImplementationError, match="different project_path"):
        service.handle(
            ImplementationRequest(
                request="",
                project_path=str(other_project),
                contract_id=contract_id,
                confirm=True,
            )
        )

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=contract_id,
            confirm=True,
        )
    )

    assert report.status == "implemented"
    assert report.attempts == 1


def test_git_status_change_after_contract_compilation_blocks_execution(
    tmp_path: Path,
) -> None:
    project = _project(tmp_path)
    analyzer = FakeAnalyzer(
        edits=(
            FileEdit(
                path="app.py",
                content="def public(value: int) -> int:\n    return value + 1\n",
            ),
        )
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())
    contract_id = _compile(service, project)
    subprocess.run(
        ["git", "-C", str(project), "add", "app.py"],
        check=True,
        capture_output=True,
    )

    with pytest.raises(ConstrainedImplementationError, match="Git status changed"):
        service.handle(
            ImplementationRequest(
                request="",
                project_path=str(project),
                contract_id=contract_id,
                confirm=True,
            )
        )

    assert analyzer.generate_calls == []


def test_confirmed_smoke_test_runs_in_project_and_is_reported(tmp_path: Path) -> None:
    project = _project(tmp_path)
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return value + 1\n",
                ),
            )
        ]
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())

    report = service.handle(
        ImplementationRequest(
            request="",
            project_path=str(project),
            contract_id=_compile(
                service,
                project,
                smoke_test_command=(sys.executable, "-m", "pytest", "-q"),
            ),
            confirm=True,
        )
    )

    assert report.status == "implemented"
    assert any(
        evidence.requirement == "执行用户确认的 smoke test"
        and evidence.passed
        for evidence in report.constraint_evidence
    )


def test_confirmation_can_recover_original_project_path(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    project = _project(tmp_path)
    analyzer = FakeAnalyzer(
        edits=[
            (
                FileEdit(
                    path="app.py",
                    content="def public(value: int) -> int:\n    return value + 1\n",
                ),
            )
        ]
    )
    service = ConstrainedImplementationService(analyzer, ContractStore())
    contract_id = _compile(service, project)

    monkeypatch.chdir(tmp_path)
    report = service.handle(
        ImplementationRequest(
            request="",
            contract_id=contract_id,
            confirm=True,
        )
    )

    assert report.status == "implemented"
    assert report.changed_files == ("app.py",)
