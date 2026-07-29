# 01 基础对话：单轮与多轮

代码：[01_basic_chat.py](01_basic_chat.py)

## 运行

```bash
python examples/api/01_basic_chat.py
# 无 Key：
python examples/api/01_basic_chat.py --demo
```

## 完整请求

单轮请求：

```python
request = {
    "model": config.model,
    "messages": [{"role": "user", "content": "用一句话解释什么是 API。"}],
    "temperature": 0.2,
    "max_tokens": 256,
    "extra_body": {"thinking": {"type": "disabled"}},
}
response = client.chat.completions.create(**request)
```

多轮请求必须按时间顺序回填历史消息：

```python
messages = [
    {"role": "user", "content": "什么是荧光寿命成像？"},
    {"role": "assistant", "content": "它通过荧光衰减时间反映分子微环境。"},
    {"role": "user", "content": "请再用一句话说明它与普通强度成像的区别。"},
]
```

## 完整解析

```python
data = response.model_dump(exclude_none=True)
choice = data["choices"][0]
parsed = {
    "answer": choice["message"].get("content", ""),
    "finish_reason": choice.get("finish_reason"),
    "usage": data.get("usage"),
}
```

不要假定 `choices` 永远非空；生产代码应在访问索引前做结构校验。

## 示例输出

以下为 `--demo` 脱敏回放，不是实时模型结果：

```json
{
  "answer": "API 是让不同软件按约定交换能力和数据的接口。",
  "finish_reason": "stop",
  "usage": {
    "prompt_tokens": 18,
    "completion_tokens": 22,
    "total_tokens": 40
  }
}
```
