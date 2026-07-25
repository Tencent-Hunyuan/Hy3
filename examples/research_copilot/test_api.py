from __future__ import annotations

import os

from dotenv import load_dotenv

from src.hy3_client import Hy3Client


def main() -> None:
    """使用最小请求测试 Hy3 API 是否可以连接。"""
    _=load_dotenv()

    client = Hy3Client(
        base_url=os.getenv("HY3_BASE_URL", ""),
        api_key=os.getenv("HY3_API_KEY", ""),
        model=os.getenv("HY3_MODEL", ""),
    )

    messages: list[dict[str, str]] = [
        {
            "role": "user",
            "content": "请只回复：Hy3 API 连接成功",
        }
    ]

    reply = client.complete(
        messages,
        temperature=0.0,
        max_tokens=50,
        reasoning_effort="no_think",
    )

    print(reply)


if __name__ == "__main__":
    main()