from hy3_mcp.config import Settings


def test_settings_from_environment(monkeypatch):
    monkeypatch.setenv("HY3_BASE_URL", "https://example.test/v1/")
    monkeypatch.setenv("HY3_API_KEY", "secret")
    monkeypatch.setenv("HY3_MODEL", "hy3")
    monkeypatch.setenv("HY3_REASONING_EFFORT", "high")
    settings = Settings.from_environment()
    assert settings.base_url == "https://example.test/v1"
    assert settings.validate() == []


def test_settings_reject_invalid_reasoning(monkeypatch):
    monkeypatch.setenv("HY3_REASONING_EFFORT", "invalid")
    assert Settings.from_environment().validate()
