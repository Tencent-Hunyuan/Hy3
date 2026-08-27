"""Hy3 basic chat: one turn and multi-turn conversation."""
import os
from openai import OpenAI

client = OpenAI(api_key=os.environ["HY3_API_KEY"], base_url="https://tokenhub.tencentmaas.com/v1")

def print_response(label, response):
    print(f"{label}: {response.choices[0].message.content}")
    print("finish_reason:", response.choices[0].finish_reason)
    print("usage:", response.usage)

messages = [{"role": "user", "content": "I am learning Python. Give me one study tip."}]
first = client.chat.completions.create(model="hy3", messages=messages, temperature=0.9)
print_response("single turn", first)

messages += [{"role": "assistant", "content": first.choices[0].message.content}]
messages += [{"role": "user", "content": "Compress the advice into three points."}]
second = client.chat.completions.create(model="hy3", messages=messages, temperature=0.9)
print_response("multi turn", second)

# Example output:
# single turn: Learn the syntax, build small projects, then read mature code.
# multi turn: 1. Syntax  2. Projects  3. Read code
