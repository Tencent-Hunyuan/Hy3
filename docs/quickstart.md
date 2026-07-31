# Hy3 API QuickStart 快速接入文档

## 1. 基础接入信息
### 1.1 接口Base URL
```
https://tokenhub.tencentmaas.com/v1
```

### 1.2 鉴权方式
- 鉴权方案：`Bearer Token`
- 请求头标准格式：`Authorization: Bearer YOUR_API_KEY`
- API Key 获取途径：登录【TokenHub控制台】创建密钥


### 1.3 model 参数
| 模型名称 | 能力简述 | 上下文窗口 | 最大输入Token | 最大输出Token |
| ---- | ---- | ---- | ---- | ---- |
| `hy3` | 通用场景，强化Coding、长文本、推理、Agent能力 | 256k | 192k | 128k |
| `hy3-preview` | Agent专项负载，MoE架构；支持交互式思考、结构化输出、Function Calling、缓存 | 256k | 192k | 128k |

### 1.4 速率限制说明
TokenHub 采用模型总限额 + 推理服务独立限额双层限流，指标包含 RPM、TPM、TPD。
Hy3 默认模型基线：**RPM=60，TPM=1,000,000**；可配置单推理服务更低配额，不可超出模型基线。

配额超限返回 `HTTP 429 Too Many Requests`，推荐指数退避重试。
细分业务错误码与详细排查方案详见【6. 常见报错与排查】。

## 2. 前置依赖
所有Python示例统一依赖：
```bash
pip install openai python-dotenv
```
- `openai`：官方兼容SDK，用于调用Hy3兼容接口
- `python-dotenv`：读取本地 `.env` 环境变量，隔离密钥

## 3. 最小可运行示例
### 3.1 cURL 请求示例
```bash
curl -X POST 'https://tokenhub.tencentmaas.com/v1/chat/completions' \
-H 'Authorization: Bearer YOUR_API_KEY' \
-H 'Content-Type: application/json' \
-d '{
    "model": "hy3",
    "messages": [
        {"role": "user", "content": "你好，请简单介绍一下你自己"}
    ],
    "stream": false
}'
```

### 3.2 Python OpenAI SDK 示例
配置`.env` 文件，写入密钥与接口信息：
```env
HY3_API_KEY=你的API密钥
HY3_BASE_URL=https://tokenhub.tencentmaas.com/v1
HY3_MODEL=hy3
```

运行代码：
```python
from openai import OpenAI
from dotenv import load_dotenv
import os

load_dotenv()

client = OpenAI(
    api_key=os.getenv("HY3_API_KEY"),
    base_url=os.getenv("HY3_BASE_URL")
)

response = client.chat.completions.create(
    model=os.getenv("HY3_MODEL"),
    messages=[{"role": "user", "content": "你好，请简单介绍一下你自己"}]
)
print(response.choices[0].message.content)
print(response.model_dump_json(indent=2)) # 取消注释，打印完整原始响应用于调试
```

## 4. 核心请求参数说明
| 参数名 | 是否必选 | 类型 | 说明 |
| ---- | ---- | ---- | ---- |
| `model` | 是 | string | 模型标识，可选值：`hy3` / `hy3-preview` |
| `messages` | 是 | array | 聊天上下文消息数组；支持 `system`/`user`/`assistant`/`tool` 角色 |
| `temperature` | 否 | float | 取值 `[0, 2]`。数值越低输出越稳定、逻辑性强；越高随机性、创造性越强；建议与`top_p`二选一调节 |
| `top_p` | 否 | float | 核采样概率阈值 `[0,1]`，控制候选token范围；不建议和temperature同时大幅调整 |
| `max_tokens` | 否 | integer | 限制单次响应最大输出 Token 数。思考类模型的推理 Token 与回答 Token 共享此额度，建议适当调大 |
| `stop` | 否 | string / string[] | 停止序列，模型命中文本后终止输出；最多支持4个停止词 |
| `stream` | 否 | boolean | 是否开启流式输出；`true`=逐块返回，`false`=完整返回，默认`false` |
| `stream_options` | 否 | object | 流式配套参数；`{"include_usage": true}` 可在最后一条chunk返回完整usage统计（仅`stream=true`生效） |
| `tools` | 否 | array | Function Calling工具定义数组；每个工具包含 type: "function" 与 function 对象（含 name / description / parameters）；Agent工具调用场景必填，普通对话无需填写 |
| `thinking` | 否 | object | 深度思考开关；`{"type":"enabled"}`开启深度思考；`{"type":"disabled"}`关闭深度思考（默认）。不开启思考时，reasoning_effort 参数无效 |
| `reasoning_effort` | 否 | string | Hy3深度思考档位，取值 `low / medium / high`；复杂数学、逻辑推理推荐 `high` |

## 5. 返回响应结构简要说明
调用成功返回标准 `chat.completion` 对象，核心字段：
- `id`：请求唯一ID，用于问题排查
- `model`：实际调用模型名称
- `choices`：模型生成结果数组；`finish_reason` 标识结束原因：`stop`正常结束 / `length`超限 / `tool_calls`触发工具调用
- `usage`：Token消耗统计（计费依据）
    - `prompt_tokens`：输入token数量
    - `completion_tokens`：输出token数量（包含推理思考token）
    - `total_tokens`：输入+输出总token

