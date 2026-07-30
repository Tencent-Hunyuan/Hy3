"""编排层：router → (rag_chain | tools_csv) → 统一返回"""
import json
from dataclasses import dataclass, field

from router import route as _route
from rag_chain import ask as _doc_ask, RAGResult
from tools_csv import query_sales, query_population, query_population_forecast

import config


@dataclass
class Answer:
    question: str
    answer: str = ""          # 非流式：完整回答；流式：最终 chunk 可为空
    category: str = ""
    sources: list[dict] = field(default_factory=list)
    chart_data: list[dict] = field(default_factory=list)
    token: str = ""           # 流式：单次增量文本（非流式时为空）
    is_final: bool = True     # 流式：是否为最后一个 chunk（含完整 metadata）


# ---- 数据查询参数提取 ----

PARAM_PROMPT = """根据用户问题，提取结构化查询参数。

你可以调用的查询函数：
1. query_sales(vehicle_type, start_year, end_year)
   - vehicle_type 可选：乘用车合计 / 轿车 / MPV / SUV
   - 年份范围：2007-2024

2. query_population(region, metric, start_year, end_year)
   - region 可选：全国 / 北京 / 广东 / 上海 等
   - metric 可选：城镇化率 / 总人口 / 出生率 / 死亡率 / 自然增长率 / 城镇人口 / 乡村人口
   - 年份范围：2015-2024（城镇化率），2017-2024（其他指标）

3. query_population_forecast(metric, start_year, end_year)
   - metric 可选：总人口 / 劳动年龄人口 / 购车主力人口 / 老年人口 / 老龄化率 / 少儿人口
   - 年份范围：2021-2050（人口中长期预测）

请输出一个 JSON 对象：
{"queries": [{"fn": "query_sales"|"query_population"|"query_population_forecast", "args": {...}}]}

注意：涉及"未来"、"预测"、"2050"等超出历史数据年份的问题，优先使用 query_population_forecast。
如果问题涉及多个查询（如对比），可以输出多个查询对象。
如果无法提取参数，输出 {"queries": []}。"""


def _extract_params(question: str) -> list[dict]:
    """用 Hy3 将自然语言问题转为查询参数列表。"""
    client = config.get_chat_client()
    resp = client.chat.completions.create(
        model=config.HY3_CHAT_MODEL,
        messages=[
            {"role": "system", "content": PARAM_PROMPT},
            {"role": "user", "content": question},
        ],
    )
    raw = resp.choices[0].message.content.strip()
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1]
        raw = raw.rsplit("\n```", 1)[0]
    try:
        return json.loads(raw).get("queries", [])
    except json.JSONDecodeError:
        return []


# ---- 数据摘要生成 ----

SUMMARY_PROMPT = """你是一个数据分析助手。根据以下查询结果，用自然语言回答用户问题。

规则：
1. 简洁、准确、用中文回答。
2. 数字保留一位小数。
3. 如果数据中有趋势信息，描述趋势并指出关键拐点。
4. 不要复述问题，直接给出分析结论。"""


def _summarize_data(question: str, query_results: list[dict]) -> str:
    """用 Hy3 将查询结果总结为自然语言。"""
    data_text = json.dumps(query_results, ensure_ascii=False, indent=2)
    if len(data_text) > 5000:
        data_text = data_text[:5000] + "\n...(截断)"

    client = config.get_chat_client()
    resp = client.chat.completions.create(
        model=config.HY3_CHAT_MODEL,
        messages=[
            {"role": "system", "content": SUMMARY_PROMPT},
            {"role": "user", "content": f"问题：{question}\n\n数据：\n{data_text}"},
        ],
    )
    return resp.choices[0].message.content


# ---- 主编排 ----

