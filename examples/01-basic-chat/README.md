# Example 01: Basic Chat

单轮对话与多轮对话的基础示例。

---

## 覆盖场景

1. **单轮对话**：发送一条用户消息，获取助手回复
2. **多轮对话**：维护完整的消息历史，实现上下文感知的连续对话
3. **带 System Prompt 的对话**：通过 system 消息设定助手行为

---

## 单轮对话

### 请求

```python
from openai import OpenAI

client = OpenAI(base_url="https://tokenhub.tencentmaas.com/v1", api_key="YOUR_API_KEY")

response = client.chat.completions.create(
    model="hy3",
    messages=[
        {"role": "user", "content": "用三句话介绍腾讯公司。"},
    ],
    temperature=0.9,
    top_p=1.0,
)
print(response.choices[0].message.content)
```

### 完整响应对象

```json
{
  "id": "chatcmpl-abc123",
  "object": "chat.completion",
  "created": 1717008000,
  "model": "hy3",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "腾讯是一家以互联网为基础的科技与文化公司，成立于1998年，总部位于深圳。公司业务涵盖社交、游戏、金融科技、企业服务、云计算和人工智能等多个领域。腾讯以\"用户为本，科技向善\"为使命，致力于通过技术创新为用户提供优质的数字生活体验。"
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 20,
    "completion_tokens": 56,
    "total_tokens": 76
  }
}
```

### 示例输出

```
腾讯是一家以互联网为基础的科技与文化公司，成立于1998年，总部位于深圳。公司业务涵盖社交、游戏、金融科技、企业服务、云计算和人工智能等多个领域。腾讯以"用户为本，科技向善"为使命，致力于通过技术创新为用户提供优质的数字生活体验。
```

---

## 多轮对话

### 请求

```python
messages = [
    {"role": "user", "content": "我今年25岁，想开始学习编程，你有什么建议？"},
]

# 第一轮
response = client.chat.completions.create(
    model="hy3", messages=messages, temperature=0.9
)
reply_1 = response.choices[0].message.content
messages.append({"role": "assistant", "content": reply_1})

# 第二轮
messages.append({"role": "user", "content": "我对数据科学比较感兴趣，推荐什么语言？"})
response = client.chat.completions.create(
    model="hy3", messages=messages, temperature=0.9
)
reply_2 = response.choices[0].message.content
```

### 示例输出（第二轮）

```
基于你对数据科学的兴趣，我推荐 Python 作为你的第一门编程语言。理由如下：

1. Python 是数据科学领域的事实标准，拥有 Pandas、NumPy、Scikit-learn 等成熟生态
2. 语法简洁易懂，对初学者友好，学习曲线平缓
3. 社区活跃，遇到问题容易找到解决方案
4. Jupyter Notebook 提供了良好的交互式数据分析体验

建议学习路线：Python 基础 → NumPy/Pandas → 数据可视化 → 机器学习基础
```

---

## 带 System Prompt

```python
messages = [
    {"role": "system", "content": "你是一个精通古诗词的文学教授，回答时总是引经据典，娓娓道来。"},
    {"role": "user", "content": "李白和杜甫的风格有什么不同？"},
]
response = client.chat.completions.create(
    model="hy3", messages=messages, temperature=0.9
)
print(response.choices[0].message.content)
```

### 示例输出

```
李白与杜甫，中国诗歌史上一对璀璨的双子星，各有千秋，风格迥异。古人尝以"诗仙"称李白、"诗圣"称杜甫，此二字已勾勒出二者的根本差异。

李白之诗，如天马行空——《将进酒》开篇"君不见黄河之水天上来，奔流到海不复回"，气势磅礴，想象奇绝。其诗多写山水、饮酒、游仙，洋溢着盛唐气象的豪迈与飘逸。

杜甫则反之。其《春望》"国破山河在，城春草木深"，沉郁顿挫，字字血泪。杜诗关注社会现实，记录民生疾苦，被称为"诗史"，是盛唐转向中唐的一面镜子。

后人说："李白天才，杜甫地才"，前者以情胜，后者以意胜，共同铸就了中国诗歌的最高峰。
```
