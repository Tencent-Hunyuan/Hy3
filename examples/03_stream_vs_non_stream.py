import os
import json
import time
import asyncio
from openai import AsyncOpenAI
from dotenv import load_dotenv

load_dotenv()

client = AsyncOpenAI(
    api_key=os.getenv("HY3_API_KEY"),
    base_url=os.getenv("HY3_BASE_URL")
)
model_name = os.getenv("HY3_MODEL")
prompt = "写一段简短人工智能科普文案"

async def run_non_stream():
    start = time.time()
    resp = await client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        stream=False
    )
    cost = time.time() - start
    text = resp.choices[0].message.content
    return cost, text, resp

async def run_stream():
    start = time.time()
    first_chunk_time = None
    full_text = ""
    final_chunk = None
    stream = await client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.9,
        stream=True,
        stream_options={"include_usage": True}
    )
    print("=====【流式实时打字效果】=====\n", end="", flush=True)
    async for chunk in stream:
        final_chunk = chunk
        if first_chunk_time is None:
            first_chunk_time = time.time()
        # 分层判空，规避delta=None报错
        if chunk.choices and len(chunk.choices) > 0:
            delta = chunk.choices[0].delta
            if delta and delta.content is not None:
                full_text += delta.content
                print(delta.content, end="", flush=True)
    print("\n")
    total_cost = time.time() - start
    ttft = first_chunk_time - start if first_chunk_time else -1
    return total_cost, ttft, full_text, final_chunk

async def main():
    # 并发同时发起流式、非流式请求
    task1 = run_non_stream()
    task2 = run_stream()
    res_non, res_stream = await asyncio.gather(task1, task2)
    non_cost, non_text, non_resp = res_non
    stream_cost, ttft_content, stream_text, last_chunk = res_stream

    print("=====【非流式完整回复文本】=====")
    print(non_text)

    print("\n=====【非流式完整原始响应JSON】=====")
    print(json.dumps(non_resp.model_dump(), ensure_ascii=False, indent=2))
    print("\n=====【流式末尾usage分片完整JSON】=====")
    print(json.dumps(last_chunk.model_dump(), ensure_ascii=False, indent=2))

    print("\n=====【时延对比指标】=====")
    print(f"非流式总耗时：{non_cost:.3f}s")
    print(f"流式首内容TTFT时延：{ttft_content:.3f}s")
    print(f"流式完整接收总耗时：{stream_cost:.3f}s")

if __name__ == "__main__":
    asyncio.run(main())