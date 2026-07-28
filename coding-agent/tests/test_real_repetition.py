"""真实重复调用守卫：检测同参死循环、窗口滚动、重置。"""
from core.tool_repetition import RepetitionGuard


def test_repeats_trigger_guard():
    g = RepetitionGuard(window=4, threshold=3)
    a = {"path": "README.md"}
    assert g.check("read_file", a).triggered is False
    assert g.check("read_file", a).triggered is False
    # 第 3 次达到阈值
    res = g.check("read_file", a)
    assert res.triggered is True
    assert "read_file" in res.reason


def test_different_args_do_not_trigger():
    g = RepetitionGuard(window=4, threshold=3)
    assert g.check("read_file", {"path": "a"}).triggered is False
    assert g.check("read_file", {"path": "b"}).triggered is False
    assert g.check("read_file", {"path": "c"}).triggered is False


def test_window_slides():
    g = RepetitionGuard(window=3, threshold=3)
    a = {"path": "x"}
    g.check("f", a)
    g.check("f", {"path": "y"})
    g.check("f", a)
    # 窗口 3 内只有 2 次 a
    assert g.check("f", {"path": "z"}).triggered is False


def test_reset_clears():
    g = RepetitionGuard(window=4, threshold=3)
    a = {"path": "x"}
    g.check("f", a)
    g.check("f", a)
    g.reset()
    assert g.check("f", a).triggered is False


def test_unhashable_args_handled():
    # 含不可 JSON 序列化对象时退化为 str，不报错
    g = RepetitionGuard(window=4, threshold=2)
    assert g.check("f", {"obj": object()}).triggered is False
    assert g.check("f", {"obj": object()}).triggered is True
