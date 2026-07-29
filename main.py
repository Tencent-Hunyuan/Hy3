"""
多文档 RAG 问答系统 (腾讯混元 Hy3 API + Chroma + Gradio)
=========================================================
运行方式:
    1. 在项目根目录创建 .env 文件, 写入:
        HY3_API_KEY=你的混元API密钥
        # 可选: HY3_BASE_URL / HY3_CHAT_MODEL / HY3_EMBED_MODEL
    2. 安装依赖: pip install -r requirements.txt
    3. 启动:    python main.py
    4. 程序会自动打开本地 Web 页面 (默认 http://127.0.0.1:7860)

设计说明:
    - 严格使用 OpenAI 兼容的请求/响应 JSON 格式调用混元 Hy3 接口
      (即 /v1/embeddings 与 /v1/chat/completions), 鉴权方式为 Bearer Token。
    - 所有组件 (向量库 Chroma、Web UI Gradio、文档解析) 均为本地运行,
      不依赖任何额外的第三方云端服务。
"""

import os
import re
import sys
import json
import time
import uuid
import logging
import traceback
from dotenv import load_dotenv
import requests
import chromadb
from PyPDF2 import PdfReader
import gradio as gr

# 统一日志: 替代散落的 print, 便于排查检索/入库/问答链路问题
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("hy3_rag")


# =====================================================================
# 1. 配置与初始化
# =====================================================================

# 1.1 从 .env 文件加载环境变量 (API 密钥等)
load_dotenv()

# 1.2 读取配置 (均可通过 .env 覆盖)
HY3_API_KEY = os.getenv("HY3_API_KEY", "")                      # 混元 API 密钥 (必填)
HY3_BASE_URL = os.getenv("HY3_BASE_URL", "https://api.hunyuan.cloud.tencent.com/v1")  # OpenAI 兼容基础地址
HY3_CHAT_MODEL = os.getenv("HY3_CHAT_MODEL", "hunyuan-turbo")   # 对话模型名 (按实际账号可用模型调整)
HY3_EMBED_MODEL = os.getenv("HY3_EMBED_MODEL", "hunyuan-embedding")  # 向量化模型名

# 1.3 本地存储与切分参数
CHROMA_DIR = "./chroma_db"       # Chroma 持久化目录 (本地向量库)
COLLECTION_NAME = "hy3_rag_kb"   # 知识库集合名
CHUNK_SIZE = 500                 # 文本切块大小 (字符数)
CHUNK_OVERLAP = 80               # 相邻块重叠字符数, 降低语义割裂
TOP_K = 5                        # 检索时返回的最相关片段数量 (适当提高召回)
RELEVANCE_THRESHOLD = 1.2        # 余弦距离阈值: 超过则视为不相关, 检索时剔除降噪
REQUEST_TIMEOUT = 60             # 单次 HTTP 请求超时 (秒)
EMBED_BATCH = 32                 # 批量向量化时单批最大文本条数

# 1.4 检索增强策略 (查询改写 / 结果重排序 / 历史记忆)
ENABLE_QUERY_REWRITE = True     # 查询改写: 结合对话历史补全指代, 生成独立检索查询
ENABLE_RERANK = True            # 结果重排序: 稠密检索 + 词法(BM25式) 召回融合 (RRF)
RETRIEVE_CANDIDATES = 15        # 重排序前的候选片段数 (大于 TOP_K 以给重排留出空间)
RRF_K = 60                      # Reciprocal Rank Fusion 的平滑常数
MAX_HISTORY_MESSAGES = 8        # 参与改写/上下文的最近对话消息条数

# 1.5 健壮性检查: 缺失 API Key 直接提示, 避免后续无意义运行
if not HY3_API_KEY:
    raise RuntimeError(
        "未检测到 HY3_API_KEY, 请在项目根目录的 .env 文件中配置: HY3_API_KEY=你的密钥"
    )

# 1.5 初始化 Chroma 本地持久化客户端 (自动落盘到 ./chroma_db)
chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
# 使用余弦相似度衡量向量距离
collection = chroma_client.get_or_create_collection(
    name=COLLECTION_NAME,
    metadata={"hnsw:space": "cosine"},
)


# =====================================================================
# 2. 文档解析 (支持 TXT / PDF / DOCX / PPTX)
# =====================================================================

def read_text_file(file_path: str) -> str:
    """
    读取 TXT 文件内容。
    依次尝试常见编码, 提高兼容性; 解析失败抛出可读异常。
    """
    encodings = ["utf-8", "gbk", "gb18030", "utf-16", "latin-1"]
    for enc in encodings:
        try:
            with open(file_path, "r", encoding=enc) as f:
                return f.read()
        except UnicodeDecodeError:
            continue
        except OSError as e:
            raise RuntimeError(f"读取文件失败 [{file_path}]: {e}") from e
    raise RuntimeError(f"无法解码 TXT 文件 [{file_path}], 请确认文件编码。")


