from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="EMPTY")
question = "一个班有30个学生，男生是女生的2倍，问男生有多少人？"

for mode in ["no_think", "high"]:
    print(f"\n=== 推理模式: {mode} ===")
    response = client.chat.completions.create(
        model="hy3",
        messages=[{"role": "user", "content": question}],
        extra_body={"chat_template_kwargs": {"reasoning_effort": mode}},
    )
    print(response.choices[0].message.content)