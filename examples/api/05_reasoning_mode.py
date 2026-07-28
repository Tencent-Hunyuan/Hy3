import os
import sys

from openai import OpenAI


sys.stdout.reconfigure(encoding="utf-8")


BASE_URL = os.getenv("HY3_BASE_URL", "https://tokenhub.tencentmaas.com/v1")
MODEL = os.getenv("HY3_MODEL", "hy3")
API_KEY = os.getenv("HY3_API_KEY") or os.getenv("TOKENHUB_API_KEY")
PROMPT = "A train travels 120 km at 60 km/h, then 180 km at 90 km/h. What is the average speed?"


if not API_KEY:
    raise RuntimeError("Set HY3_API_KEY or TOKENHUB_API_KEY before running this example.")


client = OpenAI(api_key=API_KEY, base_url=BASE_URL)


def ask_with_effort(reasoning_effort: str) -> None:
    response = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": PROMPT}],
        temperature=0.2,
        max_tokens=512,
        extra_body={"reasoning_effort": reasoning_effort},
    )
    message = response.choices[0].message
    reasoning = getattr(message, "reasoning_content", None)

    print(f"\nreasoning_effort={reasoning_effort}")
    print("answer:", message.content)
    print("has_reasoning_content:", bool(reasoning))
    if reasoning:
        print("reasoning_preview:", reasoning[:300])
    print("finish_reason:", response.choices[0].finish_reason)
    print("usage:", response.usage)


ask_with_effort("no_think")
ask_with_effort("high")
