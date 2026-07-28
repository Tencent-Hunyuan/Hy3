"""core/session_store.py 的测试。"""
from __future__ import annotations

from core.session_store import Session, Turn


def test_session_save_and_load(tmp_path):
    s = Session()
    s.turns.append(Turn(role="user", content="hi"))
    s.turns.append(Turn(role="assistant", content="hello"))
    s.metadata["model"] = "hy3"

    path = s.save(tmp_path)
    assert path.exists()

    loaded = Session.load(s.session_id, tmp_path)
    assert loaded.session_id == s.session_id
    assert len(loaded.turns) == 2
    assert loaded.turns[0].role == "user"
    assert loaded.metadata["model"] == "hy3"


def test_session_load_missing(tmp_path):
    import pytest

    with pytest.raises(FileNotFoundError):
        Session.load("nope", tmp_path)


def test_list_sessions(tmp_path):
    for i in range(3):
        s = Session()
        s.turns.append(Turn(role="user", content=f"m{i}"))
        s.save(tmp_path)
    sessions = Session.list_sessions(tmp_path)
    assert len(sessions) == 3
    assert all("session_id" in x and "turns" in x for x in sessions)
