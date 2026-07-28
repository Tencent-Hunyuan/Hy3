from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="EMPTY")

stream = client.chat.completions.create(
    model="hy3",
    messages=[{"role": "user", "content": "讲一个关于AI的笑话"}],
    temperature=0.8,
    stream=True,
)

print("流式输出:")
for chunk in stream:
    if chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="", flush=True)
print()