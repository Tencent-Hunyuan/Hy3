"""确保项目根目录在 sys.path，便于测试导入 agent / tools 包。"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))


import pytest
import tools.base as _base


@pytest.fixture(autouse=True)
def _restore_workspace():
    """每个测试后恢复全局 WORKSPACE，避免真实数据测试污染其它用例。"""
    saved = _base.WORKSPACE
    yield
    _base.WORKSPACE = saved
