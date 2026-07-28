"""Hy3 streaming chat with per-chunk parsing and final reconstruction."""

from _client import extra_field, get_client, model_name


def main() -> None:
    client = get_client()
    stream = client.chat.completions.create(
        model=model_name(),
        messages=[
            {"role": "user", "content": "用三点说明流式 API 的优势。"},
        ],
        temperature=0.9,
        top_p=1.0,
        max_tokens=512,
        stream=True,
        stream_options={"include_usage": True},
    )

    content_parts: list[str] = []
    reasoning_parts: list[str] = []
    finish_reason = None
    usage = None

    print("=== chunks ===")
    for index, chunk in enumerate(stream):
        usage = chunk.usage or usage
        if not chunk.choices:
            print(f"\n[chunk {index}] usage-only chunk")
            continue

        choice = chunk.choices[0]
        delta = choice.delta
        text = delta.content or ""
        reasoning = extra_field(delta, "reasoning_content") or ""
        finish_reason = choice.finish_reason or finish_reason

        if reasoning:
            reasoning_parts.append(reasoning)
        if text:
            content_parts.append(text)
            print(text, end="", flush=True)

    print("\n\n=== reconstructed response ===")
    print("".join(content_parts))
    print(f"reasoning characters: {len(''.join(reasoning_parts))}")
    print(f"finish_reason: {finish_reason}")
    if usage:
        print(
            "usage: "
            f"prompt={usage.prompt_tokens}, "
            f"completion={usage.completion_tokens}, "
            f"total={usage.total_tokens}"
        )
    else:
        print("usage: not returned by this server")


if __name__ == "__main__":
    main()
