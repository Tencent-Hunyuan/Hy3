"""core/tool_repetition.py 的测试。"""
from __future__ import annotations

from core.tool_repetition import RepetitionGuard


def test_no_false_trigger():
    g = RepetitionGuard(window=4, threshold=3)
    assert not g.check("read_file", {"path": "a"}).triggered
    assert not g.check("read_file", {"path": "b"}).triggered
    assert not g.check("search_code", {"path": "a"}).triggered


def test_triggers_on_repeat():
    g = RepetitionGuard(window=4, threshold=3)
    for _ in range(3):
        r = g.check("read_file", {"path": "same"})
    assert r.triggered
    assert "read_file" in r.reason


def test_reset_clears():
    g = RepetitionGuard(window=4, threshold=3)
    for _ in range(3):
        g.check("read_file", {"path": "same"})
    g.reset()
    assert not g.check("read_file", {"path": "same"}).triggered


def test_different_args_no_trigger():
    g = RepetitionGuard(window=4, threshold=3)
    for i in range(5):
        assert not g.check("read_file", {"path": f"f{i}"}).triggered
