from __future__ import annotations
import re
from .schemas import PageText, TextChunk

def _clean_text(text: str) -> str:
    text = text.replace("\x00", " ")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()

def split_pages(
    pages: list[PageText],
    chunk_size: int = 1200,
    overlap: int = 180,
) -> list[TextChunk]:
    """Split extracted pages into overlapping character chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size 必须大于 0。")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap 必须大于等于 0，并且小于 chunk_size。")

    chunks: list[TextChunk] = []
    sequence = 1

    for page in pages:
        text = _clean_text(page.text)
        if not text:
            continue

        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            fragment = text[start:end].strip()
            if fragment:
                chunks.append(
                    TextChunk(
                        chunk_id=f"chunk-{sequence:04d}",
                        file_name=page.file_name,
                        page=page.page,
                        text=fragment,
                    )
                )
                sequence += 1

            if end >= len(text):
                break
            start = end - overlap

    if not chunks:
        raise ValueError("文档分块后没有得到有效文本。")
    return chunks