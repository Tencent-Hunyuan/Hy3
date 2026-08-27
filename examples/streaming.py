"""Hy3 streaming chat: parse each SSE chunk and print text incrementally."""
import os
from openai import OpenAI

client = OpenAI(api_key=os.environ["HY3_API_KEY"], base_url="https://tokenhub.tencentmaas.com/v1")
stream = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "Explain streaming output in three sentences."}],
    stream=True,
    temperature=0.9,
)

parts = []
finish_reason = None
for chunk in stream:
    if not chunk.choices:
        continue
    delta = chunk.choices[0].delta
    if delta.content:
        parts.append(delta.content)
        print(delta.content, end="", flush=True)
    if chunk.choices[0].finish_reason:
        finish_reason = chunk.choices[0].finish_reason
print("\nfinish_reason:", finish_reason)
print("full response:", "".join(parts))

# Example output:
# Streaming returns content incrementally while it is generated.
# The client can display each piece immediately.
# This reduces perceived waiting time.
# finish_reason: stop