def read_pdf_file(file_path: str) -> str:
    """
    使用 PyPDF2 读取 PDF 文本。
    逐页抽取并拼接; 解析失败抛出可读异常。
    """
    try:
        reader = PdfReader(file_path)
        pages_text = []
        for idx, page in enumerate(reader.pages):
            try:
                text = page.extract_text() or ""
            except Exception as e:  # 单页解析失败不应中断整体
                text = ""
                logger.warning("PDF 第 %d 页解析异常: %s", idx + 1, e)
            pages_text.append(text)
        return "\n".join(pages_text)
    except Exception as e:
        raise RuntimeError(f"解析 PDF 失败 [{file_path}]: {e}") from e


def read_docx_file(file_path: str) -> str:
    """
    使用 python-docx 读取 Word (.docx) 文本, 含正文段落与表格。
    """
    try:
        from docx import Document
    except ImportError:
        raise RuntimeError(
            "缺少 python-docx 依赖, 请运行: pip install python-docx"
        ) from None
    try:
        doc = Document(file_path)
        parts = [p.text for p in doc.paragraphs]
        for table in doc.tables:
            for row in table.rows:
                cells = [c.text.strip() for c in row.cells]
                if any(cells):
                    parts.append(" | ".join(cells))
        return "\n".join(parts)
    except Exception as e:
        raise RuntimeError(f"解析 Word 失败 [{file_path}]: {e}") from e


def read_pptx_file(file_path: str) -> str:
    """
    使用 python-pptx 读取 PowerPoint (.pptx) 文本, 含每页文本框与表格。
    """
    try:
        from pptx import Presentation
    except ImportError:
        raise RuntimeError(
            "缺少 python-pptx 依赖, 请运行: pip install python-pptx"
        ) from None
    try:
        prs = Presentation(file_path)
        slides = []
        for idx, slide in enumerate(prs.slides, start=1):
            slide_parts = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    txt = shape.text_frame.text
                    if txt.strip():
                        slide_parts.append(txt)
                if shape.has_table:
                    for row in shape.table.rows:
                        cells = [c.text.strip() for c in row.cells]
                        if any(cells):
                            slide_parts.append(" | ".join(cells))
            if slide_parts:
                slides.append(f"[幻灯片{idx}]\n" + "\n".join(slide_parts))
        return "\n".join(slides)
    except Exception as e:
        raise RuntimeError(f"解析 PPT 失败 [{file_path}]: {e}") from e


def parse_file(file_path: str) -> str:
    """
    根据扩展名分发到对应解析器, 返回纯文本。
    """
    ext = os.path.splitext(file_path)[1].lower()
    if ext == ".txt":
        return read_text_file(file_path)
    elif ext == ".pdf":
        return read_pdf_file(file_path)
    elif ext == ".docx":
        return read_docx_file(file_path)
    elif ext == ".pptx":
        return read_pptx_file(file_path)
    else:
        # 不支持的类型明确报错, 由上层捕获
        raise ValueError(
            f"不支持的文件类型: {ext} (仅支持 .txt / .pdf / .docx / .pptx)"
        )


# =====================================================================
# 3. 文本切分
# =====================================================================

# 在中文句号/问号/叹号/分号、英文标点及换行后断句, 保留分隔符
_SENTENCE_SPLIT = re.compile(r"(?<=[。！？!?；;\.\n])")


def split_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list:
    """
    按「句子/段落边界」切分, 尽量不切断语义单元; 相邻块间保留上一块
    最后一句作为重叠, 提升检索召回与上下文连贯性。超长单句自动硬切。
    """
    text = re.sub(r"[ \t\u3000]+", " ", text)
    text = re.sub(r"\n{2,}", "\n", text).strip()
    if not text:
        return []

    sentences = [s.strip() for s in _SENTENCE_SPLIT.split(text) if s.strip()]
    chunks, buf, buf_len = [], [], 0

    for s in sentences:
        # 超长单句: 先 flush 缓冲, 再按字符硬切后单独成块
        if len(s) > chunk_size:
            if buf:
                chunks.append(" ".join(buf))
                buf, buf_len = [], 0
            for i in range(0, len(s), chunk_size):
                chunks.append(s[i:i + chunk_size].strip())
            continue
        # 缓冲将超出 chunk_size 时输出当前块, 并保留最后一句作为重叠
        if buf and buf_len + len(s) + 1 > chunk_size:
            chunks.append(" ".join(buf))
            buf = buf[-1:] if overlap else []
            buf_len = sum(len(x) + 1 for x in buf)
        buf.append(s)
        buf_len += len(s) + 1

    if buf:
        chunks.append(" ".join(buf))

    return [c for c in chunks if c.strip()]


