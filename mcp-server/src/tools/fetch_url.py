"""
Tool: URL 内容抓取
通过 httpx 获取指定 URL 的文本内容，作为研究素材
"""

import re
import logging
from typing import Optional

logger = logging.getLogger("hy3-mcp.fetch_url")


def fetch_url(url: str, max_length: int = 10000) -> dict:
    """抓取指定 URL 的文本内容

    Args:
        url: 目标网页 URL (http:// 或 https://)
        max_length: 返回内容最大字符数 (默认 10000)

    Returns:
        包含 title, content, url, length 的字典
        失败时包含 error 字段
    """
    if not url or not (url.startswith("http://") or url.startswith("https://")):
        return {
            "error": "无效的 URL，必须以 http:// 或 https:// 开头",
            "url": url,
        }

    try:
        import httpx
        from html.parser import HTMLParser

        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
        }

        logger.info(f"正在抓取: {url}")
        resp = httpx.get(url, headers=headers, timeout=15, follow_redirects=True)
        resp.raise_for_status()

        # 解析 HTML 提取文本
        class TextExtractor(HTMLParser):
            def __init__(self):
                super().__init__()
                self.title = ""
                self.text_parts = []
                self.skip_tags = {"script", "style", "nav", "footer", "header"}
                self.tag_stack = []
                self.in_title = False

            def handle_starttag(self, tag, attrs):
                self.tag_stack.append(tag)
                if tag == "title":
                    self.in_title = True

            def handle_endtag(self, tag):
                if self.tag_stack:
                    self.tag_stack.pop()
                if tag == "title":
                    self.in_title = False
                if tag in {"p", "br", "h1", "h2", "h3", "h4", "li", "div"}:
                    self.text_parts.append("\n")

            def handle_data(self, data):
                data = data.strip()
                if not data:
                    return
                if self.in_title:
                    self.title += data
                elif not any(t in self.skip_tags for t in self.tag_stack):
                    self.text_parts.append(data + " ")

        extractor = TextExtractor()
        extractor.feed(resp.text)

        # 清理文本
        raw_text = "".join(extractor.text_parts)
        # 合并多个空行为一个
        text = re.sub(r"\n{3,}", "\n\n", raw_text).strip()
        # 限制长度
        if len(text) > max_length:
            text = text[:max_length] + "\n\n[内容已截断，完整内容共 {} 字符]".format(len(raw_text))

        result = {
            "url": url,
            "title": extractor.title or url,
            "content": text,
            "length": len(text),
            "status_code": resp.status_code,
        }

        logger.info(f"URL 抓取成功: {url} → {len(text)} 字符")
        return result

    except httpx.TimeoutException:
        return {"error": f"请求超时 (15s): {url}", "url": url}
    except httpx.HTTPStatusError as e:
        return {"error": f"HTTP {e.response.status_code}: {url}", "url": url}
    except Exception as e:
        return {"error": f"{type(e).__name__}: {str(e)}", "url": url}
