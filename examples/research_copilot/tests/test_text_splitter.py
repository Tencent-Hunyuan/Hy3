from src.schemas import PageText
from src.text_splitter import split_pages


def test_split_pages_keeps_metadata() -> None:
    """测试分块后是否保留文件名和页码。"""
    pages = [
        PageText(
            file_name="demo.txt",
            page=1,
            text="甲" * 2500,
        )
    ]

    chunks = split_pages(
        pages,
        chunk_size=1000,
        overlap=100,
    )

    assert len(chunks) == 3

    assert all(
        chunk.file_name == "demo.txt"
        for chunk in chunks
    )

    assert all(
        chunk.page == 1
        for chunk in chunks
    )


def test_split_pages_rejects_invalid_overlap() -> None:
    """测试重叠长度不能大于或等于文本块长度。"""
    pages = [
        PageText(
            file_name="demo.txt",
            page=1,
            text="测试文本",
        )
    ]

    try:
        split_pages(
            pages,
            chunk_size=100,
            overlap=100,
        )

    except ValueError as exc:
        assert "overlap" in str(exc)

    else:
        raise AssertionError(
            "overlap 等于 chunk_size 时应抛出 ValueError。"
        )