## 6. 常见报错与排查
| HTTP状态码 | 业务错误码 | 报错信息 | 根因 | 解决方案 |
|--------|--------|--------|------|---------|
| 401 Unauthorized | - | 鉴权失败 | API Key错误、缺少Bearer前缀、密钥首尾空格 | 核对密钥；请求头格式 `Bearer 空格 API_KEY` |
| 402 Payment Required | 401006 | endpoint is inactive | 账号免费Token额度耗尽、推理服务未激活；个人免费额度对部分高级能力存在限制 | 切换按Token计费服务，或联系犀牛鸟负责人获取项目专属密钥 |
| 400 | - | model not found | model名称拼写错误 | 严格使用 `hy3` / `hy3-preview`，全小写 |
| 410 | 410001 | CodeSessionExpired | 会话绑定provider已下线 | 使用全新X-Session-ID重建会话 |
| 413 | 413001 | CodeRequestBodyTooLarge | 请求体过大，超出允许字节上限 | 拆分长输入、精简消息内容后重试 |
| 429 Too Many Requests | 429001 | CodeRateLimitExceeded | 请求速率超过模型通用阈值 | 降低调用频率；代码实现指数退避重试；联系售后申请提升配额 |
| 429 Too Many Requests | 429002 | CodeRPMLimitExceeded | 请求超过模型RPM（每分钟请求数）阈值 | 降低调用频率；代码实现指数退避重试；联系售后申请提升配额 |
| 429 Too Many Requests | 429003 | CodeTPMLimitExceeded | Token用量超过模型TPM（每分钟Token）阈值 | 降低调用频率；代码实现指数退避重试；联系售后申请提升配额 |
| 429 Too Many Requests | 429004 | CodeTPDLimitExceeded | Token用量超过模型TPD（每日Token）阈值 | 降低调用频率；代码实现指数退避重试；联系售后申请提升配额 |
| 429 Too Many Requests | 429005 | CodeConcurrencyLimitExceeded | 请求超过模型并发上限 | 减少并发请求数量；代码实现指数退避重试 |
| 429 Too Many Requests | 429006 | CodeUpstreamRateLimitExceeded | 模型服务繁忙、达到服务容量上限 | 降低请求频率，间隔一段时间重试 |
| 451 | 451001 | CodeContentFiltered | 输入/输出内容触发安全策略拦截 | 输入或输出内容触发安全策略，请调整内容后重试 |
| 499 | 499001 | CodeRequestCanceled | 客户端主动断开连接 | 检查客户端网络、超时配置，避免主动中断长连接（流式场景高频出现） |
| - | - | 网络超时 | 代理/防火墙干扰、网络链路问题 | 关闭系统代理；国内网络可直连TokenHub域名 |
| - | `Missing credentials` | 密钥读取为空 | `.env`路径错误、Windows自动附加后缀`.env.txt`、未正确加载环境变量 | 确认`.env`放置项目根目录；脚本使用`load_dotenv("../.env")`；文件管理器开启【显示文件扩展名】 |
| - | ModuleNotFoundError | No module named openai | 依赖包未安装 | 执行 `pip install openai python-dotenv`，或 `pip install -r requirements.txt` |

## 7. examples 目录说明
examples 目录下所有 `.py` 文件均为**开箱即用可直接运行**完整示例代码，配套同名 `.md` 说明文档；
每份 md 文档包含：HTTP 请求样例、完整 Python 源码、接口返回字段解析、程序真实运行输出四部分内容，方便调试查阅。

目录文件清单：
1. `01_basic_chat.py`
   配套文档：`01_basic_chat.md`
   功能：基础单轮对话、多轮上下文连续对话演示，展示 messages 上下文拼接规范。

2. `02_streaming.py`
   配套文档：`02_streaming.md`
   功能：流式输出调用，逐块（chunk）实时解析打印，实现打字机效果交互。

3. `03_stream_vs_non_stream.py`
   配套文档：`03_stream_vs_non_stream.md`
   功能：流式 / 非流式请求对照，自动统计 TTFT 首 token 时延、完整生成总耗时，直观对比两种交互模式性能差异。

4. `04_tool_calling.py`
   配套文档：`04_tool_calling.md`
   功能：Function Calling 工具调用完整闭环，包含单次工具调用、多轮循环工具调用场景。

5. `05_reasoning_mode.py`
   配套文档：`05_reasoning_mode.md`
   功能：Hy3 专属深度思考能力演示，切换 `thinking` 总开关 + `reasoning_effort`（low/medium/high）多档位对比，区分有无思维链输出差异。

6. `06_error_handling.py`
   配套文档：`06_error_handling_retry.md`
   功能：生产级异常捕获与二进制指数退避重试；覆盖网络超时、连接失败、429限流、鉴权/参数永久错误等场景，区分可重试与不可重试异常，避免无效额度消耗。