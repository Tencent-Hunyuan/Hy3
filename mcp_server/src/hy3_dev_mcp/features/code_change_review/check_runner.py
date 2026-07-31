"""User-confirmed read-only check command execution."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from hy3_dev_mcp.features.code_change_review.redaction import redacted_text
from hy3_dev_mcp.features.code_change_review.schemas import CheckResult

_SHELL_EXECUTABLES = {
    "bash",
    "cmd",
    "cmd.exe",
    "powershell",
    "powershell.exe",
    "pwsh",
    "pwsh.exe",
    "sh",
}
_DANGEROUS_EXECUTABLES = {
    "del",
    "erase",
    "npm",
    "pip",
    "pip.exe",
    "pip3",
    "pip3.exe",
    "rm",
    "rmdir",
    "uv",
    "uv.exe",
}
_DIRECT_ALLOWED_EXECUTABLES = {
    "bandit",
    "bandit.exe",
    "mypy",
    "mypy.exe",
    "pytest",
    "pytest.exe",
    "pyright",
    "pyright.exe",
    "ruff",
    "ruff.exe",
}
_PYTHON_ALLOWED_MODULES = {
    "bandit",
    "mypy",
    "pytest",
    "pyright",
    "ruff",
    "unittest",
}
_DANGEROUS_ARGUMENTS = {
    "--add-noqa",
    "--accept",
    "--accept-all",
    "--basetemp",
    "--cache-clear",
    "--cache-dir",
    "--cov",
    "--cov-append",
    "--cov-config",
    "--cov-report",
    "--fix",
    "--fix-only",
    "--junitxml",
    "--format",
    "--html",
    "--install-types",
    "--incremental",
    "--cache-fine-grained",
    "--sqlite-cache",
    "--json-report",
    "--json-report-file",
    "--output",
    "--output-file",
    "--outfile",
    "--report",
    "--report-file",
    "--write",
    "--install",
    "--result-log",
    "--log-file",
    "--override-ini",
    "--snapshot-update",
    "--update-snapshots",
    "--unsafe-fixes",
    "-o",
    "install",
    "uninstall",
    "delete",
    "remove",
}
_OUTPUT_ARGUMENT_PREFIXES = (
    "--basetemp=",
    "--cache-dir=",
    "--cov=",
    "--cov-config=",
    "--cov-report=",
    "--html=",
    "--junitxml=",
    "--json-report-file=",
    "--output=",
    "--output-file=",
    "--outfile=",
    "--report=",
    "--report-file=",
    "--result-log=",
    "--log-file=",
    "--override-ini=",
    "--write=",
)
_PYTEST_CACHE_ARGUMENTS = {
    "--failed-first",
    "--ff",
    "--last-failed",
    "--lf",
}
_SHELL_METACHARS = ("&&", "||", "|", ";", ">", "<", "`", "$(")


class CheckCommandError(ValueError):
    """Raised when a requested check command is not allowed."""


class ReadOnlyCheckRunner:
    """Run only explicit check commands that pass a strict whitelist."""

    def run_all(
        self,
        project_root: Path,
        commands: tuple[tuple[str, ...], ...],
        timeout_seconds: float,
    ) -> tuple[CheckResult, ...]:
        return tuple(
            self.run(project_root, command, timeout_seconds)
            for command in commands
        )

    def run(
        self,
        project_root: Path,
        command: tuple[str, ...],
        timeout_seconds: float,
    ) -> CheckResult:
        self.validate(command)
        try:
            result = subprocess.run(
                list(_readonly_execution_command(command)),
                cwd=project_root,
                check=False,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_seconds,
                env=_readonly_environment(),
            )
        except subprocess.TimeoutExpired as error:
            return CheckResult(
                command=command,
                status="timeout",
                exit_code=None,
                stdout=redacted_text(error.stdout or ""),
                stderr=redacted_text(error.stderr or str(error)),
            )
        except OSError as error:
            return CheckResult(
                command=command,
                status="failed",
                exit_code=None,
                stdout="",
                stderr=redacted_text(str(error)),
            )
        return CheckResult(
            command=command,
            status="success" if result.returncode == 0 else "failed",
            exit_code=result.returncode,
            stdout=redacted_text(result.stdout),
            stderr=redacted_text(result.stderr),
        )

    def validate(self, command: tuple[str, ...]) -> None:
        if not command or not command[0].strip():
            raise CheckCommandError(
                "Check command must contain an executable."
            )
        executable = Path(command[0]).name.lower()
        if executable in _SHELL_EXECUTABLES:
            raise CheckCommandError("Shell executables are not allowed.")
        if executable in _DANGEROUS_EXECUTABLES:
            raise CheckCommandError("Installer or deletion commands are not allowed.")
        if executable in _DIRECT_ALLOWED_EXECUTABLES:
            _validate_tool_command(executable, command[1:])
            return
        if executable.startswith("python") or executable == "py.exe":
            module_name = _validate_python_module_command(command)
            _validate_tool_command(module_name, command[3:])
            return
        raise CheckCommandError(
            "Check command executable is not in the allowed read-only list."
        )


def _validate_python_module_command(command: tuple[str, ...]) -> str:
    if len(command) < 3 or command[1] != "-m":
        raise CheckCommandError(
            "Python check commands must use a whitelisted module via -m."
        )
    module_name = command[2].split(".", 1)[0]
    if module_name not in _PYTHON_ALLOWED_MODULES:
        raise CheckCommandError("Python module is not allowed for read-only checks.")
    return module_name


def _validate_tool_command(executable: str, arguments: tuple[str, ...]) -> None:
    tool = executable.removesuffix(".exe")
    _validate_arguments(arguments)
    if tool == "ruff":
        _validate_ruff(arguments)
    elif tool == "pytest":
        _validate_pytest(arguments)
    elif tool == "mypy":
        _reject_options(
            arguments,
            {
                "--cache-dir",
                "--install-types",
                "--incremental",
                "--cache-fine-grained",
                "--sqlite-cache",
            },
            "mypy cannot write caches or install types.",
        )
    elif tool == "bandit":
        _reject_options(arguments, {"-o", "--output"}, "bandit output files are not allowed.")
    elif tool == "pyright":
        _reject_options(
            arguments,
            {"--createstub", "--outputjson"},
            "pyright output or stub generation modes are not allowed.",
        )


def _validate_arguments(arguments: tuple[str, ...]) -> None:
    for argument in arguments:
        lowered = argument.lower()
        if lowered in _DANGEROUS_ARGUMENTS:
            raise CheckCommandError("Check command contains a dangerous argument.")
        if (
            lowered.startswith("-o")
            and lowered not in {"-o", "--only", "--override-ini"}
            and not lowered.startswith("--output")
        ):
            raise CheckCommandError(
                "Short output options that can write files are not allowed."
            )
        if any(marker in argument for marker in _SHELL_METACHARS):
            raise CheckCommandError("Shell metacharacters are not allowed in commands.")
        if lowered.startswith(_OUTPUT_ARGUMENT_PREFIXES):
            raise CheckCommandError("Arguments that can write files are not allowed.")
        if lowered in {"-c", "/c"}:
            raise CheckCommandError("Inline command execution is not allowed.")


def _validate_ruff(arguments: tuple[str, ...]) -> None:
    if not arguments:
        raise CheckCommandError("ruff checks must explicitly use the check subcommand.")
    subcommand = arguments[0].lower()
    if subcommand != "check":
        raise CheckCommandError("Only ruff check is allowed; ruff format can write files.")


def _validate_pytest(arguments: tuple[str, ...]) -> None:
    lowered = {argument.lower() for argument in arguments}
    if lowered & _PYTEST_CACHE_ARGUMENTS:
        raise CheckCommandError("pytest cache-dependent modes are not allowed.")


def _reject_options(
    arguments: tuple[str, ...],
    blocked: set[str],
    message: str,
) -> None:
    lowered = {argument.lower() for argument in arguments}
    if lowered & blocked:
        raise CheckCommandError(message)


def _readonly_execution_command(command: tuple[str, ...]) -> tuple[str, ...]:
    executable = Path(command[0]).name.lower()
    if executable.startswith("python") or executable == "py.exe":
        module_name = command[2].split(".", 1)[0]
        arguments = command[3:]
        if module_name == "ruff" and arguments and arguments[0].lower() == "check":
            return (
                command[0],
                command[1],
                command[2],
                arguments[0],
                *_readonly_extra_arguments(module_name, arguments[1:]),
                *arguments[1:],
            )
        return (
            command[0],
            command[1],
            command[2],
            *_readonly_extra_arguments(module_name, arguments),
            *arguments,
        )

    tool = executable.removesuffix(".exe")
    arguments = command[1:]
    if tool == "ruff" and arguments and arguments[0].lower() == "check":
        return (
            command[0],
            arguments[0],
            *_readonly_extra_arguments(tool, arguments[1:]),
            *arguments[1:],
        )
    return (command[0], *_readonly_extra_arguments(tool, arguments), *arguments)


def _readonly_extra_arguments(
    tool: str,
    arguments: tuple[str, ...],
) -> tuple[str, ...]:
    lowered = {argument.lower() for argument in arguments}
    if tool == "pytest":
        return ("-o", "addopts=", "-p", "no:cacheprovider")
    if tool == "ruff" and "--no-cache" not in lowered:
        return ("--no-cache",)
    if tool == "mypy" and "--no-incremental" not in lowered:
        return ("--no-incremental",)
    return ()


def _readonly_environment() -> dict[str, str]:
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    for name in (
        "COVERAGE_FILE",
        "MYPY_CACHE_DIR",
        "PYTEST_ADDOPTS",
        "RUFF_CACHE_DIR",
    ):
        env.pop(name, None)
    return env
