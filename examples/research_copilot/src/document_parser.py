from __future__ import annotations

from pathlib import Path

import pymupdf as fitz

from .schemas import PageText


SUPPORTED_SUFFIXES: set[str] = {
    ".pdf",
    ".md",
    ".markdown",
    ".txt",
}


def _decode_text(data: bytes) -> str:
    """使用常见编码读取文本文件。"""
    for encoding in ("utf-8-sig", "utf-8", "gb18030"):
        try:
            return data.decode(encoding)
        except UnicodeDecodeError:
            continue

    raise ValueError(
        "无法识别文本文件编码，请把文件另存为 UTF-8 后重试。"
    )


def parse_document(file_name: str, data: bytes) -> list[PageText]:
    """将 PDF、Markdown 或 TXT 文件解析为分页文本记录。"""
    suffix = Path(file_name).suffix.lower()

    if suffix not in SUPPORTED_SUFFIXES:
        raise ValueError(
            "目前只支持 PDF、Markdown 和 TXT 文件。"
        )

    if suffix == ".pdf":
        return _parse_pdf(file_name, data)

    text = _decode_text(data).strip()

    if not text:
        raise ValueError("文件中没有可读取的文字。")

    return [
        PageText(
            file_name=file_name,
            page=1,
            text=text,
        )
    ]


def _parse_pdf(file_name: str, data: bytes) -> list[PageText]:
    """按页提取 PDF 中的文字。"""
    pages: list[PageText] = []

    with fitz.open(stream=data, filetype="pdf") as document:
        for page_index in range(document.page_count):
            page = document.load_page(page_index)
            page_number = page_index + 1

            text: str = page.get_text("text").strip()

            if text:
                pages.append(
                    PageText(
                        file_name=file_name,
                        page=page_number,
                        text=text,
                    )
                )

    if not pages:
        raise ValueError(
            "这个 PDF 没有提取到文字。"
            "它可能是扫描版 PDF；本项目的第一版暂不做 OCR。"
        )

    return pages