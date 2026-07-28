"""真实待办清单增删改（进程内全局状态，需测试前重置）。"""
import pytest

from tools import todo as todo_mod


@pytest.fixture(autouse=True)
def _reset_todos():
    todo_mod._reset()
    yield
    todo_mod._reset()


def test_add_and_list():
    r1 = todo_mod.todo_add({"content": "写文档"}, lambda: True)
    assert "已添加待办 #1" in r1.content
    r2 = todo_mod.todo_add({"content": "跑测试"}, lambda: True)
    assert "已添加待办 #2" in r2.content
    listing = todo_mod.todo_list({}, lambda: True)
    assert "[ ] #1 写文档" in listing.content
    assert "[ ] #2 跑测试" in listing.content


def test_empty_content_rejected():
    r = todo_mod.todo_add({"content": "   "}, lambda: True)
    assert r.error_type == "invalid_arguments"
    assert "ERROR" in r.content
    assert "(无待办)" == todo_mod.todo_list({}, lambda: True).content


def test_done_marks_complete():
    todo_mod.todo_add({"content": "任务A"}, lambda: True)
    r = todo_mod.todo_done({"id": 1}, lambda: True)
    assert "已标记完成 #1" in r.content
    listing = todo_mod.todo_list({}, lambda: True)
    assert "[x] #1 任务A" in listing.content


def test_done_missing_id():
    r = todo_mod.todo_done({"id": 99}, lambda: True)
    assert r.error_type == "not_found"
    assert "ERROR" in r.content


def test_ids_increment_across_adds():
    todo_mod.todo_add({"content": "a"}, lambda: True)
    todo_mod.todo_add({"content": "b"}, lambda: True)
    todo_mod.todo_done({"id": 1}, lambda: True)
    # 删除旧的会留下完成标记，新增编号继续递增
    todo_mod.todo_add({"content": "c"}, lambda: True)
    assert "#3" in todo_mod.todo_list({}, lambda: True).content
