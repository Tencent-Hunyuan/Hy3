"""Compare non-streaming total latency with streaming TTFT and total latency."""
import os
import time
from openai import OpenAI

client = OpenAI(api_key=os.environ["HY3_API_KEY"], base_url="https://tokenhub.tencentmaas.com/v1")
request = dict(model="hy3", messages=[{"role": "user", "content": "Explain the benefit of caching in a short paragraph."}], temperature=0.9)

started = time.perf_counter()
response = client.chat.completions.create(**request, stream=False)
non_stream_total = time.perf_counter() - started
print("non-streaming:", response.choices[0].message.content)
print(f"non-stream total: {non_stream_total:.3f}s")

started = time.perf_counter()
first_token_at = None
parts = []
stream = client.chat.completions.create(**request, stream=True)
for chunk in stream:
    if not chunk.choices or not chunk.choices[0].delta.content:
        continue
    if first_token_at is None:
        first_token_at = time.perf_counter()
    parts.append(chunk.choices[0].delta.content)
stream_total = time.perf_counter() - started
print("streaming:", "".join(parts))
print(f"stream TTFT: {(first_token_at - started):.3f}s")
print(f"stream total: {stream_total:.3f}s")

# Example output:
# non-stream total: 2.184s
# stream TTFT: 0.623s
# stream total: 2.091s
