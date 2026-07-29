from __future__ import annotations

from fixtures import streaming_chunks

streaming = __import__("02_streaming")


def test_stream_parser_collects_content_and_usage(capsys) -> None:
    result = streaming.consume_stream(streaming_chunks())
    captured = capsys.readouterr()
    assert "线粒体" in captured.out
    assert result["answer"] == "线粒体是细胞能量代谢的重要枢纽。"
    assert result["finish_reason"] == "stop"
    assert result["usage"]["total_tokens"] == 38
