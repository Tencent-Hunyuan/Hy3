"""
Tool 1: 网络搜索
搜索互联网获取最新信息

数据源:
  1. Bing (主要, 国内可直接访问)
  2. DuckDuckGo (备用, 免费, 无需 API Key)
"""

import logging
from typing import Optional

logger = logging.getLogger("hy3-mcp.search_web")


def search_web(query: str, max_results: int = 5) -> list[dict]:
    """搜索互联网获取最新信息

    Args:
        query: 搜索关键词
        max_results: 返回结果数量上限 (1-10)

    Returns:
        搜索结果列表，每项包含 title、url、snippet
        失败时返回包含 error 字段的列表
    """
    if not query or not query.strip():
        return [{"error": "搜索关键词不能为空"}]

    if max_results < 1:
        max_results = 1
    elif max_results > 10:
        max_results = 10

    # 数据源 1: Bing（国内可直接访问）
    results = _search_bing(query, max_results)
    if results and "error" not in results[0]:
        logger.info(f"Bing 搜索成功, 返回 {len(results)} 条结果")
        return results

    bing_error = results[0].get("error", "未知错误") if results else "无返回"
    logger.warning(f"Bing 搜索失败: {bing_error}, 尝试备用源...")

    # 数据源 2: DuckDuckGo
    results = _search_duckduckgo(query, max_results)
    if results and "error" not in results[0]:
        logger.info(f"DuckDuckGo 搜索成功, 返回 {len(results)} 条结果")
        return results

    ddg_error = results[0].get("error", "未知错误") if results else "无返回"
    logger.error(f"所有搜索源均失败. Bing: {bing_error} | DuckDuckGo: {ddg_error}")

    return [
        {
            "error": "搜索失败",
            "detail": {
                "bing": bing_error,
                "duckduckgo": ddg_error,
            },
            "suggestion": "可尝试直接提供资料给 deep_analyze 进行分析",
        }
    ]


def _search_duckduckgo(query: str, max_results: int) -> list[dict]:
    """数据源 1: DuckDuckGo 搜索"""
    try:
        from duckduckgo_search import DDGS

        with DDGS() as ddgs:
            results = []
            for r in ddgs.text(query, max_results=max_results):
                results.append({
                    "title": r.get("title", ""),
                    "url": r.get("href", ""),
                    "snippet": r.get("body", ""),
                })
            return results

    except ImportError:
        return [{"error": "duckduckgo_search 库未安装 (pip install duckduckgo_search)"}]
    except Exception as e:
        return [{"error": f"{type(e).__name__}: {str(e)}"}]


def _search_bing(query: str, max_results: int) -> list[dict]:
    """数据源 1: Bing 搜索（国内可直接访问）"""
    try:
        import httpx
        from urllib.parse import quote
        from html.parser import HTMLParser

        url = f"https://www.bing.com/search?q={quote(query)}&count={max_results}"
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept-Language": "zh-CN,zh;q=0.9",
        }

        resp = httpx.get(url, headers=headers, timeout=10, follow_redirects=True)
        resp.raise_for_status()

        class BingParser(HTMLParser):
            def __init__(self):
                super().__init__()
                self.results = []
                self.current = {}
                self.in_li = False
                self.in_h2 = False
                self.in_p = False

            def handle_starttag(self, tag, attrs):
                d = dict(attrs)
                if tag == "li" and "b_algo" in d.get("class", ""):
                    self.in_li = True
                    self.current = {}
                if self.in_li and tag == "h2":
                    self.in_h2 = True
                if self.in_li and self.in_h2 and tag == "a":
                    self.current["url"] = d.get("href", "")
                if self.in_li and tag == "p":
                    self.in_p = True

            def handle_data(self, data):
                if self.in_li and self.in_h2 and data.strip():
                    self.current["title"] = self.current.get("title", "") + data.strip()
                if self.in_li and self.in_p and data.strip():
                    self.current["snippet"] = self.current.get("snippet", "") + data.strip()

            def handle_endtag(self, tag):
                if tag == "h2":
                    self.in_h2 = False
                if tag == "p":
                    self.in_p = False
                if tag == "li" and self.in_li:
                    self.in_li = False
                    if self.current.get("title"):
                        self.results.append(dict(self.current))

        parser = BingParser()
        parser.feed(resp.text)

        return [
            {
                "title": r.get("title", "").strip(),
                "url": r.get("url", ""),
                "snippet": r.get("snippet", "").strip(),
            }
            for r in parser.results[:max_results]
        ]

    except ImportError:
        return [{"error": "依赖缺失 (pip install httpx)"}]
    except Exception as e:
        return [{"error": f"Bing 搜索失败: {type(e).__name__}: {str(e)}"}]
