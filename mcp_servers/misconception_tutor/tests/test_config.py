from pathlib import Path

import pytest

from hy3_misconception_tutor.config import ConfigError, Settings


def test_defaults_do_not_require_an_api_key() -> None:
    settings = Settings.from_env({})

    assert settings.api_key is None
    assert settings.model == "hy3"
    assert settings.base_url == "https://tokenhub.tencentmaas.com/v1"
    assert settings.allowed_roots == ()
    assert settings.database_path.name == "study_library.sqlite3"
    assert settings.max_output_tokens == 16_000


def test_allowed_roots_use_platform_path_separator(tmp_path: Path) -> None:
    first = tmp_path / "one"
    second = tmp_path / "two"
    settings = Settings.from_env(
        {"HY3_ALLOWED_ROOTS": f"{first}{__import__('os').pathsep}{second}"}
    )

    assert settings.allowed_roots == (
        first.resolve(strict=False),
        second.resolve(strict=False),
    )


def test_summary_never_contains_the_api_key(tmp_path: Path) -> None:
    settings = Settings.from_env(
        {
            "HY3_API_KEY": "super-secret",
            "HY3_STUDY_DATA_DIR": str(tmp_path),
        }
    )

    summary = settings.check_summary()
    assert summary["api_key_configured"] is True
    assert "super-secret" not in repr(summary)


def test_require_api_key_has_an_actionable_error() -> None:
    settings = Settings.from_env({})

    with pytest.raises(ConfigError, match="Local import and search"):
        settings.require_api_key()


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("HY3_REQUEST_TIMEOUT_SECONDS", "4"),
        ("HY3_MAX_EVIDENCE_CHARS", "not-a-number"),
        ("HY3_MAX_OUTPUT_TOKENS", "999999"),
    ],
)
def test_numeric_limits_are_validated(name: str, value: str) -> None:
    with pytest.raises(ConfigError):
        Settings.from_env({name: value})


def test_reasoning_effort_is_constrained() -> None:
    for invalid in ("extreme", "medium"):
        with pytest.raises(ConfigError, match="HY3_REASONING_EFFORT"):
            Settings.from_env({"HY3_REASONING_EFFORT": invalid})


def test_base_url_must_be_http_or_https() -> None:
    with pytest.raises(ConfigError, match="HY3_BASE_URL"):
        Settings.from_env({"HY3_BASE_URL": "file:///tmp/fake"})


@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("HY3_API_KEY", "${HY3_API_KEY}"),
        ("HY3_ALLOWED_ROOTS", "${env:HY3_ALLOWED_ROOTS}"),
        ("HY3_STUDY_DATA_DIR", "%HY3_STUDY_DATA_DIR%"),
        ("HY3_API_KEY", "REPLACE_WITH_TOKENHUB_API_KEY"),
    ],
)
def test_unexpanded_placeholders_are_rejected(name: str, value: str) -> None:
    with pytest.raises(ConfigError, match="unexpanded"):
        Settings.from_env({name: value})


@pytest.mark.parametrize("name", ["HY3_ALLOWED_ROOTS", "HY3_STUDY_DATA_DIR"])
def test_explicit_paths_must_be_absolute(name: str) -> None:
    with pytest.raises(ConfigError, match="absolute"):
        Settings.from_env({name: "relative/path"})
