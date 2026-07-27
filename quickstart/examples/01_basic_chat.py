"""
Example 01: Basic Chat — 单轮 / 多轮对话

本示例展示 Hy3 API 的基础对话能力：
1. 单轮对话：发送一条消息，获取回复
2. 多轮对话：维护上下文，实现连续对话
3. System Prompt：通过 system 消息控制模型行为

运行前确保 vLLM/SGLang 服务已启动：
    curl http://127.0.0.1:8000/health

运行：
    python 01_basic_chat.py
"""

from openai import OpenAI

# ============================================================
# 配置
# ============================================================
BASE_URL = "http://127.0.0.1:8000/v1"
API_KEY = "EMPTY"
MODEL = "hy3"

client = OpenAI(base_url=BASE_URL, api_key=API_KEY)


# ============================================================
# 1. 单轮对话（Single-turn）
# ============================================================
def single_turn_chat():
    """最简单的单轮对话：发送一条消息，获取回复。"""
    print("=" * 60)
    print("1. 单轮对话 (Single-turn)")
    print("=" * 60)

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "user", "content": "你好！请用一句话介绍你自己。"},
        ],
        temperature=0.9,
        top_p=1.0,
    )

    reply = response.choices[0].message.content
    print(f"\n用户: 你好！请用一句话介绍你自己。")
    print(f"Hy3:  {reply}")
    print(f"\n[Token 用量] prompt={response.usage.prompt_tokens}, "
          f"completion={response.usage.completion_tokens}, "
          f"total={response.usage.total_tokens}")
    return reply


# ============================================================
# 2. 多轮对话（Multi-turn）
# ============================================================
def multi_turn_chat():
    """
    多轮对话：手动维护 messages 列表，将每轮的回复追加到上下文中。
    这是实现多轮对话的标准方式。
    """
    print("\n" + "=" * 60)
    print("2. 多轮对话 (Multi-turn)")
    print("=" * 60)

    # 初始化对话历史，带 system prompt
    messages = [
        {
            "role": "system",
            "content": (
                "你是一个友好的 AI 助手，名叫小 Hy。"
                "你喜欢用简洁明了的方式回答问题，必要时会举例子说明。"
            ),
        },
    ]

    # 模拟多轮对话
    user_inputs = [
        "什么是 Python 的装饰器？",
        "能给一个实际使用的例子吗？",
        "它和 Java 的注解有什么区别？",
    ]

    for user_msg in user_inputs:
        # 追加用户消息
        messages.append({"role": "user", "content": user_msg})

        # 调用 API
        response = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            temperature=0.9,
            top_p=1.0,
        )

        assistant_msg = response.choices[0].message.content

        # 追加助手回复到历史（关键：保持上下文连贯）
        messages.append({"role": "assistant", "content": assistant_msg})

        print(f"\n用户: {user_msg}")
        print(f"小 Hy: {assistant_msg}")
        print(f"[Tokens] prompt={response.usage.prompt_tokens}, "
              f"completion={response.usage.completion_tokens}")

    print(f"\n[对话轮数] {len(user_inputs)} 轮")
    print(f"[上下文消息数] {len(messages)} 条（含 system + 每轮 user/assistant）")


# ============================================================
# 3. System Prompt 控制行为
# ============================================================
def system_prompt_demo():
    """
    通过 system 消息控制模型的输出风格和行为。
    同一个问题，不同的 system prompt 会产生截然不同的回答。
    """
    print("\n" + "=" * 60)
    print("3. System Prompt 行为控制")
    print("=" * 60)

    question = "解释什么是递归"

    system_prompts = {
        "技术专家": "你是一个资深软件工程师，用专业但易懂的方式解释技术概念，必要时给出代码示例。",
        "儿童教师": "你是一个小学老师，用简单的比喻和生活中的例子来解释概念，避免使用专业术语。",
        "面试官": "你是一个技术面试官，用简洁的方式回答，同时指出面试中可能追问的点。",
    }

    for role_name, sys_prompt in system_prompts.items():
        response = client.chat.completions.create(
            model=MODEL,
            messages=[
                {"role": "system", "content": sys_prompt},
                {"role": "user", "content": question},
            ],
            temperature=0.9,
            top_p=1.0,
        )

        reply = response.choices[0].message.content
        print(f"\n--- [{role_name}] ---")
        print(f"System: {sys_prompt}")
        print(f"用户:   {question}")
        print(f"回复:   {reply[:200]}{'...' if len(reply) > 200 else ''}")


# ============================================================
# 主函数
# ============================================================
if __name__ == "__main__":
    print("Hy3 API Example 01: Basic Chat")
    print("=" * 60)

    try:
        # 1. 单轮对话
        single_turn_chat()

        # 2. 多轮对话
        multi_turn_chat()

        # 3. System Prompt 控制
        system_prompt_demo()

        print("\n" + "=" * 60)
        print("✅ 所有示例运行完成！")

    except Exception as e:
        print(f"\n❌ 运行出错: {e}")
        print("请确保 vLLM/SGLang 服务已启动: curl http://127.0.0.1:8000/health")
