"""真实数据驱动：Session 在真实磁盘上保存 / 恢复 / 列举。"""
from __future__ import annotations

from core.session_store import Session, Turn


def test_session_save_load_list(tmp_path):
    s = Session()
    s.turns.append(Turn(role="user", content="你好"))
    s.turns.append(Turn(role="assistant", content="你好，我能帮你做什么？"))
    s.metadata["topic"] = "greeting"

    path = s.save(tmp_path)
    assert path.exists()

    loaded = Session.load(s.session_id, tmp_path)
    assert loaded.session_id == s.session_id
    assert len(loaded.turns) == 2
    assert loaded.turns[0].role == "user"
    assert loaded.metadata["topic"] == "greeting"

    listed = Session.list_sessions(tmp_path)
    assert any(d["session_id"] == s.session_id for d in listed)
    assert any(d["turns"] == 2 for d in listed)


def test_load_missing_session_raises(tmp_path):
    import pytest

    with pytest.raises(FileNotFoundError):
        Session.load("does-not-exist", tmp_path)
