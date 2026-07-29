"""
Tool 3: 生成研究报告
基于分析结果生成结构化 Markdown 报告
"""

from src.hy3_client import Hy3Client


def generate_report(
    title: str,
    analysis: str,
    format_type: str = "详细报告",
) -> str:
    """基于分析结果生成结构化研究报告

    Args:
        title: 报告标题
        analysis: 分析内容（来自 deep_analyze 的输出）
        format_type: 报告格式类型（"详细报告" / "精简摘要" / "PPT大纲"）

    Returns:
        结构化 Markdown 报告
    """
    client = Hy3Client(timeout=360)

    format_instructions = {
        "详细报告": """
请生成一份完整的研究报告，包含以下章节：
1. **摘要** - 核心发现的简要概述
2. **背景** - 主题背景介绍
3. **主要发现** - 详细阐述关键发现
4. **深度分析** - 对发现进行解读
5. **结论与建议** - 总结和行动建议
6. **参考资料** - 信息来源
""",
        "精简摘要": """
请生成一份简洁的摘要报告，包含：
1. **核心结论** - 一句话总结
2. **关键要点** - 3-5个要点
3. **建议** - 下一步行动
""",
        "PPT大纲": """
请生成一份PPT大纲格式，包含：
1. **封面页** - 标题
2. **目录页**
3. **每页标题 + 要点**（5-8页）
4. **总结页**
""",
    }

    instruction = format_instructions.get(format_type, format_instructions["详细报告"])

    system_prompt = """你是一位报告撰写专家。根据分析内容生成 Markdown 报告，结构清晰、语言专业。用中文。直接输出，不要额外说明。"""

    user_prompt = f"""## 报告标题
{title}

## 分析内容
{analysis}

## 报告格式要求
{instruction}

请生成报告。"""

    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    return client.chat(messages, reasoning_effort="no_think", max_tokens=4096)
