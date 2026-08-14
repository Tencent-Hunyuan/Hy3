# Example 02: Streaming

流式请求与逐 chunk 解析示例。

---

## 覆盖场景

1. **基本流式输出**：启用 `stream=True` 并逐 chunk 打印
2. **结构化 chunk 解析**：提取 delta content、finish_reason、usage
3. **在流中收集完整响应**：拼接所有 delta 得到完整消息

---

## 流式请求

### 请求

```python
from openai import OpenAI

client = OpenAI(base_url="https://tokenhub.tencentmaas.com/v1", api_key="YOUR_API_KEY")

stream = client.chat.completions.create(
    model="hy3",
    messages=[
        {"role": "user", "content": "请用 Python 写一个快速排序实现，并添加注释。"},
    ],
    temperature=0.7,
    stream=True,  # 启用流式
)

# 逐 chunk 打印
full_content = ""
for chunk in stream:
    if chunk.choices[0].delta.content is not None:
        text = chunk.choices[0].delta.content
        print(text, end="", flush=True)
        full_content += text
```

### Chunk 结构

每个 chunk 是一个自包含的 JSON 对象（SSE 格式），结构如下：

**中间 chunk（`finish_reason=null`）：**

```json
{
  "id": "chatcmpl-abc123",
  "object": "chat.completion.chunk",
  "created": 1717008000,
  "model": "hy3",
  "choices": [
    {
      "index": 0,
      "delta": {
        "content": "快速排序"
      },
      "finish_reason": null
    }
  ]
}
```

**最后一个 chunk（含 `finish_reason` 和 `usage`）：**

```json
{
  "id": "chatcmpl-abc123",
  "object": "chat.completion.chunk",
  "created": 1717008001,
  "model": "hy3",
  "choices": [
    {
      "index": 0,
      "delta": {},
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 25,
    "completion_tokens": 180,
    "total_tokens": 205
  }
}
```

### 示例输出

```
快速排序（Quick Sort）是一种基于分治思想的高效排序算法，由 Tony Hoare 于 1960 年提出。

```python
def quicksort(arr):
    """
    快速排序算法实现
    Args:
        arr: 待排序的列表
    Returns:
        排序后的新列表
    """
    # 递归终止条件：长度 <= 1 的数组已有序
    if len(arr) <= 1:
        return arr
    
    # 选择基准元素 (pivot)，这里选中间元素
    pivot = arr[len(arr) // 2]
    
    # 分区：小于 pivot 的在左，等于 pivot 的在中间，大于 pivot 的在右
    left = [x for x in arr if x < pivot]
    middle = [x for x in arr if x == pivot]
    right = [x for x in arr if x > pivot]
    
    # 递归排序左右子数组并合并
    return quicksort(left) + middle + quicksort(right)

# 测试
if __name__ == "__main__":
    test_arr = [3, 6, 8, 10, 1, 2, 1]
    print(f"原始数组: {test_arr}")
    print(f"排序结果: {quicksort(test_arr)}")
```
```

---

## 流式响应中的特殊字段

### Token 用量

仅在**最后一个 chunk** 中包含 `usage` 字段：

```python
for chunk in stream:
    if chunk.usage is not None:
        print(f"prompt_tokens: {chunk.usage.prompt_tokens}")
        print(f"completion_tokens: {chunk.usage.completion_tokens}")
```

### 思考内容（Reasoning Mode）

当 `reasoning_effort` 为 `"low"` 或 `"high"` 时，流式响应还会包含 `reasoning_content`：

```python
for chunk in stream:
    delta = chunk.choices[0].delta
    # 思考过程
    reasoning = getattr(delta, "reasoning_content", None)
    if reasoning:
        print(f"[思考] {reasoning}", end="", flush=True)
    # 正文
    if delta.content:
        print(delta.content, end="", flush=True)
```
