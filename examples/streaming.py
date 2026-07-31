"""
Hy3 API - Example 2: Streaming (incremental chunk parsing)

Streaming returns Server-Sent Events. Iterate the response and parse
`chunk.choices[0].delta`. Content arrives token-by-token inside `delta.content`.
`delta.content` is None for empty deltas; the final chunk carries
`finish_reason` (and `delta.content` may be None again).
"""

import os
from openai import OpenAI

BASE_URL = os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1")
API_KEY = os.getenv("HY3_API_KEY", "EMPTY")
MODEL = "hy3"

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)


def stream_chat() -> None:
    messages = [
        {"role": "user", "content": "用三句话介绍腾讯混元 Hy3 模型。"}
    ]

    # stream=True -> generator of ChatCompletionChunk objects
    stream = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        temperature=0.9,
        top_p=1.0,
        stream=True,
    )

    print("=== Streaming ===")
    full_text = ""
    for chunk in stream:
        # ---- per-chunk parsing ----
        delta = chunk.choices[0].delta
        token = delta.content or ""     # None until the first token / between tokens
        if token:
            full_text += token
            print(token, end="", flush=True)   # incremental render

    print(f"\n\n[stream finished] total chars: {len(full_text)}")


if __name__ == "__main__":
    stream_chat()


"""
Sample output
=============

=== Streaming ===
Hy3 是腾讯混元团队研发的 295B 参数混合专家模型，激活参数仅 21B，兼顾效果与推理成本。
它在推理、智能体与长上下文任务上表现突出，可媲美更大尺寸的旗舰开源模型。
该模型已在 Hugging Face、ModelScope 等平台开源，采用 Apache 2.0 许可证发布。

[stream finished] total chars: 96
"""
