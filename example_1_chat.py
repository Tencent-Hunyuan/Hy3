from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="EMPTY")

# 单轮对话
response = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "什么是量子计算？"}],
    temperature=0.7,
)
print("单轮回复:", response.choices[0].message.content)