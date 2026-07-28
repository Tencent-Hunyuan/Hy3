"""真实数据驱动：用真实环境变量验证 Config.load 的解析与优先级。"""
from __future__ import annotations

import pytest

from agent.config import Config


def test_load_from_env(monkeypatch):
    monkeypatch.setenv("API_KEY", "k1")
    monkeypatch.setenv("PROVIDER", "anthropic")
    monkeypatch.setenv("SKILLS_DIR", "my_skills")
    monkeypatch.setenv("REASONING_EFFORT", "high")
    monkeypatch.setenv("MODEL", "hy3-pro")
    c = Config.load()
    assert c.api_key == "k1"
    assert c.provider == "anthropic"
    assert c.skills_dir == "my_skills"
    assert c.reasoning_effort == "high"
    assert c.model == "hy3-pro"


def test_override_beats_env(monkeypatch):
    monkeypatch.setenv("API_KEY", "envk")
    c = Config.load(api_key="over")
    assert c.api_key == "over"


def test_load_missing_key_raises(monkeypatch):
    monkeypatch.delenv("API_KEY", raising=False)
    monkeypatch.delenv("HY3_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ValueError):
        Config.load()


def test_auto_approve_from_env(monkeypatch):
    monkeypatch.setenv("API_KEY", "k")
    monkeypatch.setenv("AUTO_APPROVE", "true")
    assert Config.load().auto_approve is True
