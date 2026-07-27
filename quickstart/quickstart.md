# Hy3 API Quickstart

> **5 分钟跑通第一次调用，半小时上手主要能力**

---

## 目录

- [基础信息](#基础信息)
- [环境准备](#环境准备)
- [最小可运行示例](#最小可运行示例)
  - [curl 调用](#curl-调用)
  - [Python OpenAI SDK 调用](#python-openai-sdk-调用)
- [核心参数说明](#核心参数说明)
- [常见报错排查](#常见报错排查)
- [Examples 索引](#examples-索引)

---

## 基础信息

| 项目 | 说明 |
|:---|:---|
| **Base URL** | `http://127.0.0.1:8000/v1` |
| **API Key** | `EMPTY` |
| **Model Name** | `hy3` |
| **协议兼容** | OpenAI Chat Completions API（`/v1/chat/completions`） |
| **上下文长度** | 256K tokens |
| **推荐参数** | `temperature=0.9`, `top_p=1.0` |
| **推理模式** | `reasoning_effort`: `"no_think"`/ `"low"` / `"high"` |

### 速率限制

自部署场景下速率限制取决于硬件配置和 vLLM/SGLang 的并发设置：

- **默认并发**：由 `--max-num-seqs` 控制（vLLM 默认 256）
- **Token 速率**：取决于 GPU 数量和型号（8×H20-3e 约 30-50 tokens/s/request）
- **建议**：生产环境配合 Nginx/API Gateway 做限流

---

## 环境准备

### 1. 部署 Hy3 服务

使用 vLLM 部署（推荐）：

```bash
# 安装 vLLM
uv venv --python 3.12 --seed --managed-python
source .venv/bin/activate
git clone https://github.com/vllm-project/vllm.git
cd vllm
uv pip install --editable . --torch-backend=auto

# 启动服务（8 GPU，开启 MTP 加速）
export VLLM_FLASHINFER_ALLREDUCE_BACKEND=trtllm
vllm serve tencent/Hy3 \
  --tensor-parallel-size 8 \
  --speculative-config.method mtp \
  --speculative-config.num_speculative_tokens 2 \
  --tool-call-parser hy_v3 \
  --reasoning-parser hy_v3 \
  --enable-auto-tool-choice \
  --port 8000 \
  --served-model-name hy3
```

使用 SGLang 部署：

```bash
# 安装 SGLang
git clone https://github.com/sgl-project/sglang
cd sglng
pip3 install pip --upgrade
pip3 install "transformers>=5.6.0"
pip3 install -e "python"

# 启动服务
python3 -m sglang.launch_server \
  --model tencent/Hy3 \
  --tp-size 8 \
  --tool-call-parser hunyuan \
  --reasoning-parser hunyuan \
  --speculative-num-steps 2 \
  --speculative-eagle-topk 1 \
  --speculative-num-draft-tokens 3 \
  --speculative-algorithm EAGLE \
  --port 8000 \
  --served-model-name hy3
```

### 2. 安装客户端依赖

```bash
pip install openai requests httpx
```

---

## 最小可运行示例

### curl 调用

**单轮对话（最简）**

```bash
curl -s http://127.0.0.1:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer EMPTY" \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "你好！请简单介绍一下你自己。"}
    ],
    "temperature": 0.9,
    "top_p": 1.0
  }'
```

**预期响应**

```json
{
  "id": "chatcmpl-xxx",
  "object": "chat.completion",
  "created": 1700000000,
  "model": "hy3",
  "choices": [
    {
      "index": 0,
      "message": {
        "role": "assistant",
        "content": "你好！我是 Hy3，由腾讯混元团队研发的混合专家模型..."
      },
      "finish_reason": "stop"
    }
  ],
  "usage": {
    "prompt_tokens": 15,
    "completion_tokens": 128,
    "total_tokens": 143
  }
}
```

**流式调用**

```bash
curl -s http://127.0.0.1:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer EMPTY" \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "用一句话介绍量子计算。"}
    ],
    "temperature": 0.9,
    "top_p": 1.0,
    "stream": true
  }'
```

**开启思考模式**

```bash
curl -s http://127.0.0.1:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer EMPTY" \
  -d '{
    "model": "hy3",
    "messages": [
      {"role": "user", "content": "证明根号2是无理数。"}
    ],
    "temperature": 0.9,
    "top_p": 1.0,
    "extra_body": {
      "chat_template_kwargs": {
        "reasoning_effort": "high"
      }
    }
  }'
```

---

### Python OpenAI SDK 调用

```python
from openai import OpenAI

# 初始化客户端
client = OpenAI(
    base_url="http://127.0.0.1:8000/v1",
    api_key="EMPTY",  # 自部署无需真实 key
)

# 单轮对话
response = client.chat.completions.create(
    model="hy3",
    messages=[
        {"role": "user", "content": "你好！请简单介绍一下你自己。"},
    ],
    temperature=0.9,
    top_p=1.0,
)

print(response.choices[0].message.content)
```

**流式调用**

```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="EMPTY")

stream = client.chat.completions.create(
    model="hy3",
    messages=[
        {"role": "user", "content": "用一句话介绍量子计算。"}
    ],
    temperature=0.9,
    top_p=1.0,
    stream=True,
)

for chunk in stream:
    if chunk.choices[0].delta.content:
        print(chunk.choices[0].delta.content, end="", flush=True)
print()
```

**开启思考模式**

```python
from openai import OpenAI

client = OpenAI(base_url="http://127.0.0.1:8000/v1", api_key="EMPTY")

response = client.chat.completions.create(
    model="hy3",
    messages=[
        {"role": "user", "content": "证明根号2是无理数。"},
    ],
    temperature=0.9,
    top_p=1.0,
    extra_body={
        "chat_template_kwargs": {
            "reasoning_effort": "high"
        }
    },
)

print(response.choices[0].message.content)
```

---

## 核心参数说明

### 基础参数

| 参数 | 类型 | 默认值 | 说明 |
|:---|:---|:---|:---|
| `model` | string | **必填** | 模型名称，固定为 `"hy3"` |
| `messages` | array | **必填** | 对话消息数组，包含 `role` 和 `content` |
| `temperature` | float | `1.0` | 采样温度，推荐 `0.9`。值越高输出越随机 |
| `top_p` | float | `1.0` | 核采样概率，推荐 `1.0`。与 temperature 二选一调整 |
| `max_tokens` | int | `null` | 最大生成 token 数，不设置则自动生成至结束 |
| `stop` | string/array | `null` | 停止符，遇到即停止生成。如 `["\n\n", "END"]` |
| `stream` | boolean | `false` | 是否启用流式输出 |

### 工具调用参数

| 参数 | 类型 | 说明 |
|:---|:---|:---|
| `tools` | array | 工具定义数组，每个工具包含 `type`、`function`（含 `name`、`description`、`parameters`） |
| `tool_choice` | string/object | 工具选择策略：`"auto"`（自动）、`"none"`（禁用）、`"required"`（强制调用）、指定工具 |

### 思考模式参数

通过 `extra_body` 传入：

```python
extra_body={
    "chat_template_kwargs": {
        "reasoning_effort": "high"  # "no_think" | "low" | "high"
    }
}
```

| 值 | 说明 | 适用场景 |
|:---|:---|:---|
| `"no_think"` | 默认，直接回复，不展示思考过程 | 日常对话、简单问答 |
| `"low"` | 轻度思考 | 中等复杂度任务 |
| `"high"` | 深度思维链 | 数学推理、复杂编程、逻辑分析 |

### 消息角色

| 角色 | 说明 |
|:---|:---|
| `system` | 系统提示，设定模型行为 |
| `user` | 用户输入 |
| `assistant` | 模型回复（用于多轮对话上下文） |
| `tool` | 工具调用结果（用于 tool calling 场景） |

---

## 常见报错排查

### 1. 连接拒绝 `Connection refused`

```
httpx.ConnectError: All connection attempts failed
```

**原因**：vLLM/SGLang 服务未启动或端口不对

**排查**：
```bash
# 检查服务是否运行
curl http://127.0.0.1:8000/health

# 检查端口监听
netstat -tlnp | grep 8000
```

### 2. 模型不存在 `Model not found`

```
{"error": {"message": "The model `hy3` does not exist", "type": "invalid_request_error"}}
```

**原因**：`--served-model-name` 与请求中的 `model` 不一致

**排查**：确认启动命令中的 `--served-model-name` 值，请求中的 `model` 必须与之匹配

### 3. 请求超时 `Timeout`

```
httpx.ReadTimeout: timed out
```

**原因**：生成时间过长（长文本、思考模式），默认超时不够

**排查**：
```python
# 增加超时时间
client = OpenAI(
    base_url="http://127.0.0.1:8000/v1",
    api_key="EMPTY",
    timeout=300.0,  # 5 分钟
)
```

### 4. 限流 `Rate limit exceeded`

```
{"error": {"message": "Rate limit exceeded", "type": "rate_limit_error"}}
```

**原因**：并发请求超过服务端限制

**排查**：
- 减少并发数
- 增加 `--max-num-seqs` 参数（vLLM）
- 实现指数退避重试（见 [Example 06](examples/06_error_handling.py)）

### 5. Token 超限 `Context length exceeded`

```
{"error": {"message": "This model's maximum context length is 262144 tokens", "type": "invalid_request_error"}}
```

**原因**：输入 token 数超过 256K 上下文限制

**排查**：
- 缩短输入文本
- 使用 `max_tokens` 限制输出长度
- 检查多轮对话是否累积了过多历史

### 6. 工具调用格式错误

```
{"error": {"message": "Invalid tool definition", "type": "invalid_request_error"}}
```

**原因**：`tools` 参数格式不符合 OpenAI 规范

**排查**：确保工具定义格式正确：
```python
tools = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "获取天气信息",
            "parameters": {
                "type": "object",
                "properties": {
                    "location": {"type": "string", "description": "城市名称"}
                },
                "required": ["location"]
            }
        }
    }
]
```

---

## Examples 索引

| 编号 | 示例 | 文件 | 说明 |
|:---|:---|:---|:---|
| 01 | Basic Chat | [01_basic_chat.py](examples/01_basic_chat.py) | 单轮/多轮对话基础 |
| 02 | Streaming | [02_streaming.py](examples/02_streaming.py) | 流式请求 + 逐 chunk 解析 |
| 03 | Streaming vs Non-Streaming | [03_streaming_vs_nonstreaming.py](examples/03_streaming_vs_nonstreaming.py) | 首 token 时延 / 总耗时对比 |
| 04 | Tool Calling | [04_tool_calling.py](examples/04_tool_calling.py) | 单次调用 + 多轮工具循环 |
| 05 | Reasoning Mode | [05_reasoning_mode.py](examples/05_reasoning_mode.py) | 思考过程开/关对比 |
| 06 | Error Handling | [06_error_handling.py](examples/06_error_handling.py) | 超时/限流/网络错误重试与退避 |

---

## 快速验证清单

- [ ] vLLM/SGLang 服务已启动（`curl http://127.0.0.1:8000/health` 返回 200）
- [ ] `pip install openai` 已安装
- [ ] 运行 `python examples/01_basic_chat.py` 能看到模型回复
- [ ] 运行 `python examples/02_streaming.py` 能看到逐字输出
- [ ] 运行 `python examples/04_tool_calling.py` 能看到工具调用结果

完成以上步骤，你已经掌握了 Hy3 API 的核心用法！接下来可以探索更多 examples 中的高级功能。
