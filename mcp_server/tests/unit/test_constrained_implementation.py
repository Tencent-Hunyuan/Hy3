import pytest

from hy3_dev_mcp.features.constrained_implementation.hy3_implementation import (
    ImplementationAnalysisError,
    _parse_contract,
    _parse_file_edits,
)
from hy3_dev_mcp.features.constrained_implementation.request_parser import (
    parse_implementation_request,
)
from hy3_dev_mcp.features.constrained_implementation.schemas import (
    ChangeContract,
    FileEdit,
    ImplementationInputError,
    ImplementationRequest,
)
from hy3_dev_mcp.features.constrained_implementation.validators import (
    _validate_smoke_test_command,
    validate_contract,
)
from hy3_dev_mcp.features.constrained_implementation.workspace import (
    ProjectInventory,
    ProjectWorkspace,
    WorkspaceError,
    _non_interactive_git_environment,
)


def test_confirmation_request_can_omit_original_requirement() -> None:
    request = ImplementationRequest(
        request="",
        project_path="D:/project",
        contract_id="confirmed-contract",
        confirm=True,
    )

    assert request.confirm is True


def test_compile_request_requires_original_requirement() -> None:
    with pytest.raises(ImplementationInputError, match="request is required"):
        ImplementationRequest(request="", project_path="D:/project")


def test_implementation_request_parser_extracts_runtime_values() -> None:
    parsed = parse_implementation_request(
        """
        项目路径: D:/project
        约束:
        - 只能修改 app.py
        - 不得新增依赖
        测试命令: python -m pytest -q
        预期输出路径: result.txt
        预期输出文本: result.txt => status=ready
        contract_id: 0123456789abcdef0123456789abcdef
        确认执行
        """
    )

    assert parsed.project_path == "D:/project"
    assert parsed.constraints == ("只能修改 app.py", "不得新增依赖")
    assert parsed.smoke_test_command == ("python", "-m", "pytest", "-q")
    assert parsed.expected_output_paths == ("result.txt",)
    assert parsed.expected_output_text == (("result.txt", ("status=ready",)),)
    assert parsed.confirm is True
    assert parsed.request == ""


def test_implementation_request_parser_rejects_negative_confirmation() -> None:
    parsed = parse_implementation_request(
        "contract_id: 0123456789abcdef0123456789abcdef\n不要执行这个契约"
    )

    assert parsed.confirm is False
    assert parsed.request.endswith("不要执行这个契约")


@pytest.mark.parametrize(
    "confirmation_text",
    (
        "确认一下契约内容",
        "请确认这个契约",
        "确认契约内容无误",
        "同意这个方案",
    ),
)
def test_implementation_request_parser_does_not_execute_contract_review_text(
    confirmation_text: str,
) -> None:
    parsed = parse_implementation_request(
        "contract_id: 0123456789abcdef0123456789abcdef\n" + confirmation_text
    )

    assert parsed.confirm is False


@pytest.mark.parametrize(
    "confirmation_text",
    ("确认执行", "请确认并执行", "同意执行该契约", "执行这个契约"),
)
def test_implementation_request_parser_requires_clear_execution_authorization(
    confirmation_text: str,
) -> None:
    parsed = parse_implementation_request(
        "contract_id: 0123456789abcdef0123456789abcdef\n" + confirmation_text
    )

    assert parsed.confirm is True


@pytest.mark.parametrize(
    "command",
    (
        ("pytest", "--junitxml=report.xml"),
        ("pytest", "--html=report.html"),
        ("pytest", "--cov-report=xml:coverage.xml"),
        ("pytest", "--log-file=pytest.log"),
        ("pytest", "--cache-clear"),
        ("pytest", "--lf"),
        ("python", "-m", "pytest", "--basetemp", "tmp"),
        ("python", "-m", "pytest", "-o", "cache_dir=.cache"),
    ),
)
def test_smoke_test_command_rejects_write_capable_arguments(
    command: tuple[str, ...],
) -> None:
    assert _validate_smoke_test_command(command) is not None


def test_smoke_test_command_allows_read_only_test_arguments() -> None:
    assert _validate_smoke_test_command(("python", "-m", "pytest", "-q")) is None


def test_workspace_skips_virtual_environments_and_dependency_directories(
    tmp_path,
) -> None:
    (tmp_path / "app.py").write_text("def run(): pass\n", encoding="utf-8")
    for directory in ("venv", "env", "site-packages", "node_modules"):
        nested = tmp_path / directory / "package"
        nested.mkdir(parents=True)
        (nested / "ignored.py").write_text("x = 1\n", encoding="utf-8")

    files = ProjectWorkspace(tmp_path)._iter_project_files("*.py")

    assert files == (tmp_path / "app.py",)


