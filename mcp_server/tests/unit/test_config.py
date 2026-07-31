import pytest

import hy3_dev_mcp.config as config
from hy3_dev_mcp.config import ConfigurationError, Settings


def test_optional_configuration_allows_tool_setup_without_hy3(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda **_: None)
    monkeypatch.delenv("HY3_API_KEY", raising=False)
    monkeypatch.delenv("HY3_BASE_URL", raising=False)
    monkeypatch.delenv("HY3_MODEL", raising=False)

    settings = Settings.from_environment(require_hy3=False)

    assert settings.hy3_api_key is None
    assert settings.hy3_base_url is None
    assert settings.hy3_web_search_model == ""


def test_required_configuration_still_rejects_missing_hy3_settings(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda **_: None)
    monkeypatch.delenv("HY3_API_KEY", raising=False)
    monkeypatch.delenv("HY3_BASE_URL", raising=False)
    monkeypatch.delenv("HY3_MODEL", raising=False)

    with pytest.raises(
        ConfigurationError,
        match="HY3_API_KEY, HY3_BASE_URL, HY3_MODEL",
    ):
        Settings.from_environment()


def test_required_configuration_rejects_missing_hy3_model(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda **_: None)
    monkeypatch.setenv("HY3_API_KEY", "unit-test-hy3-key")
    monkeypatch.setenv("HY3_BASE_URL", "https://hy3.example.invalid/v1")
    monkeypatch.delenv("HY3_MODEL", raising=False)

    with pytest.raises(ConfigurationError, match="HY3_MODEL"):
        Settings.from_environment()


def test_runtime_environment_prefers_explicit_project_env_path(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path,
) -> None:
    env_path = tmp_path / ".env"
    env_path.write_text(
        "HY3_API_KEY=project-key\n"
        "HY3_BASE_URL=https://project.example/v1\n"
        "HY3_MODEL=project-model\n",
        encoding="utf-8",
    )
    calls: list[dict[str, object]] = []

    def fake_load_dotenv(**kwargs: object) -> None:
        calls.append(kwargs)
        monkeypatch.setenv("HY3_API_KEY", "project-key")
        monkeypatch.setenv("HY3_BASE_URL", "https://project.example/v1")
        monkeypatch.setenv("HY3_MODEL", "project-model")

    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("HY3_API_KEY", raising=False)
    monkeypatch.delenv("HY3_BASE_URL", raising=False)
    monkeypatch.delenv("HY3_MODEL", raising=False)
    monkeypatch.setattr(config, "load_dotenv", fake_load_dotenv)

    settings = Settings.from_environment()

    assert settings.hy3_api_key == "project-key"
    assert settings.hy3_base_url == "https://project.example/v1"
    assert settings.hy3_model == "project-model"
    assert settings.hy3_web_search_model == "project-model"
    assert calls == [
        {
            "dotenv_path": env_path,
            "override": False,
            "encoding": "utf-8-sig",
        }
    ]


def test_web_search_model_can_override_the_default(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda **_: None)
    monkeypatch.setenv("HY3_API_KEY", "unit-test-hy3-key")
    monkeypatch.setenv("HY3_BASE_URL", "https://hy3.example.invalid/v1")
    monkeypatch.setenv("HY3_MODEL", "analysis-model")
    monkeypatch.setenv("HY3_WEB_SEARCH_MODEL", "web-search-model")

    settings = Settings.from_environment()

    assert settings.hy3_model == "analysis-model"
    assert settings.hy3_web_search_model == "web-search-model"


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("RESEARCH_SEARCH_QUERY_LIMIT", "0"),
        ("RESEARCH_SEARCH_QUERY_LIMIT", "7"),
        ("RESEARCH_FETCH_CONCURRENCY", "invalid"),
    ],
)
def test_research_budget_configuration_rejects_invalid_values(
    monkeypatch: pytest.MonkeyPatch,
    name: str,
    value: str,
) -> None:
    monkeypatch.setattr(config, "load_dotenv", lambda **_: None)
    monkeypatch.setenv("HY3_API_KEY", "unit-test-hy3-key")
    monkeypatch.setenv("HY3_BASE_URL", "https://hy3.example.invalid/v1")
    monkeypatch.setenv("HY3_MODEL", "analysis-model")
    monkeypatch.setenv(name, value)

    with pytest.raises(ConfigurationError, match=name):
        Settings.from_environment()