def answer(question: str,
           top_k: int = 8,
           doc_type: str = None,
           score_threshold: float = 0.35) -> Answer:
    """统一入口：路由 → 执行 → 返回 Answer

    Args:
        question: 用户问题
        top_k: 文档检索召回条数
        doc_type: 文档类型过滤 (None/'policy'/'paper')
        score_threshold: 相似度阈值
    """
    intent = _route(question)
    category = intent["category"]
    intent_doc_type = intent.get("doc_type")
    # 路由返回的 'null' 字符串归一化为 Python None
    if intent_doc_type in ("null", "None", ""):
        intent_doc_type = None
    # 优先使用用户传入的 doc_type，其次用路由推断的
    effective_doc_type = doc_type or intent_doc_type

    # ---- reject ----
    if category == "reject":
        return Answer(
            question=question,
            answer="抱歉，我只能回答中国乘用车领域相关的问题。",
            category=category,
        )

    # ---- data_qa ----
    if category == "data_qa":
        queries = _extract_params(question)
        if not queries:
            return Answer(
                question=question,
                answer="未能从问题中提取到有效的查询参数，请尝试更具体地描述您的问题。",
                category=category,
            )

        results = []
        chart_data = []
        for q in queries:
            fn_name = q["fn"]
            args = q["args"]
            if fn_name == "query_sales":
                r = query_sales(**args)
            elif fn_name == "query_population":
                r = query_population(**args)
            else:
                continue
            results.append(r)
            chart_data.extend(r.get("records", []))

        answer_text = _summarize_data(question, results)
        return Answer(
            question=question,
            answer=answer_text,
            category=category,
            chart_data=chart_data,
        )

    # ---- doc_qa ----
    if category == "doc_qa":
        result = _doc_ask(question, top_k=top_k, doc_type=effective_doc_type,
                          score_threshold=score_threshold)
        return Answer(
            question=question,
            answer=result.answer,
            category=category,
            sources=result.sources,
        )

    # ---- hybrid: 并行 doc + data ----
    if category == "hybrid":
        doc_result = _doc_ask(question, top_k=top_k, doc_type=effective_doc_type,
                              score_threshold=score_threshold)

        queries = _extract_params(question)
        data_results = []
        chart_data = []
        if queries:
            for q in queries:
                fn_name = q["fn"]
                args = q["args"]
                if fn_name == "query_sales":
                    r = query_sales(**args)
                elif fn_name == "query_population":
                    r = query_population(**args)
                else:
                    continue
                data_results.append(r)
                chart_data.extend(r.get("records", []))

        # 融合
        context_parts = []
        if doc_result.answer and doc_result.answer != "依据现有资料无法回答该问题。":
            context_parts.append(f"<文档分析>\n{doc_result.answer}\n</文档分析>")
        if data_results:
            data_json = json.dumps(data_results, ensure_ascii=False, indent=2)
            context_parts.append(f"<数据分析>\n{data_json}\n</数据分析>")

        if not context_parts:
            return Answer(question=question, answer="依据现有资料无法回答该问题。", category=category)

        context = "\n\n".join(context_parts)
        client = config.get_chat_client()
        resp = client.chat.completions.create(
            model=config.HY3_CHAT_MODEL,
            messages=[
                {
                    "role": "system",
                    "content": "你是专业的数据分析师。根据文档分析和数据结果，融合回答用户问题。用中文，简洁准确。",
                },
                {"role": "user", "content": f"问题：{question}\n\n{context}"},
            ],
        )
        return Answer(
            question=question,
            answer=resp.choices[0].message.content,
            category=category,
            sources=doc_result.sources if doc_result.has_sources() else [],
            chart_data=chart_data,
        )

    # fallback
    return Answer(question=question, answer="无法处理该类型的问题。", category=category)


# ============================================================
# 流式生成器
# ============================================================

def _stream_chat(messages: list[dict]) -> "generator[str]":
    """底层流式 Chat 调用，逐 token yield。

    兼容处理：
    - 推理模型先发 reasoning_content（思考过程），后发 content（答案）
    - 仅 yield content，跳过 reasoning
    - event.choices 为空时（如最后一个 chunk）跳过
    """
    client = config.get_chat_client()
    stream = client.chat.completions.create(
        model=config.HY3_CHAT_MODEL,
        messages=messages,
        stream=True,
    )
    for event in stream:
        # 部分事件无 choices（如 [DONE] 或 reasoning 阶段元信息）
        if not getattr(event, "choices", None):
            continue
        delta = event.choices[0].delta
        # 兼容 reasoning_content（推理过程，不输出给用户）
        # 仅取实际 content
        content = getattr(delta, "content", None)
        if content:
            yield content


