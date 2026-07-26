from __future__ import annotations

import sys
from types import ModuleType, SimpleNamespace

import pytest

from hy3_misconception_tutor import __version__, cli

_CONFIG_ENV_NAMES = (
    "HY3_API_KEY",
    "HY3_BASE_URL",
    "HY3_MODEL",
    "HY3_ALLOWED_ROOTS",
    "HY3_STUDY_DATA_DIR",
    "HY3_REQUEST_TIMEOUT_SECONDS",
    "HY3_REASONING_EFFORT",
)


@pytest.fixture(autouse=True)
def clean_config_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in _CONFIG_ENV_NAMES:
        monkeypatch.delenv(name, raising=False)


def test_version_does_not_import_server(capsys: pytest.CaptureFixture[str]) -> None:
    sys.modules.pop("hy3_misconception_tutor.server", None)

    with pytest.raises(SystemExit) as exc_info:
        cli.main(["--version"])

    assert exc_info.value.code == 0
    assert capsys.readouterr().out == f"hy3-misconception-tutor {__version__}\n"
    assert "hy3_misconception_tutor.server" not in sys.modules


def test_check_config_uses_defaults_without_importing_server(
    capsys: pytest.CaptureFixture[str],
) -> None:
    sys.modules.pop("hy3_misconception_tutor.server", None)

    exit_code = cli.main(["--check-config"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert '"api_key_configured": false' in captured.out
    assert '"base_url": "https://tokenhub.tencentmaas.com/v1"' in captured.out
    assert "HY3_ALLOWED_ROOTS is not set" in captured.err
    assert "hy3_misconception_tutor.server" not in sys.modules


def test_check_config_accepts_valid_values_and_redacts_key(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    materials_dir = tmp_path / "materials"
    materials_dir.mkdir()
    data_dir = tmp_path / "data"
    secret = "not-for-output"
    values = {
        "HY3_API_KEY": secret,
        "HY3_BASE_URL": "https://tokenhub.tencentmaas.com/v1",
        "HY3_MODEL": "hy3",
        "HY3_ALLOWED_ROOTS": str(materials_dir),
        "HY3_STUDY_DATA_DIR": str(data_dir),
        "HY3_REQUEST_TIMEOUT_SECONDS": "120",
        "HY3_REASONING_EFFORT": "low",
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)

    exit_code = cli.main(["--check-config"])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert '"api_key_configured": true' in captured.out
    assert captured.err == ""
    assert secret not in captured.out
    assert secret not in captured.err


def test_check_config_rejects_invalid_settings(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    values = {
        "HY3_REQUEST_TIMEOUT_SECONDS": "4",
        "HY3_REASONING_EFFORT": "extreme",
    }
    for name, value in values.items():
        monkeypatch.setenv(name, value)

    exit_code = cli.main(["--check-config"])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "HY3_REASONING_EFFORT" in captured.err or "HY3_REQUEST_TIMEOUT_SECONDS" in captured.err


def test_normal_invocation_starts_stdio_without_ordinary_stdout(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    calls: list[str] = []
    fake_server = ModuleType("hy3_misconception_tutor.server")
    fake_server.mcp = SimpleNamespace(run=lambda *, transport: calls.append(transport))
    monkeypatch.setitem(sys.modules, "hy3_misconception_tutor.server", fake_server)

    exit_code = cli.main([])

    captured = capsys.readouterr()
    assert exit_code == 0
    assert calls == ["stdio"]
    assert captured.out == ""
    assert captured.err == ""
