"""
文档分类模块 —— 需求 1 的核心实现。

每次用户查看文档时，调用 Hy3 对文档内容进行自动分类：
- category: 主类别（如「AI/机器学习」「生物信息学」）
- tags: 关键词标签列表
- summary: 一句话摘要
"""

from __future__ import annotations

import json
import re
from typing import Any

from hy3_research_mcp.hy3_client import Hy3Client

# 预定义分类体系，Hy3 必须从中选择，保证分类一致、可聚合
CATEGORY_OPTIONS = [
    "AI/机器学习",
    "编程/软件工程",
    "生物/医学",
    "金融/商业",
    "学术/科研",
    "新闻/时事",
    "技术文档",
    "其他",
]


def classify_document_content(
    hy3: Hy3Client,
    file_path: str,
    content: str,
    reasoning_effort: str = "low",
) -> dict[str, Any]:
    """
    使用 Hy3 对文档内容进行结构化分类。

    Args:
        hy3: Hy3 客户端实例
        file_path: 文件路径（供模型理解文档类型）
        content: 文档正文（会截断以节省 token）
        reasoning_effort: 分类任务较简单，默认 low 即可

    Returns:
        {"category": str, "tags": list[str], "summary": str}
    """
    # 分类只需文档前 3000 字，避免超长文档消耗过多 token
    snippet = content[:3000]

    system = (
        "你是文档分类助手。根据文档内容输出 JSON，不要输出其他文字。\n"
        f"category 必须从以下选项中选择一个：{CATEGORY_OPTIONS}\n"
        '输出格式：{"category": "...", "tags": ["tag1", "tag2"], "summary": "一句话摘要"}'
    )
    user = f"文件路径: {file_path}\n\n文档内容:\n{snippet}"

    raw = hy3.chat(system, user, reasoning_effort=reasoning_effort)  # type: ignore[arg-type]

    return _parse_classification(raw)


def _parse_classification(raw: str) -> dict[str, Any]:
    """
    解析 Hy3 返回的分类 JSON。

    Hy3 有时会在 JSON 外包裹 markdown 代码块，这里做容错处理。
    """
    # 尝试提取 ```json ... ``` 代码块
    match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", raw, re.DOTALL)
    text = match.group(1) if match else raw.strip()

    try:
        data = json.loads(text)
        return {
            "category": data.get("category", "其他"),
            "tags": data.get("tags", [])[:8],  # 最多保留 8 个标签
            "summary": data.get("summary", "")[:200],
        }
    except json.JSONDecodeError:
        # Hy3 未返回合法 JSON 时的兜底分类
        return {
            "category": "其他",
            "tags": [],
            "summary": raw[:200] if raw else "分类失败",
        }
