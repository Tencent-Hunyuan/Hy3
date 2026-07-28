"""Hy3 basic chat: one-turn and multi-turn conversations."""

from _client import get_client, model_name, print_completion_metadata


def one_turn() -> None:
    client = get_client()
    response = client.chat.completions.create(
        model=model_name(),
        messages=[
            {"role": "user", "content": "用一句话解释什么是幂等性。"},
        ],
        temperature=0.9,
        top_p=1.0,
        max_tokens=256,
    )

    print("=== one turn ===")
    print(response.choices[0].message.content)
    print_completion_metadata(response)


def multi_turn() -> None:
    client = get_client()
    messages = [
        {"role": "system", "content": "你是一名简洁的软件工程导师。"},
        {"role": "user", "content": "给变量 retry_count 起一个中文含义。"},
    ]

    first = client.chat.completions.create(
        model=model_name(),
        messages=messages,
        temperature=0.9,
        top_p=1.0,
        max_tokens=128,
    )
    first_message = first.choices[0].message
    messages.append({"role": "assistant", "content": first_message.content or ""})
    messages.append(
        {"role": "user", "content": "再给一个使用这个变量的 Python 条件判断。"}
    )

    second = client.chat.completions.create(
        model=model_name(),
        messages=messages,
        temperature=0.9,
        top_p=1.0,
        max_tokens=256,
    )

    print("\n=== multi turn ===")
    print(second.choices[0].message.content)
    print_completion_metadata(second)


if __name__ == "__main__":
    one_turn()
    multi_turn()
