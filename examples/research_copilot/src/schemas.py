from __future__ import annotations
from dataclasses import dataclass
@dataclass(frozen=True)
class PageText:
    """A page or logical section extracted from one file."""
    file_name: str
    page: int
    text: str
@dataclass(frozen=True)
class TextChunk:
    """A searchable text fragment with traceable source information."""
    chunk_id: str
    file_name: str
    page: int
    text: str