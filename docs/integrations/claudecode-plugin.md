# 在 Claude Code 插件（VS Code）中使用 Hy3

> 类别：VS Code 插件
> 「Claude Code for VS Code」是 Claude Code 的 VS Code 扩展版，底层同样走 **Anthropic Messages API**。由于 Hy3 提供的是 OpenAI 兼容接口，需要一层「Anthropic 兼容」桥接（网关或本地代理），再把 `ANTHROPIC_BASE_URL` / `ANTHROPIC_AUTH_TOKEN` / `ANTHROPIC_MODEL` 指向它，即可在 VS Code 内用 Claude Code 插件驱动 Hy3。

## 1. 安装与版本要求

- VS Code ≥ 1.82。
- 扩展市场搜索安装 **Claude Code**（Anthropic 官方发布，即「Claude Code for VS Code」）。
- 一个腾讯云混元 `HY3_API_KEY`。
- 一个「Anthropic 兼容」桥接层（二选一）：
  - **方案 A（推荐）**：提供 Anthropic 兼容表面的网关（如你的 MaaS 网关若同时暴露 Anthropic 协议端点），直接把 `ANTHROPIC_BASE_URL` 指向它。
  - **方案 B（本地代理）**：用 [LiteLLM](https://github.com/BerriAI/litellm) 在本地起一个把 OpenAI 兼容端点翻译成 Anthropic 协议的代理。

## 2. 配置项

| 配置项 | 值（方案 A 网关 / 方案 B litellm） |
|--------|-------------------------------------|
| 协议 | Anthropic Messages API（由桥接层提供） |
| 上游 Hy3 端点 | `https://tokenhub.tencentmaas.com`（OpenAI 兼容） |
| `ANTHROPIC_BASE_URL` | 网关的 Anthropic 端点 **或** `http://localhost:4000`（litellm 本地） |
| `ANTHROPIC_AUTH_TOKEN` | 网关令牌 **或** 任意非空字符串（litellm 本地可不校验） |
| `ANTHROPIC_MODEL` | `hy3`（经桥接层映射到 Hy3） |

### 鉴权

- 桥接层负责把请求转发到 Hy3 并携带 `Authorization: Bearer <HY3_API_KEY>`；插件侧只需填 `ANTHROPIC_AUTH_TOKEN`（网关令牌或占位值）。

## 3. 端到端流程

### 步骤 1：安装插件并配置

> 截图位置：`./screenshots/claudecode-plugin-config.png`（展示 VS Code 中 Claude Code 插件的设置 / 环境变量填写）
> ![Claude Code 插件配置](./screenshots/claudecode-plugin-config.png)

### 步骤 2：第一次对话

在插件面板输入：

```
用一句话介绍你自己
```

收到 Hy3 回复即接入成功。

### 步骤 3：跑通一个真实任务

```
在当前工作区新建 hello.py，打印「Hello, Hy3!」，并运行它
```

插件会调用 Hy3（经桥接层）生成文件并执行，VS Code 终端可看到结果。

> 截图位置：`./screenshots/claudecode-plugin-demo.png`（展示插件调用 Hy3 创建并运行文件的过程）
> ![Claude Code 插件跑通任务](./screenshots/claudecode-plugin-demo.png)

## 4. 常见注意事项

- **协议不匹配是核心坑**：Claude Code 只认 Anthropic 协议，直接把 `ANTHROPIC_BASE_URL` 指向 OpenAI 兼容端点会报 400/格式错误；务必经过桥接层。
- **变量名**：插件版用 `ANTHROPIC_AUTH_TOKEN`（不是 `ANTHROPIC_API_KEY`），`ANTHROPIC_MODEL` 指定模型；填错会回退到默认或报鉴权失败。
- **环境变量 vs 设置**：部分插件版本图形设置项不完整，最稳妥的是用环境变量方式启动 VS Code。
- **模型映射**：用 `--aliases` 或网关映射把 `hy3` 正确映射到 Hy3；若报「model not found」先核对映射。
- **本地代理仅本地用**：方案 B 的 `:4000` 不要暴露到公网；生产请用方案 A 的受信网关。
