"""全局配置：Hy3 API 接入参数与项目路径。

所有敏感信息通过环境变量 / .env 文件注入，不硬编码。
"""
import os
from pathlib import Path

from dotenv import load_dotenv

# 项目根目录（src 的上一级）
ROOT_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT_DIR / "data"
STORAGE_DIR = ROOT_DIR / "storage"

# 加载 .env（位于项目根目录）
load_dotenv(ROOT_DIR / ".env")

# ---- Hy3 API（OpenAI 兼容格式）----
# Chat 与 Embedding 服务地址可不同，分别配置；
# 未设置专用地址时回退到通用 HY3_BASE_URL。
HY3_API_KEY = os.getenv("HY3_API_KEY", "")
HY3_BASE_URL = os.getenv("HY3_BASE_URL", "https://api.hunyuan.cloud.tencent.com/v1")
HY3_CHAT_BASE_URL = os.getenv("HY3_CHAT_BASE_URL", HY3_BASE_URL)
HY3_EMBEDDING_BASE_URL = os.getenv("HY3_EMBEDDING_BASE_URL", HY3_BASE_URL)
HY3_CHAT_MODEL = os.getenv("HY3_CHAT_MODEL", "hunyuan-turbos-latest")
HY3_EMBEDDING_MODEL = os.getenv("HY3_EMBEDDING_MODEL", "hunyuan-embedding")
# Embedding 服务如使用独立 Key，可配置 HY3_EMBEDDING_API_KEY，否则复用 HY3_API_KEY
HY3_EMBEDDING_API_KEY = os.getenv("HY3_EMBEDDING_API_KEY", HY3_API_KEY)

# ---- RAG 参数 ----
CHUNK_SIZE = 700          # 论文切块目标字符数
CHUNK_OVERLAP = 100       # 切块重叠
TOP_K = 6                 # 默认召回条数
COLLECTION_NAME = "vehicle_docs"

# ---- 数据文件路径 ----
MARKET_CSV = DATA_DIR / "market" / "15-14乘用车销售情况_2007_2024.csv"
POLICY_PDF = DATA_DIR / "policy" / "《关于促进汽车消费的若干措施》.pdf"
PAPER_DIR = DATA_DIR / "paper"
POPULATION_DIR = DATA_DIR / "population"


def get_chat_client():
    """返回 Chat 服务的 OpenAI 兼容客户端。"""
    from openai import OpenAI

    if not HY3_API_KEY:
        raise RuntimeError(
            "未检测到 HY3_API_KEY。请复制 .env.example 为 .env 并填写 API Key。"
        )
    return OpenAI(api_key=HY3_API_KEY, base_url=HY3_CHAT_BASE_URL)


def get_embedding_client():
    """返回 Embedding 服务的 OpenAI 兼容客户端（可独立 base_url / key）。"""
    from openai import OpenAI

    if not HY3_EMBEDDING_API_KEY:
        raise RuntimeError(
            "未检测到 HY3_EMBEDDING_API_KEY / HY3_API_KEY。请在 .env 中配置。"
        )
    return OpenAI(api_key=HY3_EMBEDDING_API_KEY, base_url=HY3_EMBEDDING_BASE_URL)


# 兼容旧调用：默认返回 Chat 客户端
get_client = get_chat_client


def get_embeddings(texts: list[str], model: str | None = None) -> list[list[float]]:
    """批量获取文本向量，自动处理 encoding_format 兼容性。

    返回与 texts 同序的向量列表（每个 vector 是 float 列表）。
    """
    from openai import OpenAI

    client = get_embedding_client()
    model = model or HY3_EMBEDDING_MODEL
    resp = client.embeddings.create(
        model=model,
        input=texts,
        encoding_format="float",
    )
    return [d.embedding for d in resp.data]
