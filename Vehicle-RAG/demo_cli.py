"""CLI Demo：端到端 RAG 问答（支持文档+数据全链路）

用法：
    python demo_cli.py
"""
import sys, io, os
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from orchestrator import answer


def run_demo(title: str, question: str):
    print(f"\n{'='*60}")
    print(f"Demo: {title}")
    print(f"{'='*60}")
    print(f"Q: {question}")
    ans = answer(question)
    print(f"\n[{ans.category}]")
    print(f"\n{ans.answer}")
    if ans.sources:
        print(f"\n  引用来源 ({len(ans.sources)}):")
        for s in ans.sources[:3]:
            print(f"    [{s['source'][:50]} p{s['page']}]")
    if ans.chart_data:
        print(f"\n  数据点: {len(ans.chart_data)} 条")


def main():
    print("=" * 60)
    print("中国乘用车 RAG 问答助手 (CLI)")
    print("支持：政策/论文问答 | 销量/人口数据查询 | 混合问答")
    print("=" * 60)

    # ---- 预设 Demo ----
    demos = [
        ("Demo 1: 政策文档 RAG 问答", "《关于促进汽车消费的若干措施》中新能源车的支持措施有哪些？"),
        ("Demo 1b: 论文 RAG 问答", "双积分政策对中国电动车销量的影响是什么？"),
        ("Demo 2: 销量数据问答", "2015到2024年 SUV 销量变化趋势如何？哪一年增速最高？"),
        ("Demo 2b: 人口数据问答", "全国城镇化率从2015到2024年提升了多少？"),
    ]

    for title, q in demos:
        run_demo(title, q)

    print(f"\n{'='*60}")
    print("预设 Demo 结束。你也可以继续输入问题 (exit 退出)：")
    print("=" * 60)

    while True:
        try:
            q = input("\n> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if not q:
            continue
        if q.lower() in ("exit", "quit"):
            break
        ans = answer(q)
        print(f"\n[{ans.category}]")
        print(f"\n{ans.answer}")
        if ans.sources:
            print(f"\n  引用来源 ({len(ans.sources)}):")
            for s in ans.sources[:3]:
                print(f"    [{s['source'][:50]} p{s['page']}]")
        if ans.chart_data:
            print(f"\n  数据点: {len(ans.chart_data)} 条")


if __name__ == "__main__":
    main()
