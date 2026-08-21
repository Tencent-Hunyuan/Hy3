import os
from dotenv import load_dotenv
from openai import OpenAI

script_dir = os.path.dirname(os.path.abspath(__file__))
env_path = os.path.join(script_dir, '.env')
load_dotenv(dotenv_path=env_path)

api_key = os.getenv("DEEPSEEK_API_KEY")
base_url = os.getenv("BASE_URL")
model_name = os.getenv("MODEL_NAME")

if not api_key:
    print("错误：未读取到 API Key")
    exit(1)

client = OpenAI(base_url=base_url, api_key=api_key)

question = "一个池塘里有一片荷叶。每天荷叶的面积都会变成前一天的 2 倍。第 30 天时，荷叶长满了整个池塘。请问：荷叶长满半个池塘是第几天？"

response_normal = client.chat.completions.create(
    model="deepseek-chat",
    messages=[{"role": "user", "content": question}],
    temperature=0.7,
)
print("普通模式回答：", response_normal.choices[0].message.content)

response_reasoner = client.chat.completions.create(
    model="deepseek-reasoner",
    messages=[{"role": "user", "content": question}],
    temperature=0.7,
)
print("推理模式思考过程：", response_reasoner.choices[0].message.reasoning_content)
print("推理模式最终答案：", response_reasoner.choices[0].message.content)