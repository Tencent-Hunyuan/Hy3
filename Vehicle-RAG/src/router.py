"""意图路由：用 Hy3 Chat 判断用户问题应走哪条链路。

返回类别：
  - doc_qa    仅需文档检索（政策/论文）
  - data_qa   仅需结构化数据查询（销量/人口）
  - hybrid    同时需要文档 + 数据
  - reject    无关/闲聊问题
"""
import json

import config

ROUTER_PROMPT = """你是一个意图分类器。根据用户问题，判断应走哪条链路。

可选类别：
- "doc_qa": 问题需要查阅政策文件或学术论文来回答（如政策条款、研究结论、技术分析等）
- "data_qa": 问题可以用结构化数据（销售数据、人口统计数据）直接回答（如某年销量、某地区城镇化率、趋势等）
- "hybrid": 问题需要同时结合文档内容和数据才能完满回答
- "reject": 与汽车行业无关的问题（如天气、编程、个人情感等）

数据可用类型参考：
- 乘用车销量数据 (2007–2024)：轿车/MPV/SUV/总量, 绝对量+同比增速
- 人口统计数据 (2015–2024)：分地区城镇人口比重、城乡构成、出生率
- 人口中长期预测 (2021–2050)：总人口、劳动年龄人口、老年人口、老龄化率、少儿人口

请仅输出一个 JSON 对象：
{"category": "...", "doc_type": "policy/paper/null", "reason": "一句话说明理由"}

doc_type 规则：
- "policy": 问题明确指向《关于促进汽车消费的若干措施》这类政策文件
- "paper": 问题明确指向学术研究或论文（如"双积分政策研究"、"市场结构预测"等）
- "null": 不确定时或两者都可能时设为 null（默认搜索全部文档）"""


def route(question: str) -> dict:
    """分析用户意图。

    Returns:
        {"category": "doc_qa"|"data_qa"|"hybrid"|"reject",
         "doc_type": "policy"|"paper"|None,
         "reason": "..."}
    """
    client = config.get_chat_client()

    resp = client.chat.completions.create(
        model=config.HY3_CHAT_MODEL,
        messages=[
            {"role": "system", "content": ROUTER_PROMPT},
            {"role": "user", "content": question},
        ],
    )

    raw = resp.choices[0].message.content.strip()
    # 清理可能的 markdown 包裹
    if raw.startswith("```"):
        raw = raw.split("\n", 1)[-1]
        raw = raw.rsplit("\n```", 1)[0]

    try:
        result = json.loads(raw)
    except json.JSONDecodeError:
        # fallback：默认走文档检索
        result = {
            "category": "doc_qa",
            "doc_type": None,
            "reason": "JSON 解析失败，默认走文档检索",
        }

    return result


if __name__ == "__main__":
    import sys, io
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

    cases = [
        "《关于促进汽车消费的若干措施》里对新能源车有什么支持政策？",
        "2015到2024年 SUV 销量变化趋势如何？",
        "结合双积分政策研究和实际销量数据，评价中国电动车政策效果",
        "今天天气怎么样？",
    ]
    for q in cases:
        r = route(q)
        print(f"Q: {q}")
        print(f"  → {r['category']} | doc_type={r.get('doc_type')} | {r.get('reason')}")
        print()
