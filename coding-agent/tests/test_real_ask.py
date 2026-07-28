"""真实 ask_user 交互（approve 回调模拟用户 yes/no）。"""
from tools.ask_user import ask_user


def test_ask_yes():
    assert ask_user({"question": "可以继续吗？"}, approve=lambda p: True).content == "yes"


def test_ask_no():
    assert ask_user({"question": "删除文件？"}, approve=lambda p: False).content == "no"


def test_ask_passes_question_to_approve():
    seen = {}

    def approve(q):
        seen["q"] = q
        return True

    ask_user({"question": "xyz-问题"}, approve=approve)
    assert seen["q"] == "xyz-问题"


def test_ask_with_options_returns_selected():
    # 提供 options 时由 ask 回调决定返回项；无 ask 时默认选第一项
    assert (
        ask_user(
            {"question": "选哪个？", "options": ["A) 标准类", "B) 带 main"]},
            approve=lambda p: True,
            ask=lambda q, opts: opts[1],
        ).content
        == "B) 带 main"
    )


def test_ask_with_options_no_ask_defaults_first():
    # --auto / 测试场景：无交互回调时默认选首项，避免循环卡死
    assert (
        ask_user(
            {"question": "选哪个？", "options": ["A) 标准类", "B) 带 main"]},
            approve=lambda p: True,
        ).content
        == "A) 标准类"
    )
