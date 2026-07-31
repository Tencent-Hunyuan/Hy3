from hy3_dev_mcp.server import create_server
from hy3_dev_mcp.features.constrained_implementation.handler import (
    _is_generic_implementation_call,
)
from hy3_dev_mcp.features.deep_research.handler import (
    _is_generic_research_call,
    _request_from_question,
)


def test_deep_research_exposes_descriptions_for_all_parameters() -> None:
    server = create_server()
    tool = server._tool_manager._tools["deep_research"]
    properties = tool.parameters["properties"]

    assert set(properties) == {"question"}
    assert all(properties[name].get("description") for name in properties)


def test_constrained_implementation_exposes_confirmation_parameters() -> None:
    server = create_server()
    tool = server._tool_manager._tools["implement_with_constraints"]
    properties = tool.parameters["properties"]

    assert set(properties) == {"request"}
    assert all(properties[name].get("description") for name in properties)


def test_code_change_review_exposes_natural_language_request_parameter() -> None:
    server = create_server()
    tool = server._tool_manager._tools["review_code_changes"]
    properties = tool.parameters["properties"]

    assert set(properties) == {"request"}
    assert properties["request"].get("description")


def test_tool1_generic_call_requires_a_research_question() -> None:
    assert _is_generic_research_call("调用 mcp 的 tool1")
    assert _is_generic_research_call("call Tool1")
    assert not _is_generic_research_call("调用 tool1 研究 Python pathlib 的最新官方文档")


def test_tool1_extracts_natural_language_version_and_bare_official_domain() -> None:
    request = _request_from_question("请根据 docs.python.org 的 Python 3.12 文档说明 pathlib")

    assert request.version == "3.12"
    assert request.official_domain == "docs.python.org"


def test_tool1_does_not_treat_dotted_code_identifiers_as_domains() -> None:
    request = _request_from_question(
        "According to Python docs, what is asyncio.TaskGroup used for?"
    )

    assert request.official_domain is None


def test_tool1_redacts_url_query_before_it_reaches_research_context() -> None:
    request = _request_from_question(
        "根据 https://docs.example.com/guide?temporary_token=secret#setup 说明配置方法"
    )

    assert request.official_docs_url == "https://docs.example.com/guide?temporary_token=secret#setup"
    assert "temporary_token=secret" not in request.question
    assert request.question.endswith("https://docs.example.com/guide 说明配置方法")


def test_tool2_generic_call_requires_an_implementation_request() -> None:
    assert _is_generic_implementation_call("调用 mcp 的 tool2")
    assert not _is_generic_implementation_call("调用 tool2 实现一个超时配置功能")


def test_tool2_contract_id_without_confirmation_never_starts_execution() -> None:
    server = create_server()
    tool = server._tool_manager._tools["implement_with_constraints"]

    result = tool.fn(
        "contract_id: 0123456789abcdef0123456789abcdef\n不要执行这个契约"
    )

    assert result["status"] == "confirmation_required"
    assert result["contract_id"] == "0123456789abcdef0123456789abcdef"


def test_tool2_confirmation_question_is_not_execution_authorization() -> None:
    server = create_server()
    tool = server._tool_manager._tools["implement_with_constraints"]

    result = tool.fn(
        "contract_id: 0123456789abcdef0123456789abcdef\n"
        "请确认这个契约是否正确？暂时不要执行"
    )

    assert result["status"] == "confirmation_required"
    assert result["contract_id"] == "0123456789abcdef0123456789abcdef"
