import os
import sys

from openai import OpenAI


sys.stdout.reconfigure(encoding="utf-8")


BASE_URL = os.getenv("HY3_BASE_URL", "https://tokenhub.tencentmaas.com/v1")
MODEL = os.getenv("HY3_MODEL", "hy3")
API_KEY = os.getenv("HY3_API_KEY") or os.getenv("TOKENHUB_API_KEY")


if not API_KEY:
    raise RuntimeError("Set HY3_API_KEY or TOKENHUB_API_KEY before running this example.")


client = OpenAI(api_key=API_KEY, base_url=BASE_URL)

stream = client.chat.completions.create(
    model=MODEL,
    messages=[
        {"role": "system", "content": "You are a concise assistant."},
        {
            "role": "user",
            "content": "List three practical uses of Tencent Hunyuan's Hy3 language model for developers.",
        },
    ],
    stream=True,
    stream_options={"include_usage": True},
    temperature=0.8,
    max_tokens=256,
)

print("streaming answer:")
full_text = []
chunk_count = 0
finish_reason = None
usage = None

for chunk in stream:
    chunk_count += 1
    if not chunk.choices:
        usage = chunk.usage or usage
        continue

    choice = chunk.choices[0]
    finish_reason = choice.finish_reason or finish_reason
    delta = choice.delta
    text = delta.content or ""
    if text:
        full_text.append(text)
        print(text, end="", flush=True)

print("\n\nparsed result:")
print("chunks:", chunk_count)
print("content_length:", len("".join(full_text)))
print("finish_reason:", finish_reason)
print("usage:", usage)
