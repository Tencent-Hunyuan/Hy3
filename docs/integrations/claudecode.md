# 在 Claude Code 中使用 Hy3

> 类别：AI 命令行工具
> Claude Code 是 Anthropic 的终端编码 Agent，原生走 Anthropic Messages API。由于 Hy3 提供的是 **OpenAI 兼容** 接口，需要一层「Anthropic 兼容」桥接（网关或本地代理），再把 `ANTHROPIC_BASE_URL` 指向它，即可用 Claude Code 驱动 Hy3。

## 1. 安装与版本要求

- 安装：`npm install -g @anthropic-ai/claude-code`（包名以官方最新为准）。
- 验证：`claude --version`。
- 一个腾讯云混元 `HY3_API_KEY`。
- 一个「Anthropic 兼容」桥接层（二选一）：
  - **方案 A（推荐，省事）**：使用提供 Anthropic 兼容表面的网关（如你的 MaaS 网关若同时暴露 Anthropic 协议端点），直接把 `ANTHROPIC_BASE_URL` 指向它。
  - **方案 B（本地代理）**：用 [LiteLLM](https://github.com/BerriAI/litellm) 在本地起一个把 OpenAI 兼容端点翻译成 Anthropic 协议的代理。

## 2. 配置项

| 配置项 | 值（方案 A 网关 / 方案 B litellm） |
|--------|-------------------------------------|
| 协议 | Anthropic Messages API（由桥接层提供） |
| 上游 Hy3 端点 | `https://tokenhub.tencentmaas.com`（OpenAI 兼容） |
| `ANTHROPIC_BASE_URL` | 网关的 Anthropic 端点 **或** `http://localhost:4000`（litellm 本地） |
| `ANTHROPIC_API_KEY` | 网关令牌 **或** 任意非空字符串（litellm 本地可不校验） |
| 模型名 | `hy3`（经桥接层映射到 Hy3） |

### 鉴权

- 桥接层负责把请求转发到 Hy3，并携带 `Authorization: Bearer <HY3_API_KEY>`；Claude Code 侧只需填 `ANTHROPIC_API_KEY`（网关令牌或占位值）。

## 3. 端到端流程

### 步骤 1：配置并启动 Claude Code

> 截图位置：`./screenshots/claudecode-config.png`（展示 `ANTHROPIC_BASE_URL` / `ANTHROPIC_API_KEY` 环境变量设置，或 `claude config` 中的对应项）
> ![Claude Code 配置](./screenshots/claudecode-config.png)

### 步骤 2：第一次对话

在 Claude Code 里输入：

```
用一句话介绍你自己
```

收到 Hy3 回复即接入成功。

### 步骤 3：跑通一个真实任务

```
在当前目录新建 hello.py，打印「Hello, Hy3!」，并运行它
```

Claude Code 会把任务交给 Hy3（经桥接层），生成文件并执行。

> 截图位置：`./screenshots/claudecode-demo.png`（展示 Claude Code 调用 Hy3 创建并运行文件的过程）
> ![Claude Code 跑通任务](./screenshots/claudecode-demo.png)

## 4. 常见注意事项

- **协议不匹配是核心坑**：Claude Code 只认 Anthropic 协议，直接把 `ANTHROPIC_BASE_URL` 指向 OpenAI 兼容端点会报 400/格式错误；务必经过桥接层。
- **模型映射**：Claude Code 内部可能默认要某个模型名，用 `--aliases` 或网关的模型映射把 `hy3` 正确映射到 Hy3；若报「model not found」，先核对映射。
- **本地代理仅本地用**：方案 B 的 `:4000` 不要暴露到公网；生产请用方案 A 的受信网关。
- **Base URL 一致性**：`ANTHROPIC_BASE_URL` 必须是桥接层地址，不是 Hy3 原始 OpenAI 端点。
