# 主流 AI 工具 × 腾讯混元 Hy3 接入指南（rhinobird2026）

> 本目录收录 ≥ 5 个主流 AI 产品/工具接入 Hy3 的实战指南，目标：**让任何终端用户都能在 5 分钟内把 Hy3 用起来**。
> 配套的 Hy3 小作品（demo）见 [`../../../demos/hy3-prompt-lab/`](../../../demos/hy3-prompt-lab/)。

## 工具清单

| # | 类别 | 工具 | 难度 | 指南 | 核心能力 |
| - | ---- | ---- | ---- | ---- | -------- |
| 1 | 聚合网页平台 / API | **OpenRouter** | ⭐ | [📖 openrouter.md](./openrouter.md) | 统一鉴权、Web Playground、Function Calling |
| 2 | AI IDE | **Cursor** | ⭐⭐ | [📖 cursor.md](./cursor.md) | 内联补全、Chat、Composer Agent |
| 3 | AI 工具 | **CodeBuddy / WorkBuddy** | ⭐⭐ | [📖 codebuddy-workbuddy.md](./codebuddy-workbuddy.md) | 多 Provider、Composer、WorkBuddy 桌面 Agent |
| 4 | VS Code 插件 | **Cline** | ⭐⭐ | [📖 cline.md](./cline.md) | 开源 Agent、工具执行、文件读写 |
| 5 | 低代码 / Agent 平台 | **Dify** | ⭐⭐⭐ | [📖 dify.md](./dify.md) | Chatbot、Workflow、知识库 |

> 全部指南统一结构：① 安装与版本要求 → ② 配置项（base url / model name / 鉴权 / 协议） → ③ 端到端 demo（截图/GIF）→ ④ 常见注意事项 → ⑤ 验证清单。

## 共用前置条件

1. 一个 OpenAI 兼容的 Hy3 端点（任选其一）：
   - **OpenRouter**（最省事）：<https://openrouter.ai/> → 注册 → 创建 Key。
   - **腾讯云官方**：<https://console.cloud.tencent.com/hunyuan> → 开通服务 → 创建 API Key（注意：需 TC3-HMAC-SHA256 签名，推荐在客户端外用代理）。
2. 一个能联网的客户端（IDE / 编辑器 / 浏览器 / 自建 Dify）。
3. ≥ $0.5 的 OpenRouter 余额或腾讯云混元开通。

## 一图看懂 Hy3 协议

```
┌──────────────────────────────────────────────────────────────┐
│                      Hy3 模型 (腾讯混元)                      │
│                                                              │
│  协议：OpenAI 兼容 (Chat Completions + Function Calling)     │
│  base url:                                                   │
│    • OpenRouter:   https://openrouter.ai/api/v1              │
│    • 腾讯云:        https://hunyuan.tencent.com/v1            │
│  model name 示例:                                            │
│    • tencent/hunyuan-a13b       (A13B 通用)                  │
│    • tencent/hunyuan-pro        (Pro · 推理强)               │
│    • tencent/hunyuan-standard   (Standard · 性价比)         │
│    • tencent/hunyuan-lite       (Lite · 高并发)              │
│    • tencent/hunyuan-turbo      (Turbo · 高速)               │
│    • hunyuan-functioncall       (直连腾讯云的强工具调用版)   │
│    • hunyuan-vision / hunyuan-embedding  (多模态/向量)        │
│  鉴权：Bearer <API_KEY>                                      │
│  关键 header：可选 HTTP-Referer / X-Title                     │
└──────────────────────────────────────────────────────────────┘
```

**只要你的工具支持 OpenAI 协议 + 自定义 base URL，Hy3 就能接进去。**

## 选哪个工具起步？

| 你的场景 | 推荐 | 原因 |
| -------- | ---- | ---- |
| 我想最快跑通 | OpenRouter | 30 秒出第一句中文 |
| 我主要写代码 | Cursor | 内联补全 + Chat + Agent 全部能用 |
| 我在用腾讯全家桶 | CodeBuddy / WorkBuddy | 国内延迟低、合规简单 |
| 我想完全开源 + 自托管 | Cline | Apache 2.0，无中间商 |
| 我想搭知识库 / Workflow | Dify | 可视化，最适合业务系统 |
| 我想自定义 GUI | Hy3 Prompt Lab | 见 [demos/](../../../demos/hy3-prompt-lab/) |

## 后续补充

欢迎社区补充更多工具：

- VS Code: Continue / Roo Code / Tabby
- CLI: Aider / Codex CLI / Claude Code
- 框架: LangChain / LlamaIndex / Haystack
- Dify 替代: FastGPT / AnythingLLM
- 国内: 火山方舟 / 智谱 / 文心

新增指南请保持同样的 5 段结构。

---

> 维护者：rhinobird2026 · 2026-07