# =====================================================================
# 4. 调用混元 Hy3 接口 (OpenAI 兼容格式)
# =====================================================================

def _build_headers() -> dict:
    """构造 OpenAI 兼容鉴权头。"""
    return {
        "Authorization": f"Bearer {HY3_API_KEY}",
        "Content-Type": "application/json",
    }


def get_embeddings(texts: list) -> list:
    """
    批量调用 Hy3 Embedding 接口 (OpenAI 兼容 /v1/embeddings)。
    参数 texts: 字符串列表。
    返回: 与输入顺序一致的向量列表 (每个为 float 列表)。
    """
    if not texts:
        return []

    all_embeddings = []
    t0 = time.time()
    # 分批请求, 防止单次请求体过大
    for i in range(0, len(texts), EMBED_BATCH):
        batch = texts[i:i + EMBED_BATCH]
        payload = {
            "model": HY3_EMBED_MODEL,
            "input": batch,  # OpenAI 兼容: input 可为字符串数组
        }
        try:
            resp = requests.post(
                f"{HY3_BASE_URL}/embeddings",
                headers=_build_headers(),
                data=json.dumps(payload),
                timeout=REQUEST_TIMEOUT,
            )
        except requests.exceptions.Timeout:
            raise RuntimeError("向量化接口请求超时, 请检查网络或稍后重试。") from None
        except requests.exceptions.RequestException as e:
            raise RuntimeError(f"向量化接口网络错误: {e}") from e

        if resp.status_code != 200:
            raise RuntimeError(
                f"向量化接口返回错误 [{resp.status_code}]: {resp.text}"
            )
        try:
            data = resp.json()
            # OpenAI 兼容响应: data 为列表, 每项含 embedding
            batch_vecs = [item["embedding"] for item in data["data"]]
        except (json.JSONDecodeError, KeyError) as e:
            raise RuntimeError(f"向量化接口响应解析失败: {e} | 原始: {resp.text}") from e

        all_embeddings.extend(batch_vecs)
        logger.info("向量化进度: %d/%d 段", len(all_embeddings), len(texts))

    logger.info("向量化完成: 共 %d 段, 耗时 %.2fs", len(texts), time.time() - t0)
    return all_embeddings


def chat_completion(messages: list) -> str:
    """
    调用 Hy3 对话接口 (OpenAI 兼容 /v1/chat/completions)。
    参数 messages: [{"role": "system"/"user"/"assistant", "content": "..."}]
    返回: 模型生成的文本内容。
    """
    t0 = time.time()
    payload = {
        "model": HY3_CHAT_MODEL,
        "messages": messages,
        "temperature": 0.3,  # 偏低温度, 减少幻觉
        "top_p": 0.9,
    }
    try:
        resp = requests.post(
            f"{HY3_BASE_URL}/chat/completions",
            headers=_build_headers(),
            data=json.dumps(payload),
            timeout=REQUEST_TIMEOUT,
        )
    except requests.exceptions.Timeout:
        raise RuntimeError("对话接口请求超时, 请检查网络或稍后重试。") from None
    except requests.exceptions.RequestException as e:
        raise RuntimeError(f"对话接口网络错误: {e}") from e

    if resp.status_code != 200:
        raise RuntimeError(f"对话接口返回错误 [{resp.status_code}]: {resp.text}")

    try:
        data = resp.json()
        # OpenAI 兼容响应: choices[0].message.content
        answer = data["choices"][0]["message"]["content"]
    except (json.JSONDecodeError, KeyError, IndexError) as e:
        raise RuntimeError(f"对话接口响应解析失败: {e} | 原始: {resp.text}") from e

    logger.info("对话生成完成: 输出 %d 字符, 耗时 %.2fs", len(answer), time.time() - t0)
    return answer


# =====================================================================
# 4.5 检索增强: 查询改写 / 结果重排序 / 历史记忆工具
# =====================================================================

