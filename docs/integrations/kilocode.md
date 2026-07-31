# 在 Kilo Code 中使用 Hy3

> 类别：VS Code 插件
> Kilo Code 是 VS Code 里的开源 AI 编码 Agent（派生自 Roo/Cline）。它内置「OpenAI 兼容」Provider，把 Hy3 接入后可在编辑器内完成「读代码 → 改文件 → 跑命令」的 Agent 式编码。

## 1. 安装与版本要求

- VS Code ≥ 1.82。
- 扩展市场搜索安装 **Kilo Code**（Kilo Code 官方发布）。
- 一个腾讯云混元 `HY3_API_KEY`。

## 2. 配置项

| 配置项 | 值 / 位置 |
|--------|-----------|
| 协议 | OpenAI 兼容 |
| API 提供商 | `OpenAI 兼容` |
| 基础 URL | `https://tokenhub.tencentmaas.com/v1` |
| API 密钥 | 你的 `HY3_API_KEY` |
| 模型 | `hy3`（模型 ID） |
| 配置入口 | Kilo Code 侧边栏 → 设置（齿轮）→ API 提供商选「OpenAI 兼容」 |

### 鉴权

Kilo Code 在请求时携带 `Authorization: Bearer <KEY>`，填入腾讯云 Key 即可。

## 3. 端到端流程

### 步骤 1：安装并打开 Kilo Code

VS Code 扩展市场安装 Kilo Code，点击侧边栏图标打开面板。

### 步骤 2：选择 Provider 并填写

1. 打开 Kilo Code 设置（齿轮图标）。
2. **API 提供商** 下拉选择 **OpenAI 兼容**。
3. **基础 URL** 填：`https://tokenhub.tencentmaas.com/v1`
4. **API 密钥** 填：`HY3_API_KEY`。
5. **模型** 填：`hy3`（也可从下拉中选，若网关自动发现模型）。
6. 保存。

> 截图位置：`./screenshots/kilocode-settings.png`（展示 API 提供商=OpenAI 兼容、基础 URL、API 密钥、模型 四处填写）
> ![Kilo Code 设置](./screenshots/kilocode-settings.png)

### 步骤 3：第一次对话

在 Kilo Code 输入框发送：

```
用一句话介绍你自己
```

返回 Hy3 回复即接入成功。

### 步骤 4：跑通一个真实任务

让它直接改文件：

```
在当前工作区新建 hello.py，打印「Hello, Hy3!」，并运行它
```

Kilo Code 会调用 Hy3 生成文件、执行，并在终端/输出区展示结果。

> 截图位置：`./screenshots/kilocode-demo.png`（展示 Kilo Code 调用 Hy3 创建并运行文件的过程）
> ![Kilo Code 跑通任务](./screenshots/kilocode-demo.png)

## 4. 常见注意事项

- **提供商必须选「OpenAI 兼容」**：选错成 OpenAI 官方会走 OpenAI 域名，导致 401。
- **基础 URL 格式**：Kilo Code 同时支持「标准根地址」与「完整端点地址」；TokenHub 已含完整路径，按网关控制台给的地址填写，不要额外追加 `/chat/completions`。
- **模型 ID 区分大小写**：填 `hy3`，与控制台一致；若返回 404 先核对模型 ID。
- **Roo Code / Cline 同理**：这两个插件配置几乎一致，Provider 选 `OpenAI Compatible` 后填相同项即可。
