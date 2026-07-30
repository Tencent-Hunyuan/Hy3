"""P2 数据入库：解析 PDF → 切块 → 向量化 → ChromaDB。

运行：
    python src/ingest.py

如需重建索引：
    python src/ingest.py --reset
"""
import re
import time
import argparse
from pathlib import Path

import fitz  # pymupdf
import chromadb

import config


# ============================================================
# 1. PDF 文本抽取
# ============================================================

def extract_pdf_text(pdf_path: Path) -> list[dict]:
    """逐页抽取 PDF 文本，返回 [{page, text}, ...]"""
    pages = []
    doc = fitz.open(str(pdf_path))
    for i in range(len(doc)):
        text = doc[i].get_text().strip()
        if text:
            pages.append({"page": i + 1, "text": text})
    doc.close()
    return pages


# ============================================================
# 2. 切块策略
# ============================================================

def split_by_articles(pages: list[dict]) -> list[dict]:
    """政策 PDF：按条款编号（一、二、三…）切分。"""
    chunks = []
    pattern = re.compile(r"(?:^|\n)([一二三四五六七八九十]+)[、，．.]")

    for pg in pages:
        text = pg["text"]
        parts = pattern.split(text)
        if len(parts) < 3:
            # 无条款标记，整页作为一块
            if text.strip():
                chunks.append({"page": pg["page"], "text": text.strip()})
            continue
        # parts[0] = 标题/前言, parts[1]=第一个编号, parts[2]=第一条内容, ...
        if parts[0].strip():
            chunks.append({"page": pg["page"], "text": parts[0].strip()})
        for k in range(1, len(parts) - 1, 2):
            article_id = parts[k]
            body = parts[k + 1].strip()
            if body:
                chunks.append({
                    "page": pg["page"],
                    "text": f"（{article_id}）{body}",
                })
    return chunks


def split_paragraphs(pages: list[dict], chunk_size: int = 700, overlap: int = 100) -> list[dict]:
    """论文 PDF：按段落 + 滑动窗口切块。"""
    chunks = []
    for pg in pages:
        text = pg["text"]
        # 按双换行拆段落
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        for para in paragraphs:
            if len(para) <= chunk_size + overlap:
                chunks.append({"page": pg["page"], "text": para})
            else:
                # 滑动窗口
                start = 0
                while start < len(para):
                    end = min(start + chunk_size, len(para))
                    chunks.append({"page": pg["page"], "text": para[start:end]})
                    if end >= len(para):
                        break
                    start = end - overlap
    return chunks


def chunk_pdf(pdf_path: Path, doc_type: str, source_name: str) -> list[dict]:
    """入口：根据 doc_type 选择切分策略，返回 [{page, text, metadata}, ...]"""
    pages = extract_pdf_text(pdf_path)
    if doc_type == "policy":
        raw = split_by_articles(pages)
    else:
        raw = split_paragraphs(pages, chunk_size=config.CHUNK_SIZE, overlap=config.CHUNK_OVERLAP)

    for c in raw:
        c["metadata"] = {
            "source": source_name,
            "doc_type": doc_type,
            "page": c["page"],
        }
    return raw


# ============================================================
# 3. ChromaDB 入库
# ============================================================

def _embed_batch(texts: list[str], batch_size: int = 16, retries: int = 3) -> list[list[float]]:
    """分批调用 Embedding API，带指数退避重试。"""
    all_vecs = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        for attempt in range(retries):
            try:
                vecs = config.get_embeddings(batch)
                all_vecs.extend(vecs)
                time.sleep(0.1)  # 轻度节流
                break
            except Exception as e:
                if attempt == retries - 1:
                    raise
                wait = 2 ** (attempt + 1)
                print(f"  [重试] batch {i // batch_size} 失败，{wait}s 后重试… ({e})")
                time.sleep(wait)
    return all_vecs


def build_index(reset: bool = False):
    """主流程：解析所有 PDF → 切块 → 向量化 → 写入 ChromaDB。"""
    print("=" * 60)
    print("Vehicle-RAG P2 数据入库")
    print("=" * 60)

    # ---- 连接 ChromaDB ----
    config.STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(config.STORAGE_DIR))

    if reset:
        try:
            client.delete_collection(config.COLLECTION_NAME)
            print(f"[reset] 已删除旧集合 {config.COLLECTION_NAME}")
        except Exception:
            pass

    collection = client.get_or_create_collection(
        name=config.COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )

    # ---- 收集所有 PDF 文件 ----
    pdf_jobs = [
        (config.POLICY_PDF, "policy"),
        *((p, "paper") for p in sorted(config.PAPER_DIR.glob("*.pdf"))),
    ]

    # ---- 解析 & 切块 ----
    all_chunks = []
    for pdf_path, doc_type in pdf_jobs:
        if not pdf_path.exists():
            print(f"[SKIP] 文件不存在: {pdf_path}")
            continue
        name = pdf_path.stem
        print(f"\n[解析] {name}  ({doc_type})")
        chunks = chunk_pdf(pdf_path, doc_type, name)
        print(f"  切块数: {len(chunks)}")
        all_chunks.extend(chunks)

    if not all_chunks:
        print("\n没有可入库的 chunk，退出。")
        return

    # ---- 向量化 & 写入 ----
    print(f"\n[向量化] 共 {len(all_chunks)} 个 chunk，调用 {config.HY3_EMBEDDING_MODEL}…")
    texts = [c["text"] for c in all_chunks]
    metadatas = [c["metadata"] for c in all_chunks]
    ids = [f"chunk_{i:04d}" for i in range(len(all_chunks))]

    # 检查已有数据（增量模式下跳过已存在的 id）
    existing = set(collection.get()["ids"])
    if existing:
        new_indices = [i for i, cid in enumerate(ids) if cid not in existing]
        print(f"  已有 {len(existing)} 条记录，新增 {len(new_indices)} 条")
        texts = [texts[i] for i in new_indices]
        metadatas = [metadatas[i] for i in new_indices]
        ids = [ids[i] for i in new_indices]

    if not texts:
        print("  无新增 chunk，跳过。")
    else:
        print(f"  正在向量化 {len(texts)} chunks…")
        embeddings = _embed_batch(texts)

        print(f"  写入 ChromaDB ({config.STORAGE_DIR})…")
        collection.add(ids=ids, embeddings=embeddings, documents=texts, metadatas=metadatas)

    # ---- 验证 ----
    count = collection.count()
    print(f"\n[DONE] 向量库共 {count} 条记录")

    # 按 doc_type 统计
    all_meta = collection.get()["metadatas"]
    type_dist = {}
    for m in all_meta:
        t = m.get("doc_type", "unknown")
        type_dist[t] = type_dist.get(t, 0) + 1
    for t, n in sorted(type_dist.items()):
        print(f"  {t}: {n}")


# ============================================================
# main
# ============================================================

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Vehicle-RAG PDF 入库")
    parser.add_argument("--reset", action="store_true", help="清空已有索引后重建")
    args = parser.parse_args()
    build_index(reset=args.reset)