def rewrite_query(question: str, history: list) -> str:
    """
    查询改写: 结合最近对话历史, 将当前 (可能是追问/省略指代的) 问题改写为
    一个独立、完整、利于向量检索的查询语句。
    返回改写后的查询; 若改写失败则安全回退到原问题 (不影响问答主流程)。
    """
    t0 = time.time()
    try:
        recent = history[-MAX_HISTORY_MESSAGES:] if history else []
        history_text = ""
        if recent:
            lines = []
            for m in recent:
                role = "用户" if m.get("role") == "user" else "助手"
                lines.append(f"{role}: {m.get('content', '')}")
            history_text = "\n".join(lines)

        sys_prompt = (
            "你是一个检索查询优化助手。用户会提出一个问题，可能附带之前的对话历史。"
            "请结合历史，将当前问题改写为一条**独立、完整、适合向量数据库检索**的查询语句。\n"
            "要求：\n"
            "1. 补全被省略的指代（如“它”“这个方法”“上述方案”）为具体名词；\n"
            "2. 保留核心实体与关键信息，去除寒暄、客套与冗余修饰；\n"
            "3. 直接输出改写后的查询文本，不要解释、不要加引号、不要使用列表。\n"
            "若当前问题本身已足够完整，则原样输出。"
        )
        if history_text:
            user_content = (
                f"【对话历史】\n{history_text}\n\n"
                f"【当前问题】\n{question}\n\n请输出改写后的检索查询："
            )
        else:
            user_content = f"【当前问题】\n{question}\n\n请输出改写后的检索查询："

        rewritten = chat_completion([
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": user_content},
        ]).strip()
        # 清洗模型可能包裹的引号/书名号
        rewritten = rewritten.strip("\"'「」『』“”")
        if not rewritten:
            rewritten = question
        logger.info("查询改写: 原=%s -> 改=%s (耗时%.2fs)", question, rewritten, time.time() - t0)
        return rewritten
    except Exception as e:
        logger.warning("查询改写失败, 回退原问题: %s", e)
        return question


def _char_bigrams(text: str) -> set:
    """
    中文友好的词法特征: 字符二元组 (忽略空白)。
    用于无分词器场景下的中文词法重叠计算。
    """
    text = re.sub(r"\s+", "", text)
    if len(text) <= 1:
        return set(text)
    return {text[i:i + 2] for i in range(len(text) - 1)}


def rerank_results(query: str, docs, metas, dists, top_k: int = TOP_K):
    """
    结果重排序: 对稠密检索得到的候选片段, 用 Reciprocal Rank Fusion (RRF)
    融合「向量余弦相似度排名」与「词法重叠(BM25式二元组 Jaccard)排名」,
    得到更贴合查询的排序, 取前 top_k 个返回 (保持 docs/metas/dists 同步)。
    """
    if not docs:
        return docs, metas, dists

    n = len(docs)
    # 稠密排名: 按余弦距离升序 (0 最相似)
    dense_rank = sorted(range(n), key=lambda i: dists[i])
    # 词法排名: 按查询-片段二元组 Jaccard 降序
    q_grams = _char_bigrams(query)
    lexical = []
    for d in docs:
        d_grams = _char_bigrams(d)
        if q_grams and d_grams:
            score = len(q_grams & d_grams) / len(q_grams | d_grams)
        else:
            score = 0.0
        lexical.append(score)
    lex_rank = sorted(range(n), key=lambda i: lexical[i], reverse=True)

    # RRF 融合
    rrf = [0.0] * n
    for rank, i in enumerate(dense_rank):
        rrf[i] += 1.0 / (RRF_K + rank)
    for rank, i in enumerate(lex_rank):
        rrf[i] += 1.0 / (RRF_K + rank)

    order = sorted(range(n), key=lambda i: rrf[i], reverse=True)[:top_k]
    return ([docs[i] for i in order],
            [metas[i] for i in order],
            [dists[i] for i in order])


def history_to_messages(history: list, max_messages: int = MAX_HISTORY_MESSAGES) -> list:
    """
    将 chatbot 消息列表转为 OpenAI 格式 (仅保留最近 max_messages 条有效消息)。
    用于把多轮对话作为上下文注入 Prompt, 实现记忆能力。
    """
    msgs = []
    recent = history[-max_messages:] if history else []
    for m in recent:
        role = m.get("role")
        content = m.get("content", "")
        if role in ("user", "assistant") and content:
            msgs.append({"role": role, "content": content})
    return msgs


# =====================================================================
# 5. 知识库构建 (解析 + 切分 + 向量化 + 入库)
# =====================================================================

