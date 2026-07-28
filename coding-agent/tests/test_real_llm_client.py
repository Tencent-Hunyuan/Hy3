"""真实 LLMClient 数据结构：ToolCall / ChatResult 构造与字段。"""
from agent.llm_client import ToolCall, ChatResult


def test_toolcall_fields():
    tc = ToolCall(id="c1", name="read_file", arguments={"path": "a.py"})
    assert tc.id == "c1"
    assert tc.name == "read_file"
    assert tc.arguments == {"path": "a.py"}


def test_chatresult_defaults():
    cr = ChatResult(content="hi")
    assert cr.content == "hi"
    assert cr.tool_calls == []
    assert cr.reasoning_content == ""


def test_chatresult_with_reasoning_and_tools():
    cr = ChatResult(
        content="最终答案",
        tool_calls=[ToolCall("c1", "read_file", {"path": "a.py"})],
        reasoning_content="我先读文件",
    )
    assert cr.reasoning_content == "我先读文件"
    assert len(cr.tool_calls) == 1
    assert cr.tool_calls[0].name == "read_file"


def test_merge_streaming_results_like_provider():
    # 模拟 provider 把多个增量 ChatResult 合并成一个
    base = ChatResult(content="", reasoning_content="思考中")
    chunks = [
        ChatResult(content="", tool_calls=[ToolCall("c1", "read_file", {"path": "a"})]),
        ChatResult(content="答案"),
    ]
    merged = ChatResult(
        content=base.content + "".join(c.content for c in chunks),
        tool_calls=sum((list(c.tool_calls) for c in [base, *chunks]), []),
        reasoning_content=base.reasoning_content,
    )
    assert merged.content == "答案"
    assert merged.reasoning_content == "思考中"
    assert merged.tool_calls[0].name == "read_file"