def _stream_or_fallback(messages: list[dict]) -> "generator[str]":
    """流式优先；如果流式 0 tokens（被推理吃光或超时），回退到同步调用。"""
    tokens = []
    for token in _stream_chat(messages):
        tokens.append(token)
        yield token
    # 若流式没出任何 content token，回退到同步
    if not tokens:
        client = config.get_chat_client()
        resp = client.chat.completions.create(
            model=config.HY3_CHAT_MODEL,
            messages=messages,
        )
        content = resp.choices[0].message.content or ""
        if content:
            yield content


def answer_stream(question: str,
                  top_k: int = 8,
                  doc_type: str = None,
                  score_threshold: float = 0.35):
    """流式统一入口：yield Answer(token=增量文本) × N，最后 yield Answer(is_final=True)。

    用法（Streamlit）：
        full = ""
        for chunk in answer_stream(q):
            if chunk.is_final:
                final = chunk   # 含 sources + chart_data
            else:
                full += chunk.token
                yield chunk.token
    """
    # ---- Step 1: 路由 ----
    intent = _route(question)
    category = intent["category"]
    intent_doc_type = intent.get("doc_type")
    # 路由返回的 'null' 字符串归一化为 Python None（否则会作为字面值传入 where 过滤）
    if intent_doc_type in ("null", "None", ""):
        intent_doc_type = None
    effective_doc_type = doc_type or intent_doc_type

    # ---- reject ----
    if category == "reject":
        yield Answer(
            question=question,
            answer="抱歉，我只能回答中国乘用车领域相关的问题。",
            category=category,
            is_final=True,
        )
        return

    # ---- doc_qa (可流式) ----
    if category == "doc_qa":
        from retriever import search
        from rag_chain import _format_context, _format_sources, SYSTEM_PROMPT as RAG_SYSTEM_PROMPT

        # 检索（同步完成）
        chunks = search(question, top_k=top_k * 2, doc_type=effective_doc_type)
        chunks = [c for c in chunks if c["score"] >= score_threshold]
        if len(chunks) > top_k:
            chunks = chunks[:top_k]

        if not chunks:
            # 兜底：无检索内容时让 LLM 给出通用回答（含免责声明）
            messages = _build_general_messages(question, hint="未检索到相关文档，请基于通用知识作答，但需在回答开头声明「以下回答未基于检索资料，仅供参考」。")
            for token in _stream_or_fallback(messages):
                yield Answer(question=question, token=token, category=category, is_final=False)
            yield Answer(question=question, answer="", category=category, is_final=True)
            return

        # 组装 messages → 流式生成
        context_text = _format_context(chunks)
        messages = [
            {"role": "system", "content": RAG_SYSTEM_PROMPT},
            {"role": "user", "content": f"<参考资料>\n{context_text}\n</参考资料>\n\n问题：{question}"},
        ]

        for token in _stream_or_fallback(messages):
            yield Answer(question=question, token=token, category=category, is_final=False)

        yield Answer(
            question=question,
            answer="",
            category=category,
            sources=_format_sources(chunks),
            is_final=True,
        )
        return

    # ---- data_qa / hybrid（先执行工具，再流式输出解读） ----
    if category == "data_qa":
        queries = _extract_params(question)
        if not queries:
            # 兜底：参数提取失败 → 让 LLM 通用回答
            messages = _build_general_messages(question, hint="未能从问题中提取结构化查询参数。请基于通用知识作答，但需在回答开头声明「未基于结构化数据查询，回答仅供参考」。")
            for token in _stream_or_fallback(messages):
                yield Answer(question=question, token=token, category=category, is_final=False)
            yield Answer(question=question, answer="", category=category, is_final=True)
            return
        results, chart_data = _run_queries(queries)
        # 过滤掉空结果（避免把空 records 喂给 LLM）
        non_empty = [r for r in results if r.get("records")]
        if not non_empty:
            # 兜底：查询返回空 → 让 LLM 通用回答
            messages = _build_general_messages(question, hint="数据查询返回空结果（可能数据未覆盖所查年份/区域）。请基于通用知识作答，但需在回答开头声明「查询未命中数据，回答仅供参考」。")
            for token in _stream_or_fallback(messages):
                yield Answer(question=question, token=token, category=category, is_final=False)
            yield Answer(question=question, answer="", category=category,
                         chart_data=chart_data, is_final=True)
            return
        messages = [
            {"role": "system", "content": SUMMARY_PROMPT},
            {"role": "user", "content": f"问题：{question}\n\n数据：\n{json.dumps(non_empty, ensure_ascii=False, indent=2)}"},
        ]
        for token in _stream_or_fallback(messages):
            yield Answer(question=question, token=token, category=category, is_final=False)
        yield Answer(question=question, answer="", category=category,
                     chart_data=chart_data, is_final=True)
        return

    if category == "hybrid":
        doc_result = _doc_ask(question, top_k=top_k, doc_type=effective_doc_type,
                              score_threshold=score_threshold)
        queries = _extract_params(question)
        results, chart_data = ([], [])
        if queries:
            results, chart_data = _run_queries(queries)

        # 仅保留非空的文档分析 + 非空的数据
        context_parts = []
        if doc_result.has_sources() and doc_result.answer and doc_result.answer != "依据现有资料无法回答该问题。":
            context_parts.append(f"<文档分析>\n{doc_result.answer}\n</文档分析>")
        non_empty_data = [r for r in results if r.get("records")]
        if non_empty_data:
            context_parts.append(f"<数据分析>\n{json.dumps(non_empty_data, ensure_ascii=False, indent=2)}\n</数据分析>")

        if not context_parts:
            # 兜底：文档+数据都空 → 让 LLM 通用回答
            messages = _build_general_messages(question, hint="未检索到相关文档与数据。请基于通用知识作答，但需在回答开头声明「以下回答未基于检索资料，仅供参考」。")
            for token in _stream_or_fallback(messages):
                yield Answer(question=question, token=token, category=category, is_final=False)
            yield Answer(question=question, answer="", category=category,
                         chart_data=chart_data, is_final=True)
            return

        context = "\n\n".join(context_parts)
        messages = [
            {"role": "system", "content": "你是专业的数据分析师。根据文档分析和数据结果，融合回答用户问题。用中文，简洁准确。"},
            {"role": "user", "content": f"问题：{question}\n\n{context}"},
        ]
        for token in _stream_or_fallback(messages):
            yield Answer(question=question, token=token, category=category, is_final=False)
        yield Answer(question=question, answer="", category=category,
                     sources=doc_result.sources if doc_result.has_sources() else [],
                     chart_data=chart_data, is_final=True)
        return

    # fallback
    yield Answer(question=question, answer="无法处理该类型的问题。", category=category, is_final=True)


