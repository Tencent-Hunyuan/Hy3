"""
Hy3 MCP Server - 深度研究助手
将 Hy3 的能力封装为 MCP Tool，供任何 MCP 客户端调用

场景: 深度研究助手
Tool 1: search_web       - 搜索互联网获取最新资讯
Tool 2: fetch_url        - 抓取指定 URL 内容
Tool 3: deep_analyze     - Hy3 深度分析
Tool 4: generate_report  - 生成结构化报告
"""

import json
import sys
import os
import logging
import traceback
import anyio
from typing import Any

# ── 日志配置 ──────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(name)s] %(levelname)s: %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("hy3-mcp")

# ── 路径修复 ──────────────────────────────────────────
_server_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(_server_dir)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

# ── MCP SDK 导入 ──────────────────────────────────────
from mcp.server import Server, InitializationOptions
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent, ServerCapabilities

# ── Tool 导入 ──────────────────────────────────────────
from src.tools import search_web, deep_analyze, generate_report, fetch_url

# 创建 MCP Server 实例
mcp = Server("hy3-deep-research")


# ══════════════════════════════════════════════════════
#  Tool 清单注册
# ══════════════════════════════════════════════════════
@mcp.list_tools()
async def list_tools() -> list[Tool]:
    return [
        Tool(
            name="search_web",
            description="搜索互联网获取最新资讯。输入关键词，返回标题、链接和摘要。",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索关键词",
                    },
                    "max_results": {
                        "type": "integer",
                        "description": "返回结果数量，默认5条，最多10条",
                        "default": 5,
                        "minimum": 1,
                        "maximum": 10,
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="fetch_url",
            description="抓取指定网页的文本内容，用于获取参考资料。输入 URL，返回网页标题和正文。",
            inputSchema={
                "type": "object",
                "properties": {
                    "url": {
                        "type": "string",
                        "description": "目标网页 URL (必须以 http:// 或 https:// 开头)",
                    },
                    "max_length": {
                        "type": "integer",
                        "description": "返回内容最大字符数，默认10000",
                        "default": 10000,
                        "minimum": 1000,
                        "maximum": 100000,
                    },
                },
                "required": ["url"],
            },
        ),
        Tool(
            name="deep_analyze",
            description="对给定主题和参考材料进行深度分析。调用 Hy3 以高推理强度分析问题，返回结构化分析结论。",
            inputSchema={
                "type": "object",
                "properties": {
                    "topic": {
                        "type": "string",
                        "description": "分析主题名称",
                    },
                    "context": {
                        "type": "string",
                        "description": "参考材料（如搜索结果、网页内容等）",
                    },
                    "focus": {
                        "type": "string",
                        "description": "分析侧重点，如'技术趋势'、'优劣势对比'、'可行性评估'等",
                        "default": "全面分析",
                    },
                },
                "required": ["topic", "context"],
            },
        ),
        Tool(
            name="generate_report",
            description="基于分析结果生成结构化研究报告。支持三种格式：详细报告、精简摘要、PPT大纲。",
            inputSchema={
                "type": "object",
                "properties": {
                    "title": {
                        "type": "string",
                        "description": "报告标题",
                    },
                    "analysis": {
                        "type": "string",
                        "description": "分析内容（来自 deep_analyze 的输出）",
                    },
                    "format_type": {
                        "type": "string",
                        "description": "报告格式: '详细报告'（完整章节）/ '精简摘要'（要点）/ 'PPT大纲'（分页结构）",
                        "enum": ["详细报告", "精简摘要", "PPT大纲"],
                        "default": "详细报告",
                    },
                },
                "required": ["title", "analysis"],
            },
        ),
    ]


# ══════════════════════════════════════════════════════
#  Tool 调用分发
# ══════════════════════════════════════════════════════
@mcp.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    logger.info(f"收到调用: {name}, 参数: {list(arguments.keys())}")

    try:
        # ── Tool 1: 网络搜索 ──
        if name == "search_web":
            query = arguments.get("query", "")
            if not query:
                return _error("搜索关键词 (query) 不能为空")

            max_results = arguments.get("max_results", 5)
            results = search_web(query, max_results)
            return _ok(json.dumps(results, ensure_ascii=False, indent=2))

        # ── Tool 2: URL 抓取 ──
        elif name == "fetch_url":
            url = arguments.get("url", "")
            if not url:
                return _error("URL 不能为空")

            max_length = arguments.get("max_length", 10000)
            result = fetch_url(url, max_length)
            return _ok(json.dumps(result, ensure_ascii=False, indent=2))

        # ── Tool 3: 深度分析 ──
        elif name == "deep_analyze":
            topic = arguments.get("topic", "")
            context = arguments.get("context", "")
            if not topic or not context:
                return _error("topic 和 context 均为必填参数")

            focus = arguments.get("focus", "全面分析")
            result = deep_analyze(topic, context, focus)
            return _ok(result)

        # ── Tool 4: 生成报告 ──
        elif name == "generate_report":
            title = arguments.get("title", "")
            analysis = arguments.get("analysis", "")
            if not title or not analysis:
                return _error("title 和 analysis 均为必填参数")

            format_type = arguments.get("format_type", "详细报告")
            result = generate_report(title, analysis, format_type)
            return _ok(result)

        else:
            logger.warning(f"未知工具调用: {name}")
            return _error(f"未知的 Tool: {name}。可用工具: search_web, fetch_url, deep_analyze, generate_report")

    except KeyError as e:
        logger.error(f"参数缺失: {e}")
        return _error(f"缺少必填参数: {e}")
    except ValueError as e:
        logger.error(f"参数校验失败: {e}")
        return _error(f"参数错误: {e}")
    except Exception as e:
        logger.error(f"工具执行异常: {name} | {traceback.format_exc()}")
        return _error(f"执行失败 ({type(e).__name__}): {str(e)}")


def _ok(text: str) -> list[TextContent]:
    """构造成功响应"""
    return [TextContent(type="text", text=text)]


def _error(msg: str) -> list[TextContent]:
    """构造错误响应"""
    return [TextContent(type="text", text=f"❌ {msg}")]


# ══════════════════════════════════════════════════════
#  启动入口
# ══════════════════════════════════════════════════════
async def main():
    logger.info("=" * 40)
    logger.info("Hy3 MCP Server 启动中...")
    logger.info(f"  Python: {sys.version}")
    logger.info(f"  HY3_BASE_URL: {os.environ.get('HY3_BASE_URL', '未设置')}")
    logger.info("=" * 40)

    async with stdio_server() as (read_stream, write_stream):
        await mcp.run(
            read_stream,
            write_stream,
            InitializationOptions(
                server_name="hy3-deep-research",
                server_version="0.1.0",
                capabilities=ServerCapabilities(tools={}),
            ),
        )


if __name__ == "__main__":
    anyio.run(main)
