"""RAG 问答链：检索 → 拼装上下文 → Hy3 Chat 生成 + 引用标注"""
from dataclasses import dataclass, field

from retriever import search

import config


@dataclass
class RAGResult:
    """RAG 问答结果"""
    question: str
    answer: str
    sources: list[dict] = field(default_factory=list)

    def has_sources(self) -> bool:
        return len(self.sources) > 0


# ---- 系统提示词 ----

SYSTEM_PROMPT = """你是中国乘用车领域的知识助手。你必须依据下方<参考资料>中的内容回答问题。

规则：
1. 只使用参考资料中提供的信息作答，不得编造或使用外部知识。
2. 回答时应综合多份参考资料的内容，形成完整答复。
3. 至少引用 1-2 处来源标注 [来源: 文件名 p页码]。
4. 参考资料可能包含中文和英文内容，请统一用中文回答。
5. 只有资料确实完全不含任何相关信息时才说"依据现有资料无法确定"。
6. 回答简洁专业、有条理，不要复述问题。"""


# ---- 上下文拼装 ----

def _format_context(chunks: list[dict]) -> str:
    """将检索结果拼装为带编号的上下文块。"""
    parts = []
    for i, c in enumerate(chunks, 1):
        src = f"{c['source']} p{c['page']}"
        parts.append(f"<资料{i} 来源=\"{src}\">\n{c['text']}\n</资料{i}>")
    return "\n\n".join(parts)


def _format_sources(chunks: list[dict]) -> list[dict]:
    """提取来源摘要。"""
    return [
        {
            "source": c["source"],
            "page": c["page"],
            "doc_type": c["doc_type"],
            "score": round(c["score"], 4),
            "snippet": c["text"][:200],
        }
        for c in chunks
    ]


# ---- 主问答函数 ----

def ask(
    question: str,
    top_k: int = None,
    doc_type: str = None,
    stream: bool = False,
    score_threshold: float = 0.35,
) -> RAGResult:
    """执行 RAG 问答。

    Args:
        question: 用户问题
        top_k: 召回条数，默认 config.TOP_K
        doc_type: 可选过滤 'policy' / 'paper'
        stream: True 时返回生成器，否则返回 RAGResult
        score_threshold: 相似度低于此值的 chunk 丢弃

    Returns:
        RAGResult 或生成器（stream=True 时逐 token yield）
    """
    top_k = top_k or config.TOP_K

    # ① 检索
    chunks = search(question, top_k=top_k * 2, doc_type=doc_type)  # 多召回一些做阈值过滤

    # ② 阈值过滤
    chunks = [c for c in chunks if c["score"] >= score_threshold]
    if len(chunks) > top_k:
        chunks = chunks[:top_k]

    if not chunks:
        return RAGResult(
            question=question,
            answer="依据现有资料无法回答该问题。",
        )

    # ③ 拼装 Prompt
    context = _format_context(chunks)
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"<参考资料>\n{context}\n</参考资料>\n\n问题：{question}"},
    ]

    # ④ 调用 Hy3 Chat
    client = config.get_chat_client()

    if stream:
        return _stream(messages, chunks)
    else:
        resp = client.chat.completions.create(
            model=config.HY3_CHAT_MODEL,
            messages=messages,
        )
        answer = resp.choices[0].message.content
        return RAGResult(
            question=question,
            answer=answer,
            sources=_format_sources(chunks),
        )


def _stream(messages: list[dict], chunks: list[dict]):
    """流式生成器，每个 chunk 返回 RAGResult（answer 为增量文本），最后一个 chunk 带 sources。"""
    client = config.get_chat_client()
    stream = client.chat.completions.create(
        model=config.HY3_CHAT_MODEL,
        messages=messages,
        stream=True,
    )
    full = ""
    for event in stream:
        delta = event.choices[0].delta
        if delta.content:
            full += delta.content
            yield RAGResult(question="", answer=delta.content)
    # 最后一个 chunk 带上 sources
    yield RAGResult(question="", answer="__DONE__", sources=_format_sources(chunks))


# ---- CLI 测试入口 ----

if __name__ == "__main__":
    import sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    test_queries = [
        ("《关于促进汽车消费的若干措施》中新能源车的支持措施有哪些？", "policy"),
        ("双积分政策对中国电动车销量的影响是什么？", "paper"),
    ]

    for q, dt in test_queries:
        print(f"\n{'='*60}")
        print(f"Q: {q}")
        print(f"{'='*60}")

        result = ask(q, top_k=4, doc_type=dt)

        print(f"\nA: {result.answer}")
        if result.has_sources():
            print(f"\n--- 引用来源 ({len(result.sources)} 条) ---")
            for s in result.sources:
                print(f"  [{s['source'][:50]}... p{s['page']}] score={s['score']}")
                print(f"    {s['snippet'][:100]}...")
