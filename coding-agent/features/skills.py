"""Skills 技能系统：从 skills/ 目录加载可被 LLM 直接遵循的专家指令。

每个 Skill 是一个 Markdown 文件，结构：
    ---
    name: <唯一名>
    description: <一句话说明>
    trigger: <何时使用该技能>
    ---
    <技能正文：步骤/规范/示例>

加载后通过 render() 拼成系统提示的一段，注入到 agent 的系统消息中，
让模型在合适场景自动套用该技能。
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

_SKILLS_DIR = Path("skills")


@dataclass
class Skill:
    name: str
    description: str
    trigger: str
    body: str


_FRONT = re.compile(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", re.DOTALL)


def load_skill(path: str | Path) -> Skill:
    text = Path(path).read_text(encoding="utf-8")
    m = _FRONT.match(text)
    if not m:
        # 无 frontmatter：以文件名作为 name，全文作为 body
        name = Path(path).stem
        return Skill(name=name, description="", trigger="", body=text.strip())
    meta_raw, body = m.group(1), m.group(2)
    meta: dict[str, str] = {}
    for line in meta_raw.splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            meta[k.strip()] = v.strip()
    return Skill(
        name=meta.get("name", Path(path).stem),
        description=meta.get("description", ""),
        trigger=meta.get("trigger", ""),
        body=body.strip(),
    )


def discover_skills(skills_dir: str | Path = _SKILLS_DIR) -> list[Skill]:
    d = Path(skills_dir)
    if not d.exists():
        return []
    out: list[Skill] = []
    for p in sorted(d.glob("*.md")):
        try:
            out.append(load_skill(p))
        except Exception:
            continue
    return out


def render(skills: list[Skill]) -> str:
    if not skills:
        return ""
    blocks = [
        "## 可用技能（Skills）",
        "当用户意图匹配某技能的 trigger 时，请遵循该技能的步骤执行：",
    ]
    for s in skills:
        head = f"- 【{s.name}】{s.description}".rstrip()
        blocks.append(head)
        if s.trigger:
            blocks.append(f"  触发条件：{s.trigger}")
        blocks.append(f"  步骤：\n{s.body}")
    return "\n".join(blocks)
