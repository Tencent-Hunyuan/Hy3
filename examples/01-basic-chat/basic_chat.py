"""
Hy3 API Example 01: Basic Chat (Single-turn & Multi-turn)

This script demonstrates:
  1. Single-turn chat: send one message and receive a response
  2. Multi-turn chat: maintain conversation history for context-aware replies
  3. Chat with a system prompt: set assistant personality / behavior

Prerequisites:
  pip install openai
  A valid Hy3 API key. See quickstart.md for setup instructions.
"""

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
# 1. Single-Turn Chat
# =============================================================================

def single_turn_chat(client: OpenAI) -> None:
    """Demonstrate a single-turn chat request."""
    print_separator("1. Single-Turn Chat")

    response = client.chat.completions.create(
        model="hy3",
        messages=[
            {"role": "user", "content": "用三句话介绍腾讯公司。"},
        ],
        temperature=0.9,
        top_p=1.0,
    )

    # Parse the response
    message = response.choices[0].message
    usage = response.usage

    print(f"Assistant: {message.content}")
    print(f"\n--- Response Metadata ---")
    print(f"  Model:        {response.model}")
    print(f"  Finish reason: {response.choices[0].finish_reason}")
    print(f"  Prompt tokens:     {usage.prompt_tokens}")
    print(f"  Completion tokens: {usage.completion_tokens}")
    print(f"  Total tokens:      {usage.total_tokens}")


# =============================================================================
# 2. Multi-Turn Chat
# =============================================================================

def multi_turn_chat(client: OpenAI) -> None:
    """Demonstrate multi-turn conversation with message history."""
    print_separator("2. Multi-Turn Chat")

    # Initialize conversation history
    messages = [
        {"role": "user", "content": "我今年25岁，想开始学习编程，你有什么建议？"},
    ]

    # Turn 1
    print("--- 第 1 轮 ---")
    print(f"User: {messages[0]['content']}")

    response = client.chat.completions.create(
        model="hy3",
        messages=messages,
        temperature=0.9,
    )
    reply = response.choices[0].message.content
    print(f"Assistant: {reply}")

    # Add assistant response to history
    messages.append({"role": "assistant", "content": reply})

    # Turn 2 — follow-up question
    messages.append({
        "role": "user",
        "content": "我对数据科学比较感兴趣，推荐什么语言？",
    })

    print(f"\n--- 第 2 轮 ---")
    print(f"User: {messages[-1]['content']}")

    response = client.chat.completions.create(
        model="hy3",
        messages=messages,
        temperature=0.9,
    )
    reply = response.choices[0].message.content
    print(f"Assistant: {reply}")

    # Show final conversation length
    print(f"\n--- Conversation Stats ---")
    print(f"  Total turns: {len(messages)}")
    print(f"  Total tokens used in last response: {response.usage.total_tokens}")


# =============================================================================
# 3. Chat with System Prompt
# =============================================================================

def chat_with_system_prompt(client: OpenAI) -> None:
    """Demonstrate using a system prompt to set assistant behavior."""
    print_separator("3. Chat with System Prompt")

    response = client.chat.completions.create(
        model="hy3",
        messages=[
            {
                "role": "system",
                "content": (
                    "你是一个精通古诗词的文学教授，回答时总是引经据典，娓娓道来。"
                    "每次回答以一句相关的古诗开篇。"
                ),
            },
            {"role": "user", "content": "李白和杜甫的风格有什么不同？"},
        ],
        temperature=0.9,
    )

    print(f"Assistant: {response.choices[0].message.content}")
    print(f"\n  Total tokens: {response.usage.total_tokens}")


# =============================================================================
# Main
# =============================================================================

if __name__ == "__main__":
    client = create_client()

    print("Hy3 API Example 01: Basic Chat")
    print(f"Server: {client.base_url}")

    single_turn_chat(client)
    multi_turn_chat(client)
    chat_with_system_prompt(client)

    print_separator("Done")
    print("All three scenarios completed successfully.")
