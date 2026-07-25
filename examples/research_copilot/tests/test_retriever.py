from src.retriever import DocumentIndex
from src.schemas import TextChunk


def test_search_returns_relevant_chunk() -> None:
    """测试 BM25 能否返回与问题最相关的文本块。"""
    chunks = [
        TextChunk(
            chunk_id="c1",
            file_name="a.txt",
            page=1,
            text="本文讨论苹果、香蕉和其他水果。",
        ),
        TextChunk(
            chunk_id="c2",
            file_name="a.txt",
            page=2,
            text="本文介绍网络传播模型和风险传播算法。",
        ),
        TextChunk(
            chunk_id="c3",
            file_name="a.txt",
            page=3,
            text="本文讨论城市天气和气温变化。",
        ),
    ]

    index = DocumentIndex(chunks)

    results = index.search(
        "网络传播算法",
        top_k=1,
    )

    assert len(results) == 1
    assert results[0].chunk_id == "c2"


def test_empty_query_returns_first_chunks() -> None:
    """测试空问题是否返回前几个文本块。"""
    chunks = [
        TextChunk(
            chunk_id="c1",
            file_name="a.txt",
            page=1,
            text="第一段文字。",
        ),
        TextChunk(
            chunk_id="c2",
            file_name="a.txt",
            page=2,
            text="第二段文字。",
        ),
    ]

    index = DocumentIndex(chunks)

    results = index.search(
        "",
        top_k=1,
    )

    assert len(results) == 1
    assert results[0].chunk_id == "c1"