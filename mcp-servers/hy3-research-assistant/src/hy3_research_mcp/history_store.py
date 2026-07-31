"""
用户阅读历史持久化模块。

职责：
- 每次用户查看文档时，记录文件路径、时间、分类结果
- 为「个性化推荐」提供历史数据查询

存储方式：本地 JSON 文件（无需数据库，适合 MCP stdio 模式）
存储路径：环境变量 HY3_HISTORY_DIR，默认 ~/.hy3-research/history.json
"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

# 默认历史文件位置
DEFAULT_HISTORY_DIR = Path.home() / ".hy3-research"
HISTORY_FILENAME = "reading_history.json"


def _history_path() -> Path:
    """解析历史文件路径，支持通过环境变量自定义目录。"""
    raw = os.environ.get("HY3_HISTORY_DIR", "").strip()
    base = Path(raw).expanduser() if raw else DEFAULT_HISTORY_DIR
    base.mkdir(parents=True, exist_ok=True)
    return base / HISTORY_FILENAME


def _load_records() -> list[dict[str, Any]]:
    """从 JSON 文件加载全部历史记录。"""
    path = _history_path()
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def _save_records(records: list[dict[str, Any]]) -> None:
    """将历史记录写回 JSON 文件。"""
    path = _history_path()
    path.write_text(
        json.dumps(records, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def append_document_view(
    file_path: str,
    classification: dict[str, Any],
    content_preview: str = "",
    max_preview: int = 300,
) -> dict[str, Any]:
    """
    追加一条「用户查看文档」记录。

    Args:
        file_path: 文档路径
        classification: Hy3 返回的分类结果（category, tags, summary 等）
        content_preview: 文档内容摘要，便于后续推荐时理解上下文

    Returns:
        刚写入的完整记录 dict
    """
    record = {
        "id": len(_load_records()) + 1,
        "file_path": str(Path(file_path).resolve()),
        "viewed_at": datetime.now(timezone.utc).isoformat(),
        # 分类字段 —— 需求 1 的核心输出
        "category": classification.get("category", "未分类"),
        "tags": classification.get("tags", []),
        "summary": classification.get("summary", ""),
        "content_preview": content_preview[:max_preview],
    }
    records = _load_records()
    records.append(record)
    _save_records(records)
    return record


def get_all_records(limit: int = 50) -> list[dict[str, Any]]:
    """获取最近 N 条阅读记录（按时间倒序）。"""
    records = _load_records()
    return list(reversed(records[-limit:]))


def get_interest_profile() -> dict[str, Any]:
    """
    从历史记录聚合用户兴趣画像。

    用于需求 2：根据之前的数据构造搜索关键词和推荐主题。
    统计每个 category 出现次数、高频 tags。
    """
    records = _load_records()
    if not records:
        return {"categories": {}, "top_tags": [], "recent_topics": [], "total_views": 0}

    category_count: dict[str, int] = {}
    tag_count: dict[str, int] = {}

    for rec in records:
        cat = rec.get("category", "未分类")
        category_count[cat] = category_count.get(cat, 0) + 1
        for tag in rec.get("tags", []):
            tag_count[tag] = tag_count.get(tag, 0) + 1

    # 按出现频次排序，取 Top 标签
    top_tags = sorted(tag_count.keys(), key=lambda t: tag_count[t], reverse=True)[:10]

    # 最近阅读的主题摘要（用于构造搜索 query）
    recent_topics = [
        rec.get("summary") or rec.get("category", "")
        for rec in records[-5:]
        if rec.get("summary") or rec.get("category")
    ]

    return {
        "categories": category_count,
        "top_tags": top_tags,
        "recent_topics": recent_topics,
        "total_views": len(records),
    }


def build_search_queries_from_history(max_queries: int = 3) -> list[str]:
    """
    根据历史兴趣自动生成网页搜索关键词。

    需求 2 的第一步：把用户过往阅读偏好转化为 search_web 的 query。
    """
    profile = get_interest_profile()
    queries: list[str] = []

    # 策略 1：用最高频分类 + "latest" 搜最新内容
    if profile["categories"]:
        top_category = max(profile["categories"], key=profile["categories"].get)
        queries.append(f"{top_category} latest research 2026")

    # 策略 2：用高频标签组合搜索
    if profile["top_tags"]:
        tag_q = " ".join(profile["top_tags"][:3])
        queries.append(f"{tag_q} latest news")

    # 策略 3：用最近阅读的摘要延伸
    for topic in profile["recent_topics"][:2]:
        if topic and topic not in queries:
            queries.append(f"{topic[:80]} latest updates")

    return queries[:max_queries]
