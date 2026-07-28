from pathlib import Path

from agent.agent import AgentEngine
from agent.llm_client import ChatResult
from features.skills import discover_skills, load_skill, render


def test_load_skill_frontmatter(tmp_path):
    p = tmp_path / "git_commit.md"
    p.write_text(
        "---\n"
        "name: git_commit\n"
        "description: 规范化提交\n"
        "trigger: 用户要求提交代码\n"
        "---\n"
        "1. 运行 git status\n"
        "2. git add -A\n",
        encoding="utf-8",
    )
    s = load_skill(p)
    assert s.name == "git_commit"
    assert s.description == "规范化提交"
    assert s.trigger == "用户要求提交代码"
    assert "git add -A" in s.body


def test_discover_and_render(tmp_path):
    (tmp_path / "a.md").write_text(
        "---\nname: a\ndescription: 技能A\ntrigger: 当A\n---\n步骤A", encoding="utf-8"
    )
    (tmp_path / "b.md").write_text(
        "---\nname: b\ndescription: 技能B\ntrigger: 当B\n---\n步骤B", encoding="utf-8"
    )
    skills = discover_skills(tmp_path)
    assert len(skills) == 2
    out = render(skills)
    assert "技能A" in out and "技能B" in out
    assert render([]) == ""


def test_engine_injects_skills(tmp_path):
    skills_dir = tmp_path / "skills"
    skills_dir.mkdir()
    (skills_dir / "s.md").write_text(
        "---\nname: s\ndescription: 技能S\ntrigger: 当S\n---\n执行S", encoding="utf-8"
    )

    captured = {}

    class FakeClient:
        def chat(self, messages, tools=None):
            captured["messages"] = messages
            return ChatResult(content="ok", tool_calls=[])

    eng = AgentEngine(FakeClient(), workspace=tmp_path, skills_dir=str(skills_dir))
    list(eng.run("hi"))
    sys_text = captured["messages"][0]["content"]
    assert "执行S" in sys_text
    assert "技能S" in sys_text
