# WorkBuddy 接入 Hy3

## 工具简介

[WorkBuddy](https://www.workbuddy.cn) 是腾讯出品的全场景 AI 办公工作台，支持自然语言下达任务、自主规划执行、操作本地文件，覆盖文档、数据分析、PPT、代码开发等场景。WorkBuddy **内置了混元系列模型（含 Hy3）**，同时也支持接入任意 OpenAI 兼容的第三方模型。

> 本指南关联一个真实作品：**hy3-gomoku**（水墨风五子棋网页游戏）就是用 WorkBuddy 开发、并由 Hy3 提供 AI 对弈推理的，见 [hy3-gomoku 仓库](https://github.com/L-85/hy3-gomoku)。

## 适用场景

- 在 WorkBuddy 里直接选用 Hy3 作为任务执行模型
- 用自己的 Hy3 API Key（腾讯云 TokenHub / Novita 等）接入，不消耗 WorkBuddy 积分
- 用 WorkBuddy 快速做出一个「Hy3 驱动」的小应用（如网页小游戏）

## 安装与版本要求

- WorkBuddy 桌面版（Windows / macOS / Linux），从 [workbuddy.cn](https://www.workbuddy.cn) 下载
- 已登录 WorkBuddy 账号
- 若走「自定义模型」路径，需要一个 Hy3 端点与 API Key（推荐 腾讯云 TokenHub）

## 两种接入方式

### 方式 A：直接用内置 Hy3（最省事）

WorkBuddy 模型列表内置了 Hy3。点击底部模型选择器，在列表中选择 Hy3 即可，无需任何配置。该方式按 WorkBuddy 积分计费。

### 方式 B：自定义模型，用自己的 Key（不耗积分）

WorkBuddy 支持接入任意 OpenAI 兼容端点，把 Hy3 通过 腾讯云 TokenHub / Novita 等平台接进来，费用由对应平台结算，与 WorkBuddy 积分无关。

#### 图形界面配置

1. 点击底部模型选择器（显示当前模型名）→ 在列表底部点击 **「配置自定义模型」**
2. 在「模型」页点击右上角 **「+ 添加模型」**
3. 提供商下拉选择 **「自定义 / Custom」**（仅支持 OpenAI 兼容协议）
4. 填写四项：

| 字段 | 值 |
| --- | --- |
| 接口地址 | `https://tokenhub.tencentmaas.com/v1/chat/completions` |
| API Key | 你的 Hy3 Key（`sk-...`） |
| 模型名称 | `hy3` |
| 供应商 | `OpenAI`（或任意标识） |

5. 点击保存，模型即出现在模型选择器中。

#### 配置文件方式（models.json）

编辑 `~/.workbuddy/models.json`（Windows 为 `C:\Users\<用户名>\.workbuddy\models.json`）：

```json
{
  "models": [
    {
      "id": "hy3",
      "name": "Hy3 (腾讯云 TokenHub)",
      "vendor": "OpenAI",
      "apiKey": "sk-你的密钥",
      "url": "https://tokenhub.tencentmaas.com/v1/chat/completions",
      "supportsToolCall": true,
      "supportsImages": false,
      "maxInputTokens": 262144
    }
  ]
}
```

保存后 WorkBuddy 会自动热重载（约 1 秒），无需重启。

## 配置示意图

![WorkBuddy 配置示意](./assets/workbuddy.png)

## 端到端 demo（真实案例：五子棋）

用 WorkBuddy + Hy3 从零做出一个五子棋小应用：

1. 在 WorkBuddy 中选好 Hy3（方式 A 内置，或方式 B 自定义模型）
2. 下达一句话任务：「做一个水墨风五子棋网页游戏，AI 对手用 Hy3 的 OpenAI 兼容接口实时推理，支持人机对战、思考过程展示、悔棋和胜负判定」
3. WorkBuddy 自主规划并产出 `index.html` / `styles.css` / `app.js` 等文件，其中 `app.js` 通过 OpenAI 兼容协议调用 Hy3：

```javascript
// 每轮把棋盘状态发给 Hy3，让它返回落子坐标
fetch("https://tokenhub.tencentmaas.com/v1/chat/completions", {
  method: "POST",
  headers: { "Authorization": "Bearer " + apiKey, "Content-Type": "application/json" },
  body: JSON.stringify({
    model: "hy3",
    messages: [/* 棋盘状态 + 落子历史 */],
    stream: true,
  }),
});
```

4. 运行后，人机对战中的 AI 对手即由 Hy3 提供推理，思考链流式显示在思考面板中。

该作品已开源：https://github.com/L-85/hy3-gomoku （含 ≤1min 演示视频）。

## 常见注意事项

- **接口地址必须以 `/chat/completions` 结尾**：WorkBuddy 会原样向该地址 POST，不会自动拼接路径；填 `/v1` 或带末尾斜杠会调用失败。
- **不要写 `availableModels` 白名单**：一旦配置了该字段，WorkBuddy 只显示白名单里的模型，内置的 Auto / 混元等默认模型会被全部隐藏。想同时保留内置模型就别写这个字段。
- **模型名大小写敏感**：腾讯云 TokenHub 是 `hy3`，Novita 是 `tencent/hy3`，必须与平台文档一致。
- **工具调用开关**：勾选「工具调用」前，确认底层模型支持 function calling；Hy3 原生支持，自建 vLLM 时需加 `--tool-call-parser hy_v3`。
- **Key 安全**：`models.json` 是明文 JSON，只存本地、不上传云端，但不要把该文件同步到公共 Git 仓库。
- **排查失败顺序**：先看接口地址是否多斜杠 → Key 是否复制完整（常有末尾空格）→ 模型名是否一致 → 非标准端点需勾选「自定义协议」。
