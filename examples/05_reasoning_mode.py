from openai import OpenAI
from dotenv import load_dotenv
import os
import json

load_dotenv()

client = OpenAI(
    api_key=os.getenv("HY3_API_KEY"),
    base_url=os.getenv("HY3_BASE_URL")
)
model_name = os.getenv("HY3_MODEL")
prompt = "水池进水每小时5吨，出水每小时3吨，初始水量10吨，多久到达30吨？"

result_map = {}

# 1. 关闭深度思考对照组
print("\n=====【thinking=disabled 关闭深度思考】=====")
resp_disable = client.chat.completions.create(
    model=model_name,
    messages=[{"role": "user", "content": prompt}],
    temperature=0.1,
    extra_body={
        "thinking": {"type": "disabled"}
    }
)
content_disable = resp_disable.choices[0].message.content
print(content_disable)
result_map["disabled"] = resp_disable

# 2. 开启思考，遍历 low / medium / high 三档
for mode in ["low", "medium", "high"]:
    print(f"\n=====【thinking=enabled，reasoning_effort = {mode}】=====")
    resp = client.chat.completions.create(
        model=model_name,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.1,
        extra_body={
            "thinking": {"type": "enabled"},
            "reasoning_effort": mode
        }
    )
    content = resp.choices[0].message.content
    print(content)
    result_map[mode] = resp

# 输出 high 档位完整原始JSON
print("\n=====【high档位完整原始响应JSON】=====")
full_resp = result_map["high"].model_dump()
print(json.dumps(full_resp, ensure_ascii=False, indent=2))
# 额外输出关闭思考的完整JSON
print("\n=====【thinking=disabled 无思考完整原始响应JSON】=====")
disable_resp = result_map["disabled"].model_dump()
print(json.dumps(disable_resp, ensure_ascii=False, indent=2))