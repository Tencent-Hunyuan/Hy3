from __future__ import annotations
import re
from rank_bm25 import BM25Okapi
from .schemas import TextChunk

_TOKEN_PATTERN = re.compile(r"[\u4e00-\u9fff]|[A-Za-z0-9_]+")

def tokenize(text: str) -> list[str]:
    """Simple mixed Chinese/English tokenizer for a lightweight BM25 index."""
    return [token.lower() for token in _TOKEN_PATTERN.findall(text)]

class DocumentIndex:
    """In-memory BM25 index for one uploaded document."""

    def __init__(self, chunks: list[TextChunk]) -> None:
        if not chunks:
            raise ValueError("建立索引时至少需要一个文本块。")
        self.chunks = chunks
        corpus = [tokenize(chunk.text) or [chunk.text] for chunk in chunks]
        self._bm25 = BM25Okapi(corpus)

    def search(self, query: str, top_k: int = 6) -> list[TextChunk]:
        query_tokens = tokenize(query)
        if not query_tokens:
            return self.chunks[:top_k]

        scores = self._bm25.get_scores(query_tokens)
        ranked = sorted(
            enumerate(scores),
            key=lambda item: item[1],
            reverse=True,
        )
        selected = [self.chunks[index] for index, score in ranked if score > 0]
        if not selected:
            selected = [self.chunks[index] for index, _ in ranked]
        return selected[:top_k]