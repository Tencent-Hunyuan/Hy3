"""P1 连通性验证脚本：检查环境、数据文件与 Hy3 Chat/Embedding API。

用法：
    python src/check_connectivity.py

未配置 HY3_API_KEY 时，仅执行本地检查项，API 检查项跳过并给出提示。
"""
import sys
import io

# Windows 控制台 UTF-8 输出保护
if sys.stdout.encoding and sys.stdout.encoding.lower() != "utf-8":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8")

import config

OK, FAIL, SKIP = "[OK]  ", "[FAIL]", "[SKIP]"
results = []


def report(status: str, name: str, detail: str = ""):
    line = f"{status} {name}" + (f" -> {detail}" if detail else "")
    print(line)
    results.append(status)


def check_deps():
    mods = ["openai", "chromadb", "fitz", "pandas", "streamlit", "dotenv"]
    missing = []
    for m in mods:
        try:
            __import__(m)
        except ImportError:
            missing.append(m)
    if missing:
        report(FAIL, "依赖检查", f"缺少: {', '.join(missing)}，请运行 pip install -r requirements.txt")
    else:
        report(OK, "依赖检查", "openai/chromadb/pymupdf/pandas/streamlit/dotenv 已安装")


def check_data():
    files = [config.MARKET_CSV, config.POLICY_PDF]
    papers = list(config.PAPER_DIR.glob("*.pdf")) if config.PAPER_DIR.exists() else []
    pop_csvs = list(config.POPULATION_DIR.rglob("*.csv")) if config.POPULATION_DIR.exists() else []

    missing = [str(f) for f in files if not f.exists()]
    if missing:
        report(FAIL, "数据文件", f"缺失: {missing}")
    else:
        report(OK, "数据文件", f"销量CSV/政策PDF存在, 论文PDF x{len(papers)}, 人口CSV x{len(pop_csvs)}")

    # CSV 可读性
    try:
        import pandas as pd

        df = pd.read_csv(config.MARKET_CSV)
        report(OK, "销量CSV解析", f"{len(df)} 行, 列: {list(df.columns)[:3]}...")
    except Exception as e:
        report(FAIL, "销量CSV解析", str(e))

    # PDF 可读性
    try:
        import fitz

        with fitz.open(config.POLICY_PDF) as doc:
            n_pages = len(doc)
            sample = doc[0].get_text()[:50].replace("\n", " ")
        report(OK, "政策PDF解析", f"{n_pages} 页, 首页预览: {sample}...")
    except Exception as e:
        report(FAIL, "政策PDF解析", str(e))


def check_api():
    if not config.HY3_API_KEY:
        report(SKIP, "Hy3 Chat API", "未配置 HY3_API_KEY（复制 .env.example 为 .env 并填写后重跑）")
        report(SKIP, "Hy3 Embedding API", "同上")
        return

    # Chat（独立 base_url）
    try:
        chat_client = config.get_chat_client()
        resp = chat_client.chat.completions.create(
            model=config.HY3_CHAT_MODEL,
            messages=[{"role": "user", "content": "回复'连通正常'四个字"}],
        )
        report(OK, "Hy3 Chat API", f"model={config.HY3_CHAT_MODEL}, 返回: {resp.choices[0].message.content!r}")
    except Exception as e:
        report(FAIL, "Hy3 Chat API", f"{type(e).__name__}: {e}")

    # Embedding（独立 base_url）
    try:
        embed_client = config.get_embedding_client()
        resp = embed_client.embeddings.create(
            model=config.HY3_EMBEDDING_MODEL,
            input=["连通性测试"],
            encoding_format="float",
        )
        dim = len(resp.data[0].embedding)
        report(OK, "Hy3 Embedding API", f"model={config.HY3_EMBEDDING_MODEL}, 向量维度={dim}")
    except Exception as e:
        report(FAIL, "Hy3 Embedding API", f"{type(e).__name__}: {e}")


def main():
    print("=" * 60)
    print("Vehicle-RAG P1 连通性检查")
    print(f"CHAT_BASE_URL : {config.HY3_CHAT_BASE_URL}")
    print(f"EMBED_BASE_URL: {config.HY3_EMBEDDING_BASE_URL}")
    print(f"CHAT_MODEL    : {config.HY3_CHAT_MODEL}")
    print(f"EMBED_MODEL   : {config.HY3_EMBEDDING_MODEL}")
    print(f"API_KEY       : {'已配置' if config.HY3_API_KEY else '未配置'}")
    print("=" * 60)

    check_deps()
    check_data()
    check_api()

    print("=" * 60)
    n_fail = results.count(FAIL)
    n_skip = results.count(SKIP)
    if n_fail:
        print(f"结果: {n_fail} 项失败，请先修复后再进入 P2。")
        sys.exit(1)
    elif n_skip:
        print("结果: 本地检查通过；API 检查已跳过，填写 .env 后重跑本脚本。")
    else:
        print("结果: 全部通过，可进入 P2（数据入库）。")


if __name__ == "__main__":
    main()
