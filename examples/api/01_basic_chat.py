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


single_turn = client.chat.completions.create(
    model=MODEL,
    messages=[
        {"role": "system", "content": "You are a concise assistant."},
        {"role": "user", "content": "Introduce Hy3 in one sentence."},
    ],
    temperature=0.9,
    top_p=1.0,
    max_tokens=256,
)

print("single turn:")
print(single_turn.choices[0].message.content)
print("finish_reason:", single_turn.choices[0].finish_reason)
print("usage:", single_turn.usage)


messages = [
    {"role": "user", "content": "What is retrieval augmented generation?"},
    {
        "role": "assistant",
        "content": "Retrieval augmented generation, or RAG, lets a model answer with external evidence.",
    },
    {"role": "user", "content": "Summarize that in fewer than 20 words."},
]

multi_turn = client.chat.completions.create(
    model=MODEL,
    messages=messages,
    temperature=0.7,
    max_tokens=128,
)

print("\nmulti turn:")
print(multi_turn.choices[0].message.content)
print("finish_reason:", multi_turn.choices[0].finish_reason)
print("usage:", multi_turn.usage)
