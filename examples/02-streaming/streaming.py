"""
Hy3 API Example 02: Streaming

This script demonstrates:
  1. Basic streaming: enable stream=True and process chunks in real-time
  2. Structured chunk parsing: extract delta content, finish_reason, and usage
  3. Collecting full response from stream: concatenate all deltas

Prerequisites:
  pip install openai
  A valid Hy3 API key. See quickstart.md for setup instructions.
"""

import time
from openai import OpenAI


def create_client() -> OpenAI:
    """Create and return an OpenAI client configured for Hy3."""
    return OpenAI(
        base_url="https://tokenhub.tencentmaas.com/v1",
        api_key="YOUR_API_KEY",
    )


def print_separator(title: str) -> None:
    """Print a formatted section separator."""
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}")


# =============================================================================
# 1. Basic Streaming
# =============================================================================

def basic_streaming(client: OpenAI) -> str:
    """Demonstrate basic streaming — print chunks as they arrive."""
    print_separator("1. Basic Streaming")

    stream = client.chat.completions.create(
        model="hy3",
        messages=[
            {
                "role": "user",
                "content": "请用 Python 写一个快速排序实现，并添加注释。",
            },
        ],
        temperature=0.7,
        top_p=1.0,
        stream=True,
    )

    full_content = ""
    chunk_count = 0
    start_time = time.time()

    print("Assistant: ", end="", flush=True)
    for chunk in stream:
        chunk_count += 1
        delta = chunk.choices[0].delta
        if delta.content is not None:
            print(delta.content, end="", flush=True)
            full_content += delta.content

    elapsed = time.time() - start_time
    print(f"\n\n--- Streaming Stats ---")
    print(f"  Chunk count: {chunk_count}")
    print(f"  Output chars: {len(full_content)}")
    print(f"  Elapsed: {elapsed:.2f}s")

    return full_content


# =============================================================================
# 2. Structured Chunk Parsing
# =============================================================================

def structured_chunk_parsing(client: OpenAI) -> None:
    """Demonstrate parsing each chunk's metadata (delta, finish_reason, usage)."""
    print_separator("2. Structured Chunk Parsing")

    stream = client.chat.completions.create(
        model="hy3",
        messages=[
            {"role": "user", "content": "1 + 1 = ? 请直接回答。"},
        ],
        temperature=0.2,
        top_p=1.0,
        stream=True,
    )

    # Use a flag to print the content block only once
    content_printed = False

    for i, chunk in enumerate(stream):
        choice = chunk.choices[0]
        delta = choice.delta
        finish_reason = choice.finish_reason

        # Build a structured description of this chunk
        parts = [f"Chunk #{i:03d}"]
        if delta.content:
            parts.append(f"content='{delta.content}'")
        if finish_reason:
            parts.append(f"finish_reason={finish_reason}")
        if hasattr(chunk, "usage") and chunk.usage:
            parts.append(f"usage={chunk.usage}")

        print(" | ".join(parts))

        # Only print actual content as visible output the first time
        if not content_printed and delta.content:
            print("-" * 40)
            content_printed = True


# =============================================================================
# 3. Stream Collection
# =============================================================================

def stream_collection(client: OpenAI) -> None:
    """Demonstrate collecting full response + reasoning content from stream."""
    print_separator("3. Stream Collection (with reasoning content)")

    # Try with reasoning effort = "low" to see reasoning_content in stream
    try:
        stream = client.chat.completions.create(
            model="hy3",
            messages=[
                {
                    "role": "user",
                    "content": "什么是二分查找？给出一个Python实现。",
                },
            ],
            temperature=0.7,
            top_p=1.0,
            stream=True,
            extra_body={"reasoning_effort": "low"},
        )
    except Exception as e:
        print(f"Note: Server may not support reasoning_effort for this test: {e}")
        print("Falling back to standard streaming...")
        stream = client.chat.completions.create(
            model="hy3",
            messages=[
                {"role": "user", "content": "什么是二分查找？给出一个Python实现。"},
            ],
            temperature=0.7,
            top_p=1.0,
            stream=True,
        )

    full_content = ""
    full_reasoning = ""

    for chunk in stream:
        delta = chunk.choices[0].delta

        # Check for reasoning content (available in "low" / "high" reasoning modes)
        reasoning = getattr(delta, "reasoning_content", None)
        if reasoning:
            full_reasoning += reasoning

        if delta.content:
            full_content += delta.content

    if full_reasoning:
        print(f"[思考过程]\n{full_reasoning}\n")
    print(f"[最终回答]\n{full_content}")

    print(f"\n--- Collection Stats ---")
    print(f"  Reasoning length: {len(full_reasoning)} chars")
    print(f"  Content length:   {len(full_content)} chars")


# =============================================================================
# Main
# =============================================================================

if __name__ == "__main__":
    client = create_client()
    print("Hy3 API Example 02: Streaming")
    print(f"Server: {client.base_url}")

    basic_streaming(client)
    structured_chunk_parsing(client)
    stream_collection(client)

    print_separator("Done")
    print("All streaming scenarios completed successfully.")
