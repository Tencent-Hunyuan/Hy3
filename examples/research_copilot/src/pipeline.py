from __future__ import annotations

from collections.abc import Iterable

from .hy3_client import Hy3Client
from .prompts import (
    COMPARE_SYSTEM_PROMPT,
    QA_SYSTEM_PROMPT,
    REPORT_SYSTEM_PROMPT,
)
from .retriever import DocumentIndex
from .schemas import TextChunk


def _deduplicate(chunks: Iterable[TextChunk]) -> list[TextChunk]:
    """按照文本块编号去除重复内容。"""
    result: list[TextChunk] = []
    seen: set[str] = set()

    for chunk in chunks:
        if chunk.chunk_id not in seen:
            result.append(chunk)
            seen.add(chunk.chunk_id)

    return result


def format_sources(
    chunks: list[TextChunk],
    prefix: str = "S",
) -> str:
    """把文本块整理成带编号的证据文本。"""
    blocks: list[str] = []

    for index, chunk in enumerate(chunks, start=1):
        source_id = f"{prefix}{index}"

        blocks.append(
            f"[{source_id}] 文件：{chunk.file_name}；页码：{chunk.page}\n{chunk.text}"
        )

    return "\n\n---\n\n".join(blocks)


def answer_question(
    client: Hy3Client,
    index: DocumentIndex,
    question: str,
    *,
    temperature: float = 0.9,
) -> tuple[str, list[TextChunk]]:
    """检索相关证据并回答用户问题。"""
    evidence = index.search(question, top_k=7)

    user_prompt = f"""
用户问题：

{question}

证据片段：

{format_sources(evidence)}
""".strip()

    messages: list[dict[str, str]] = [
        {
            "role": "system",
            "content": QA_SYSTEM_PROMPT,
        },
        {
            "role": "user",
            "content": user_prompt,
        },
    ]

    answer = client.complete(
        messages,
        temperature=temperature,
        max_tokens=2200,
        reasoning_effort="high",
    )

    return answer, evidence


def generate_report(
    client: Hy3Client,
    index: DocumentIndex,
    file_name: str,
    *,
    temperature: float = 0.9,
) -> tuple[str, list[TextChunk]]:
    """为单篇文档生成结构化研读报告。"""
    queries = [
        "研究背景 研究问题 目标 贡献",
        "模型 方法 假设 变量 公式 算法 步骤",
        "数据 实验 数值模拟 参数 指标 结果",
        "创新 优点 局限 未来研究 讨论 结论",
    ]

    collected: list[TextChunk] = []

    for query in queries:
        collected.extend(
            index.search(
                query,
                top_k=5,
            )
        )

    evidence = _deduplicate(collected)[:18]

    user_prompt = f"""
请为文件《{file_name}》生成一份结构化研读报告。

证据片段：

{format_sources(evidence)}
""".strip()

    messages: list[dict[str, str]] = [
        {
            "role": "system",
            "content": REPORT_SYSTEM_PROMPT,
        },
        {
            "role": "user",
            "content": user_prompt,
        },
    ]

    report = client.complete(
        messages,
        temperature=temperature,
        max_tokens=5000,
        reasoning_effort="high",
    )

    return report, evidence


def compare_documents(
    client: Hy3Client,
    index_a: DocumentIndex,
    file_a: str,
    index_b: DocumentIndex,
    file_b: str,
    *,
    temperature: float = 0.9,
) -> tuple[str, list[TextChunk], list[TextChunk]]:
    """对两篇文档进行结构化比较。"""
    broad_query = (
        "研究问题 模型 方法 假设 算法 数据 实验 "
        "参数 评价指标 结果 创新 局限"
    )

    evidence_a = index_a.search(
        broad_query,
        top_k=12,
    )

    evidence_b = index_b.search(
        broad_query,
        top_k=12,
    )

    user_prompt = f"""
文档 A：《{file_a}》

{format_sources(evidence_a, prefix="A-S")}

====================

文档 B：《{file_b}》

{format_sources(evidence_b, prefix="B-S")}
""".strip()

    messages: list[dict[str, str]] = [
        {
            "role": "system",
            "content": COMPARE_SYSTEM_PROMPT,
        },
        {
            "role": "user",
            "content": user_prompt,
        },
    ]

    comparison = client.complete(
        messages,
        temperature=temperature,
        max_tokens=6000,
        reasoning_effort="high",
    )

    return comparison, evidence_a, evidence_b