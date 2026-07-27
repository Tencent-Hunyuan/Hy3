from hy3_mcp.server import mcp


def test_expected_tools_are_registered():
    tool_names = set(mcp._tool_manager._tools)
    assert tool_names == {
        "hy3_answer_text",
        "hy3_answer_file",
        "hy3_answer_directory",
        "hy3_search_knowledge_base",
        "hy3_review_diff",
        "hy3_analyze_data",
        "hy3_compare_files",
        "hy3_web_search",
        "hy3_web_fetch",
        "hy3_query_sqlite",
    }
