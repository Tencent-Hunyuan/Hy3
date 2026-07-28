"""真实数据驱动：用 tests/data/skills/ 下真实的技能 Markdown 验证加载与渲染。"""
from __future__ import annotations

from pathlib import Path

from features.skills import discover_skills, load_skill, render

DATA_SKILLS = Path(__file__).parent / "data" / "skills"


def test_discover_real_skill():
    skills = discover_skills(DATA_SKILLS)
    assert len(skills) == 1
    s = skills[0]
    assert s.name == "git_commit"
    assert "规范化提交" in s.description
    assert "git status" in s.body


def test_load_skill_frontmatter_real():
    s = load_skill(DATA_SKILLS / "git_commit.md")
    assert s.trigger == "用户要求提交/commit 代码，或准备合入分支"
    assert "git add -A" in s.body


def test_render_real_skill():
    skills = discover_skills(DATA_SKILLS)
    out = render(skills)
    assert "git_commit" in out
    assert "git add -A" in out
    assert "可用技能" in out


def test_render_empty():
    assert render([]) == ""
