"""
Tool 2: 深度分析
调用 Hy3 对给定信息进行深度推理分析
"""

from src.hy3_client import Hy3Client


def deep_analyze(topic: str, context: str, focus: str = "全面分析") -> str:
    """调用 Hy3 对给定主题和上下文进行深度分析

    Args:
        topic: 分析主题
        context: 参考材料（可以是搜索结果、文档等）
        focus: 分析侧重点（如"技术趋势"、"优劣势对比"、"可行性评估"等）

    Returns:
        分析结论文本
    """
    # high 推理模式耗时长，设置 300 秒超时
    client = Hy3Client(timeout=600)

    system_prompt = """你是一位资深研究分析师。请基于用户提供的上下文信息，对指定主题进行深度分析。

分析要求：
1. 深入透彻，不要停留在表面
2. 有理有据，引用上下文中的具体信息
3. 结构清晰，使用标题和要点
4. 指出关键发现和见解
5. 如有不足或矛盾之处，也请指出

请用中文回复。"""

    user_prompt = f"""## 分析主题
{topic}

## 分析侧重点
{focus}

## 参考材料
{context}

请对以上主题进行深度分析。"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    # 使用 high 推理强度进行深度分析
    return client.chat(messages, reasoning_effort="high", max_tokens=4096)
