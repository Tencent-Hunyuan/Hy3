"""rag_search：可选语义检索（RAG）。

真实启用需要配置 EMBEDDING_BASE_URL / EMBEDDING_API_KEY。未配置时优雅降级，
返回提示并建议改用 search_code，避免打断主流程。
"""
from __future__ import annotations

import os

from tools.base import ToolResult, ok, tool


@tool(
    "rag_search",
    "可选的语义检索（RAG）。未配置 embedding 时降级为提示，请改用 search_code。",
    {
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "语义查询语句"}
        },
        "required": ["query"],
    },
)
def rag_search(args: dict, approve) -> "ToolResult":
    if not (os.getenv("EMBEDDING_BASE_URL") and os.getenv("EMBEDDING_API_KEY")):
        return ok(
            "(RAG 未启用：未配置 EMBEDDING_BASE_URL / EMBEDDING_API_KEY。"
            "请改用 search_code 做关键词检索，或在配置后重建索引。)"
        )
    # 已配置时可在此处实现：分块 -> embedding -> 向量检索 -> 返回 top-k 片段。
    # 超出本次 MVP 范围，留作增强点。
    return ok("(RAG 已配置但尚未构建索引；请先运行索引构建，或改用 search_code。)")
