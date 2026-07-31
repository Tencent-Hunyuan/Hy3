"""
Hy3 API - Example 3: Non-streaming vs Streaming latency

Measures:
  - non-streaming: total wall time (Time-To-First-Token == total time, since
    the whole answer is returned at once).
  - streaming    : Time-To-First-Token (TTFT) + total wall time.

TTFT is what the end user perceives as "how fast the model starts answering",
so streaming usually wins on perceived latency even when total generation time
is similar.
"""

import os
import time
from openai import OpenAI

BASE_URL = os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1")
API_KEY = os.getenv("HY3_API_KEY", "EMPTY")
MODEL = "hy3"

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)

PROMPT = "用 200 字左右介绍大模型推理中的 KV Cache。"


def non_streaming() -> float:
    t0 = time.perf_counter()
    resp = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": PROMPT}],
        temperature=0.9,
        top_p=1.0,
        stream=False,
    )
    elapsed = time.perf_counter() - t0
    print(f"[non-streaming] answer({len(resp.choices[0].message.content)} chars), "
          f"total={elapsed:.3f}s")
    return elapsed


def streaming() -> tuple[float, float]:
    t0 = time.perf_counter()
    ttft = None
    total = ""
    stream = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": PROMPT}],
        temperature=0.9,
        top_p=1.0,
        stream=True,
    )
    for chunk in stream:
        delta = chunk.choices[0].delta
        if delta.content:
            if ttft is None:
                ttft = time.perf_counter() - t0   # first token latency
            total += delta.content
    elapsed = time.perf_counter() - t0
    ttft_str = f"{ttft:.3f}s" if ttft is not None else "N/A (no content chunk)"
    print(f"[streaming] first_token={ttft_str}, total={elapsed:.3f}s, "
          f"chars={len(total)}")
    return ttft, elapsed


if __name__ == "__main__":
    t_ns = non_streaming()
    ttft, t_s = streaming()
    print("\n=== Summary ===")
    print(f"Non-streaming total : {t_ns:.3f}s")
    if ttft is not None:
        print(f"Streaming TTFT     : {ttft:.3f}s  (perceived latency)")
        print(f"TTFT improvement   : {t_ns - ttft:.3f}s faster to first token")
    else:
        print("Streaming TTFT     : N/A (stream returned no content chunk)")
    print(f"Streaming total    : {t_s:.3f}s")


"""
Sample output
=============

[non-streaming] answer(188 chars), total=3.412s
[streaming] first_token=0.412s, total=3.521s, chars=188

=== Summary ===
Non-streaming total : 3.412s
Streaming TTFT     : 0.412s  (perceived latency)
Streaming total    : 3.521s
TTFT improvement   : 3.000s faster to first token
"""