def test_workspace_accepts_utf8_bom_python_files(tmp_path) -> None:
    source = tmp_path / "app.py"
    source.write_bytes(
        b"\xef\xbb\xbfdef public(value: int) -> int:\n    return value\n"
    )

    signatures = ProjectWorkspace(tmp_path).public_signatures()

    assert "app.public" in signatures
    assert "int" in signatures["app.public"]


def test_workspace_allows_scoped_markdown_document_edits(tmp_path) -> None:
    readme = tmp_path / "README.md"
    readme.write_text("# Demo\n", encoding="utf-8")

    ProjectWorkspace(tmp_path).apply_edits(
        (FileEdit(path="README.md", content="# Demo\n\nRequires Linux.\n"),),
        allowed_files=("README.md",),
        allow_new_files=False,
    )

    assert readme.read_text(encoding="utf-8") == "# Demo\n\nRequires Linux.\n"


def test_workspace_rejects_non_allowlisted_text_file_edits(tmp_path) -> None:
    settings = tmp_path / "settings.json"
    settings.write_text('{"enabled": false}\n', encoding="utf-8")

    with pytest.raises(WorkspaceError, match="approved UTF-8 text documentation"):
        ProjectWorkspace(tmp_path).apply_edits(
            (FileEdit(path="settings.json", content='{"enabled": true}\n'),),
            allowed_files=("settings.json",),
            allow_new_files=False,
        )

    assert settings.read_text(encoding="utf-8") == '{"enabled": false}\n'


def test_contract_with_ambiguity_can_be_returned_without_allowed_files() -> None:
    contract = ChangeContract(
        goal="需要用户补充允许修改的文件。",
        inputs=(),
        outputs=(),
        steps=(),
        allowed_files=(),
        forbidden_files=(),
        allow_new_files=False,
        allow_delete_files=False,
        allow_new_dependencies=False,
        allowed_new_dependencies=(),
        forbidden_dependencies=(),
        lock_public_interfaces=True,
        validation_checks=(),
        ambiguities=("未说明允许修改哪些文件。",),
    )

    assert not contract.is_ready_for_confirmation


def test_contract_rejects_project_escape_paths() -> None:
    with pytest.raises(ImplementationInputError, match="project-relative"):
        ChangeContract(
            goal="bad path",
            inputs=(),
            outputs=(),
            steps=("change file",),
            allowed_files=("../outside.py",),
            forbidden_files=(),
            allow_new_files=False,
            allow_delete_files=False,
            allow_new_dependencies=False,
            allowed_new_dependencies=(),
            forbidden_dependencies=(),
            lock_public_interfaces=True,
            validation_checks=("python_syntax",),
        )


def test_contract_validation_rejects_unknown_file_without_create_permission() -> None:
    contract = ChangeContract(
        goal="create a file",
        inputs=(),
        outputs=(),
        steps=("write file",),
        allowed_files=("new_module.py",),
        forbidden_files=(),
        allow_new_files=False,
        allow_delete_files=False,
        allow_new_dependencies=False,
        allowed_new_dependencies=(),
        forbidden_dependencies=(),
        lock_public_interfaces=True,
        validation_checks=("python_syntax",),
    )

    issues = validate_contract(
        contract,
        ProjectInventory(
            files=("app.py",),
            dependencies=(),
            public_symbols=(),
            test_commands=(),
        ),
    )

    assert issues[0].check == "contract_scope"


def test_hy3_contract_parser_rejects_missing_required_boolean() -> None:
    with pytest.raises(ImplementationAnalysisError, match="invalid change contract"):
        _parse_contract(
            """
            {
              "goal": "change",
              "inputs": [],
              "outputs": [],
              "steps": ["step"],
              "allowed_files": ["app.py"],
              "forbidden_files": [],
              "allow_new_files": false,
              "allow_delete_files": false,
              "allow_new_dependencies": false,
              "allowed_new_dependencies": [],
              "forbidden_dependencies": [],
              "validation_checks": []
            }
            """
        )


def test_hy3_edit_parser_rejects_path_escape() -> None:
    with pytest.raises(ImplementationAnalysisError, match="invalid file edit"):
        _parse_file_edits(
            '{"edits": [{"path": "../outside.py", "content": "bad"}]}'
        )


def test_workspace_git_environment_disables_interactive_helpers() -> None:
    environment = _non_interactive_git_environment()

    assert environment["GIT_TERMINAL_PROMPT"] == "0"
    assert environment["GCM_INTERACTIVE"] == "Never"
    assert environment["GIT_PAGER"] == "cat"
    assert environment["PAGER"] == "cat"
