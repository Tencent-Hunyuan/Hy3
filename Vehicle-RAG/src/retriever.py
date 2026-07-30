"""检索层：向量检索 + 文档过滤"""
import chromadb

import config

_client = None


def _get_collection():
    global _client
    if _client is None:
        _client = chromadb.PersistentClient(path=str(config.STORAGE_DIR))

    return _client.get_collection(name=config.COLLECTION_NAME)


def search(
    query_text: str,
    top_k: int = None,
    doc_type: str = None,
) -> list[dict]:
    """语义检索。

    Args:
        query_text: 查询文本
        top_k: 返回条数，默认 config.TOP_K
        doc_type: 可选过滤，'policy' / 'paper'

    Returns:
        [{id, text, page, source, doc_type, score}, ...]
    """
    from config import get_embeddings

    top_k = top_k or config.TOP_K
    collection = _get_collection()

    # 查询向量
    query_vec = get_embeddings([query_text])[0]

    # 构建 filter
    where = None
    if doc_type:
        where = {"doc_type": doc_type}

    results = collection.query(
        query_embeddings=[query_vec],
        n_results=top_k,
        where=where,
        include=["documents", "metadatas", "distances"],
    )

    items = []
    ids = results["ids"][0]
    docs = results["documents"][0]
    metas = results["metadatas"][0]
    dists = results["distances"][0]

    for i, cid in enumerate(ids):
        items.append({
            "id": cid,
            "text": docs[i],
            "page": metas[i].get("page", 0),
            "source": metas[i].get("source", ""),
            "doc_type": metas[i].get("doc_type", ""),
            "score": 1 - dists[i],  # cosine distance → similarity
        })

    return items


if __name__ == "__main__":
    # 快速验证
    queries = [
        ("新能源车支持措施", "policy"),
        ("SUV market forecast", "paper"),
    ]
    for q, dt in queries:
        print(f"\n--- 查询: {q} (type={dt}) ---")
        for r in search(q, top_k=3, doc_type=dt):
            print(f"  [{r['source'][:40]} p{r['page']}] score={r['score']:.3f}")
            print(f"    {r['text'][:120]}...")