def process_uploaded_files(files):
    """
    Gradio 文件上传回调: files 为上传文件本地路径列表 (或 None)。
    完成: 解析 -> 切分 -> 向量化 -> 写入 Chroma。
    返回: (状态提示文本, 清空后的文件组件值), 用于入库后自动清空上传区。
    """
    if not files:
        return "⚠️ 未检测到上传文件, 请先上传 TXT / PDF / Word / PPT。", None

    # Gradio 的 gr.File(file_count="multiple") 返回路径字符串列表
    file_paths = files if isinstance(files, list) else [files]
    logger.info("开始入库: 收到 %d 个文件", len(file_paths))

    total_chunks = 0
    succeeded, failed = [], []

    for fp in file_paths:
        file_name = os.path.basename(fp)
        try:
            # 5.1 解析文档
            raw_text = parse_file(fp)
            if not raw_text.strip():
                failed.append(f"{file_name}(内容为空)")
                logger.warning("文件 [%s] 内容为空, 跳过", file_name)
                continue

            # 5.2 文本切分
            chunks = split_text(raw_text)
            logger.info("解析 [%s]: %d 字符 -> %d 块", file_name, len(raw_text), len(chunks))

            # 5.3 批量向量化
            vectors = get_embeddings(chunks)

            # 5.4 写入 Chroma, 元数据记录来源文件名 (用于引用溯源)
            ids = [f"{uuid.uuid4().hex}" for _ in chunks]
            metadatas = [{"source": file_name} for _ in chunks]
            collection.add(
                ids=ids,
                documents=chunks,
                embeddings=vectors,
                metadatas=metadatas,
            )
            total_chunks += len(chunks)
            succeeded.append(f"{file_name}({len(chunks)}段)")
        except Exception as e:
            # 单个文件失败不影响其他文件
            failed.append(f"{file_name}({e})")
            logger.exception("文件 [%s] 入库失败", file_name)

    # 汇总反馈
    logger.info("入库结束: 成功 %d, 失败 %d, 共 %d 片段", len(succeeded), len(failed), total_chunks)
    msg = f"✅ 入库完成: 成功 {len(succeeded)} 个文件, 共 {total_chunks} 个文本片段。\n"
    if succeeded:
        msg += "已加入: " + ", ".join(succeeded) + "\n"
    if failed:
        msg += "❌ 失败: " + "; ".join(failed)
    msg += "\n📤 上传区已清空, 可继续上传下一批文件。"
    return msg, None


# =====================================================================
# 6. 问答 (检索 + 组装 Prompt + 生成 + 引用来源)
# =====================================================================

def answer_question(question, chat_history, use_rewrite, use_rerank):
    """
    问答回调 (支持查询改写 / 结果重排序 / 历史记忆):
      1. 结合对话历史做查询改写, 生成独立检索查询
      2. 在 Chroma 中检索候选片段
      3. 相关性过滤后, 用 RRF 融合稠密+词法做结果重排序
      4. 组装含历史上下文与引用要求的 Prompt, 调用对话接口生成答案
      5. 更新聊天历史 (记忆), 返回对话、清空输入与检索过程信息
    """
    question = (question or "").strip()
    chat_history = chat_history or []
    if not question:
        return chat_history, "", "⚠️ 请输入问题。"

    if collection.count() == 0:
        return chat_history, "", "⚠️ 知识库为空, 请先上传文档并等待入库完成。"

    try:
        t0 = time.time()
        logger.info("收到问题: %s", question)

        # 6.1 查询改写 (结合历史补全指代)
        if use_rewrite:
            search_query = rewrite_query(question, chat_history)
        else:
            search_query = question
            logger.info("查询改写已关闭, 使用原问题检索")

        # 6.2 检索 (用改写后的查询)
        q_vec = get_embeddings([search_query])[0]
        n_candidates = min(RETRIEVE_CANDIDATES, collection.count())
        results = collection.query(
            query_embeddings=[q_vec],
            n_results=n_candidates,
            include=["documents", "metadatas", "distances"],
        )
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        dists = results.get("distances", [[]])[0]
        candidate_count = len(docs)

        if not docs:
            return chat_history, "", "⚠️ 未检索到相关片段, 可能知识库中缺少对应内容。"

        # 6.2.1 相关性过滤: 剔除明显不相关片段降噪; 全部被过滤则回退原始候选
        paired = list(zip(docs, metas, dists))
        relevant = [p for p in paired if p[2] < RELEVANCE_THRESHOLD]
        if relevant:
            docs = [p[0] for p in relevant]
            metas = [p[1] for p in relevant]
            dists = [p[2] for p in relevant]
            logger.info("相关性过滤保留 %d/%d 段 (阈值<%.2f)", len(relevant), candidate_count, RELEVANCE_THRESHOLD)

        # 6.3 结果重排序 (RRF 融合稠密+词法), 未开启则直接截取 TOP_K
        if use_rerank and len(docs) > 1:
            docs, metas, dists = rerank_results(search_query, docs, metas, dists, top_k=TOP_K)
            logger.info("重排序完成, 最终 %d 段", len(docs))
        else:
            docs, metas, dists = docs[:TOP_K], metas[:TOP_K], dists[:TOP_K]
            if not use_rerank:
                logger.info("结果重排序已关闭, 直接取 Top-%d", TOP_K)

        logger.info("最终检索距离: %s", [round(d, 3) for d in dists])

        # 6.4 组装上下文, 收集来源文件名 (去重)
        context_parts = []
        sources = []
        for idx, (doc, meta) in enumerate(zip(docs, metas), start=1):
            src = meta.get("source", "未知来源") if meta else "未知来源"
            context_parts.append(f"[片段{idx} | 来源:{src}]\n{doc}")
            if src not in sources:
                sources.append(src)
        context = "\n\n".join(context_parts)

        # 6.5 构造 Prompt (系统提示 + 历史记忆 + 当前问题)
        system_prompt = (
            "你是一个严谨的本地文档问答助手。请仅依据下面提供的【参考资料】回答用户问题。"
            "若资料中找不到答案, 请如实说明'根据现有资料无法回答', 不要编造。"
            "回答时请在相关陈述后标注引用来源文件名 (如: 见《文件名》), 以缓解幻觉。"
        )
        history_msgs = history_to_messages(chat_history)
        user_prompt = (
            f"【参考资料】\n{context}\n\n"
            f"【用户问题】\n{question}\n\n"
            f"请基于参考资料作答, 并标注引用来源。"
        )
        messages = [{"role": "system", "content": system_prompt}]
        messages.extend(history_msgs)   # 注入历史, 实现多轮记忆
        messages.append({"role": "user", "content": user_prompt})

        # 6.6 调用对话接口
        answer = chat_completion(messages)

        # 6.7 末尾补充来源清单, 更新聊天历史 (记忆)
        source_line = "📚 引用来源: " + "、".join(sources)
        final_answer = f"{answer}\n\n---\n{source_line}"
        chat_history = chat_history + [
            {"role": "user", "content": question},
            {"role": "assistant", "content": final_answer},
        ]

        # 检索过程信息 (展示给用户, 便于调参)
        info_parts = []
        if use_rewrite and search_query != question:
            info_parts.append(f"🔄 **查询改写**：`{search_query}`")
        info_parts.append(f"🔍 检索候选 {candidate_count} 段 → 过滤/重排后保留 {len(docs)} 段")
        info_parts.append(f"📏 最小距离：{min(dists):.3f}")
        info_md = "\n\n".join(info_parts)

        logger.info("问答完成, 耗时 %.2fs", time.time() - t0)
        return chat_history, "", info_md

    except Exception as e:
        logger.exception("问答出错")
        return chat_history, "", f"❌ 问答出错: {e}"