def _build_general_messages(question: str, hint: str = "") -> list[dict]:
    """构建无检索内容时的通用回答 messages。"""
    sys_prompt = (
        "你是中国乘用车领域的知识助手。请基于通用知识回答用户问题。"
        "回答简洁、准确、用中文。如果不确定，明确说明哪些部分是推测。"
    )
    if hint:
        sys_prompt += f"\n\n注意：{hint}"
    return [
        {"role": "system", "content": sys_prompt},
        {"role": "user", "content": question},
    ]


def _run_queries(queries: list[dict]) -> tuple[list[dict], list[dict]]:
    """执行数据查询列表，返回 (results, chart_data)。"""
    results = []
    chart_data = []
    for q in queries:
        fn_name = q["fn"]
        args = q["args"]
        if fn_name == "query_sales":
            r = query_sales(**args)
        elif fn_name == "query_population":
            r = query_population(**args)
        else:
            continue
        results.append(r)
        chart_data.extend(r.get("records", []))
    return results, chart_data


# ---- CLI 测试 ----

if __name__ == "__main__":
    import sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    tests = [
        "2015到2024年 SUV 销量变化趋势如何？哪一年增速最高？",
        "全国城镇化率从2015到2024年提升了多少？",
    ]
    for q in tests:
        ans = answer(q)
        print(f"\nQ: {q}")
        print(f"Category: {ans.category}")
        print(f"A: {ans.answer}")
        if ans.chart_data:
            print(f"Chart: {len(ans.chart_data)} data points")
