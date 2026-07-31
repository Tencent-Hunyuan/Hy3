"""Example 05: Reasoning Mode（思考过程开 / 关对比）"""
from openai import OpenAI

client = OpenAI(
    api_key="YOUR_API_KEY",
    base_url="https://tokenhub.tencentmaas.com/v1",
)

question = "小明有5个苹果，给了小红2个，又买了3个，最后还剩几个？"

# ========== 开启深度思考 ==========
print("【深度思考（reasoning_effort=high）】")
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": question}],
    stream=False,
    temperature=0.9,
    reasoning_effort="high",
)
msg = response.choices[0].message
print(f"思维链: {getattr(msg, 'reasoning_content', None)}")
print(f"最终答案: {msg.content}")
print(f"token 消耗: {response.usage.total_tokens}")
print()

# ========== 关闭思考（快思考） ==========
print("【快思考（no_think）】")
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": question}],
    stream=False,
    extra_body={"thinking": {"type": "disabled"}},
)
msg = response.choices[0].message
print(f"思维链: {getattr(msg, 'reasoning_content', None)}")
print(f"最终答案: {msg.content}")
print(f"token 消耗: {response.usage.total_tokens}")