# =====================================================================
# 7. 清空知识库
# =====================================================================

def clear_knowledge_base() -> str:
    """
    清空 Chroma 集合 (删除所有向量与文档), 用于重建知识库。
    """
    try:
        # 删除旧集合并重建, 确保彻底清空
        chroma_client.delete_collection(name=COLLECTION_NAME)
        global collection
        collection = chroma_client.get_or_create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        return "🧹 知识库已清空。"
    except Exception as e:
        return f"❌ 清空失败: {e}"


# =====================================================================
# 8. Gradio Web UI
# =====================================================================

with gr.Blocks(
    title="混元 Hy3 多文档 RAG 问答",
    theme=gr.themes.Soft(
        primary_hue="blue",
        secondary_hue="slate",
        neutral_hue="slate",
        radius_size="lg",
    ),
    css="""
    .gradio-container { max-width: 1180px; margin: 0 auto !important; }
    .app-header { text-align: center; margin-bottom: 0.1em; }
    .app-sub {
        text-align: center; color: #64748b; margin-bottom: 1.6em;
        font-size: 1.02rem;
    }
    .panel-card {
        border-radius: 18px !important;
        box-shadow: 0 8px 30px rgba(30, 64, 175, 0.10) !important;
        padding: 1.4em 1.5em !important;
        background: #ffffff !important;
    }
    .panel-title { margin-top: 0 !important; margin-bottom: 0.8em !important; }
    .full-btn { width: 100% !important; }
    .status-box textarea { min-height: 150px; }
    .chat-area { min-height: 360px; }
    .retrieval-info {
        font-size: 0.85rem; color: #475569; background: #f8fafc;
        border-radius: 10px; padding: 0.6em 0.85em; margin-top: 0.5em;
    }
    .retrieval-info p { margin: 0.15em 0; }
    """,
) as demo:
    gr.Markdown("# 🦄 混元 Hy3 多文档 RAG 问答系统", elem_classes=["app-header"])
    gr.Markdown(
        "上传 TXT / PDF / Word / PPT 文档构建本地知识库，支持多轮追问、查询改写与结果重排序。所有处理均在本地完成。",
        elem_classes=["app-sub"],
    )

    with gr.Row(equal_height=True):
        with gr.Column(scale=1, elem_classes=["panel-card"]):
            gr.Markdown("### 📚 知识库管理", elem_classes=["panel-title"])
            file_input = gr.File(
                label="上传文档（可多选 TXT / PDF / Word / PPT）",
                file_count="multiple",
                file_types=[".txt", ".pdf", ".docx", ".pptx"],
            )
            upload_btn = gr.Button(
                "📥 解析并入库", variant="primary", elem_classes=["full-btn"]
            )
            upload_status = gr.Textbox(
                label="入库状态", lines=6, interactive=False, elem_classes=["status-box"]
            )
            clear_btn = gr.Button(
                "🧹 清空知识库", variant="stop", elem_classes=["full-btn"]
            )

        with gr.Column(scale=1, elem_classes=["panel-card"]):
            gr.Markdown("### 💬 智能问答", elem_classes=["panel-title"])
            # 对话区: 使用 Chatbot (messages 模式) 渲染多轮历史,
            # Markdown 标记 (加粗/列表/分隔线) 会被正常渲染, 不再以字面星号显示。
            chatbot = gr.Chatbot(
                type="messages",
                height=360,
                label="对话记录",
                elem_classes=["chat-area"],
                bubble_full_width=False,
                value=[],
            )
            # 输入与发送
            with gr.Row():
                question_input = gr.Textbox(
                    label="请输入你的问题",
                    placeholder="支持追问，例如：它是什么时候发布的？",
                    lines=2,
                    scale=4,
                )
                ask_btn = gr.Button(
                    "💬 发送", variant="primary", scale=1, elem_classes=["full-btn"]
                )
            # 增强策略开关 + 清空对话
            with gr.Row():
                rewrite_toggle = gr.Checkbox(value=True, label="🔄 查询改写", scale=1)
                rerank_toggle = gr.Checkbox(value=True, label="📊 结果重排序", scale=1)
                clear_chat_btn = gr.Button(
                    "🗑️ 清空对话", variant="stop", scale=1, elem_classes=["full-btn"]
                )
            # 检索过程信息 (改写结果 / 候选数 / 距离), 便于观察增强效果
            retrieval_info = gr.Markdown(elem_classes=["retrieval-info"])

    # 绑定事件
    upload_btn.click(
        fn=process_uploaded_files,
        inputs=file_input,
        outputs=[upload_status, file_input],
    )
    ask_btn.click(
        fn=answer_question,
        inputs=[question_input, chatbot, rewrite_toggle, rerank_toggle],
        outputs=[chatbot, question_input, retrieval_info],
    )
    clear_chat_btn.click(
        fn=lambda: ([], "", ""),
        inputs=None,
        outputs=[chatbot, question_input, retrieval_info],
    )
    clear_btn.click(
        fn=clear_knowledge_base,
        inputs=None,
        outputs=upload_status,
    )


