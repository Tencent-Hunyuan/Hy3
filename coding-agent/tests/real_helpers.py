"""真实数据驱动测试的公共工具：把抓样的真实 LLM 响应 JSON 变成可被
provider 解析逻辑消费的对象，从而用真实样本数据（而非手搓 Fake）验证解析。
"""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"


def obj_from_dict(d):
    """把 dict/list 递归变成 SimpleNamespace 树，模拟 SDK 返回的对象属性访问。"""
    if isinstance(d, dict):
        return SimpleNamespace(**{k: obj_from_dict(v) for k, v in d.items()})
    if isinstance(d, list):
        return [obj_from_dict(x) for x in d]
    return d


def load_llm_json(name: str) -> dict:
    return json.loads((DATA / "llm_responses" / name).read_text(encoding="utf-8"))


def fake_openai_client(*, completion=None, chunks=None):
    """构造替身 OpenAI 客户端：create() 返回真实样本数据构造的对象。

    - completion: 非流式 chat.completion 响应 dict
    - chunks: 流式 chunk 列表（会被包装成可迭代对象）
    """
    completion_obj = obj_from_dict(completion) if completion is not None else None
    chunks_obj = obj_from_dict(chunks) if chunks is not None else None

    class _Completions:
        def create(self, **kwargs):
            if chunks_obj is not None:
                return iter(chunks_obj)
            return completion_obj

    class _Chat:
        completions = _Completions()

    class _Client:
        chat = _Chat()

    return _Client()
