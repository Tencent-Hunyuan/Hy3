# 在 OpenCode 桌面端中使用 Hy3

> 类别：AI 桌面客户端
> OpenCode 除了终端 TUI，还提供带图形界面的**桌面端**（Desktop）。它和终端版共用同一套 Provider 配置（本质仍是 OpenAI 兼容端点），区别只是可以在设置面板里用 GUI 填写 Base URL / Key / 模型，不必手写 `opencode.json`。

## 1. 安装与版本要求

- 下载桌面端：从 https://opencode.ai 的 Releases / 下载页获取对应平台（Windows / macOS / Linux）安装包并安装。
- 启动后验证：关于页或设置里能看到版本号即可。
- 一个腾讯云混元 `HY3_API_KEY`。
- 底层与终端版共用配置文件 `~/.config/opencode/opencode.json`（JSONC），因此 GUI 填写与手写 JSON 二选一皆可。

## 2. 配置项

| 配置项 | 值 |
|--------|-----|
| 协议 | OpenAI 兼容 |
| Provider | 自定义 OpenAI 兼容（GUI 中选择 / 在 `opencode.json` 声明 `baseURL` / `apiKey` / `models`） |
| Base URL | `https://tokenhub.tencentmaas.com/v1` |
| API Key | 你的 `HY3_API_KEY` |
| Model | `hy3` |
| 配置入口 | 桌面端 → 设置（齿轮）→ Providers → 添加 / 编辑 Provider |

### 鉴权

桌面端在请求时携带 `Authorization: Bearer <KEY>`，填入腾讯云 Key 即可。

## 3. 端到端流程

### 步骤 1：打开 Provider 设置

启动桌面端 → 右上角 / 侧边「设置（齿轮）」→ **Providers**（或「模型提供商」）→ 选择添加 **OpenAI 兼容** 类 Provider（不同版本文案可能为「Custom / OpenAI Compatible」）。

### 步骤 2：填写端点

- **Base URL**：`https://tokenhub.tencentmaas.com/v1`
- **API Key**：`HY3_API_KEY`
- **Model / 模型 ID**：`hy3`
- 保存。

> 若桌面端未提供图形表单，可直接编辑 `~/.config/opencode/opencode.json`，内容与终端版 [`opencode.md`](./opencode.md) 一致（声明 `api: { type: "openai", baseURL, apiKey }` + `models: ["hy3"]`）。

> 截图位置：`./screenshots/opencode-desktop-config.png`（展示桌面端 Provider 设置里 Base URL / Key / 模型 的填写）
> ![OpenCode 桌面端配置](./screenshots/opencode-desktop-config.png)

### 步骤 3：第一次对话

在桌面端主对话框输入：

```
用一句话介绍你自己
```

收到 Hy3 回复即接入成功。

### 步骤 4：跑通一个真实任务

```
在当前目录新建 hello.py，打印「Hello, Hy3!」，并运行它
```

桌面端会调用 Hy3 生成文件并执行，界面内能看到结果与输出。

> 截图位置：`./screenshots/opencode-desktop-demo.png`（展示桌面端调用 Hy3 创建并运行文件的过程）
> ![OpenCode 桌面端跑通任务](./screenshots/opencode-desktop-demo.png)

## 4. 常见注意事项

- **GUI 与 JSON 等价**：桌面端和终端版读写同一个 `opencode.json`，GUI 填错时可改 JSON 兜底，反之亦然。
- **字段名以官网为准**：Provider 结构随版本变化，若保存后报「provider / model not found」，对照 `opencode.ai/docs/providers` 微调。
- **模型 ID 一致**：`hy3` 必须在控制台有效模型 ID 列表内，否则 404。
- **Base URL 不要带 `/chat/completions`**：TokenHub 已含完整路径，按网关控制台地址填写即可。