# =====================================================================
# 9. 启动
# =====================================================================

if __name__ == "__main__":
    # 端口被占用时通过 socket 获取真实空闲端口, 避免 server_port=0
    # 导致 Gradio 启动自检 (httpx.get 127.0.0.1:0) 连接失败。
    def _find_free_port():
        import socket as _sock
        _s = _sock.socket(_sock.AF_INET, _sock.SOCK_STREAM)
        _s.bind(("127.0.0.1", 0))
        _port = _s.getsockname()[1]
        _s.close()
        return _port

    # 关键: 将 localhost / 127.0.0.1 加入代理豁免,
    # 避免系统代理拦截本地请求导致 Gradio 误判 "localhost 不可访问"。
    _no_proxy = "localhost,127.0.0.1"
    os.environ["no_proxy"] = _no_proxy
    os.environ["NO_PROXY"] = _no_proxy

    # 绕过 Gradio 的本地可达性自检: 在公司代理/特殊网络环境下,
    # 该自检会误判 localhost 不可访问并强制要求 share=True (生成外网隧道)。
    # 这里把可能用到的检查函数都恒置为 True, 保持 share=False 的全本地运行,
    # 不引入任何外部服务。兼容 Gradio 4.x / 5.x 的不同实现。
    try:
        import gradio.networking as _gnet
        for _fn in ("url_ok", "check_local_access"):
            if hasattr(_gnet, _fn):
                setattr(_gnet, _fn, lambda *args, **kwargs: True)
    except Exception:
        pass

    # 修复 gradio_client 1.3.0 在序列化 API schema 时的两个 bug (停留在
    # gradio==4.44.1 也无需升级/换源即可正常工作):
    #   1) get_type() 收到非 dict (如布尔) 的 schema 时, 把 bool 当 dict 处理 ->
    #      TypeError。这里对非 dict 直接返回 {} (= 下游映射为 Any), 避免崩溃。
    #   2) _json_schema_to_python_type() 在 additionalProperties 为布尔值 (True/
    #      False) 时无法解析 -> APIInfoParseError: Cannot parse schema True, 导致
    #      页面 500。这是真正导致 500 的根因, 用等价的修正实现做 monkeypatch。
    try:
        import types as _types
        import gradio_client.utils as _gcu
        _APIInfoParseError = getattr(_gcu, "APIInfoParseError", Exception)

        # --- 补丁 1: get_type ---
        _orig_get_type = getattr(_gcu, "get_type", None)
        if _orig_get_type is not None:
            def _safe_get_type(schema, *args, **kwargs):
                if not isinstance(schema, dict):
                    return {}   # 空 dict 在下游会被映射为 Any, 安全
                return _orig_get_type(schema, *args, **kwargs)
            _gcu.get_type = _safe_get_type
            for _mod in list(sys.modules.values()):
                if isinstance(_mod, _types.ModuleType) and \
                   getattr(_mod, "get_type", None) is _orig_get_type:
                    try:
                        setattr(_mod, "get_type", _safe_get_type)
                    except Exception:
                        pass

        # --- 补丁 2: _json_schema_to_python_type (真正的 500 根因) ---
        _orig_j2p = getattr(_gcu, "_json_schema_to_python_type", None)
        if _orig_j2p is not None:
            def _safe_j2p(schema, defs):
                """Convert json schema -> python type hint (patched)."""
                if not isinstance(schema, dict):
                    # JSON Schema 允许字段 (如 additionalProperties) 为布尔, 或缺失
                    # 时为 None 等。统一映射为 Any, 避免原实现把非 dict 当 dict 处理。
                    return "Any"
                type_ = _gcu.get_type(schema)
                if type_ == {}:
                    if "json" in schema.get("description", {}):
                        return "Dict[Any, Any]"
                    return "Any"
                elif type_ == "$ref":
                    return _safe_j2p(defs[schema["$ref"].split("/")[-1]], defs)
                elif type_ == "null":
                    return "None"
                elif type_ == "const":
                    return f"Literal[{schema['const']}]"
                elif type_ == "enum":
                    return "Literal[" + ", ".join(
                        ["'" + str(v) + "'" for v in schema["enum"]]) + "]"
                elif type_ == "integer":
                    return "int"
                elif type_ == "string":
                    return "str"
                elif type_ == "boolean":
                    return "bool"
                elif type_ == "number":
                    return "float"
                elif type_ == "array":
                    items = schema.get("items", {})
                    if "prefixItems" in items:
                        elements = ", ".join(
                            [_safe_j2p(i, defs) for i in items["prefixItems"]])
                        return f"Tuple[{elements}]"
                    elif "prefixItems" in schema:
                        elements = ", ".join(
                            [_safe_j2p(i, defs) for i in schema["prefixItems"]])
                        return f"Tuple[{elements}]"
                    else:
                        return f"List[{_safe_j2p(items, defs)}]"
                elif type_ == "object":
                    def get_desc(v):
                        return f" ({v.get('description')})" if v.get("description") else ""
                    props = schema.get("properties", {})
                    des = [
                        f"{n}: {_safe_j2p(v, defs)}{get_desc(v)}"
                        for n, v in props.items() if n != "$defs"
                    ]
                    if "additionalProperties" in schema:
                        ap = schema["additionalProperties"]
                        if ap is True:
                            des += ["str, Any"]
                        elif ap is False:
                            pass  # 禁止额外字段, 不追加
                        else:
                            des += [f"str, {_safe_j2p(ap, defs)}"]
                    return f"Dict({', '.join(des)})"
                elif type_ in ["oneOf", "anyOf"]:
                    return " | ".join([_safe_j2p(i, defs) for i in schema[type_]])
                elif type_ == "allOf":
                    data = ", ".join(_safe_j2p(i, defs) for i in schema[type_])
                    return f"All[{data}]"
                else:
                    raise _APIInfoParseError(f"Cannot parse schema {schema}")

            _gcu._json_schema_to_python_type = _safe_j2p
            for _mod in list(sys.modules.values()):
                if isinstance(_mod, _types.ModuleType) and \
                   getattr(_mod, "_json_schema_to_python_type", None) is _orig_j2p:
                    try:
                        setattr(_mod, "_json_schema_to_python_type", _safe_j2p)
                    except Exception:
                        pass
    except Exception:
        pass

    # inbrowser=True: 启动后自动打开默认浏览器访问本地地址
    # 若 7860 被旧进程占用, 自动回退到空闲端口, 避免 "启动失败却仍在显示旧 500" 的迷惑情况。
    try:
        demo.launch(
            server_name="127.0.0.1",
            server_port=7860,
            inbrowser=True,
            share=False,   # 全部本地运行, 不生成公网隧道
            debug=True,
        )
    except OSError as _e:
        if "empty port" in str(_e) or "address already in use" in str(_e).lower():
            free_port = _find_free_port()
            logger.warning("端口 7860 被占用, 自动改用空闲端口 %d 启动", free_port)
            demo.launch(
                server_name="127.0.0.1",
                server_port=free_port,   # 使用真实空闲端口, 避免 0 端口自检失败
                inbrowser=True,
                share=False,
                debug=True,
            )
        else:
            raise
