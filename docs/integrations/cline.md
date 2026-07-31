# 在 Cline（VS Code 插件）中使用 Hy3

> 类别：VS Code 插件
> Cline（原 Claude Dev）支持「OpenAI Compatible」Provider，把 Hy3 当作底层模型后，可在编辑器内完成「读代码 → 改文件 → 跑命令」的 Agent 式编码。

## 1. 安装与版本要求

- VS Code ≥ 1.82。
- 扩展市场搜索安装 **Cline**（作者：Saoud Rizwan / Cline team）。
- 一个腾讯云混元 `HY3_API_KEY`。

## 2. 配置项

| 配置项 | 值 / 位置 |
|--------|-----------|
| 协议 | OpenAI 兼容 |
| Provider | `OpenAI Compatible` |
| Base URL | `https://tokenhub.tencentmaas.com` |
| API Key | 你的 `HY3_API_KEY` |
| Model ID | `hy3` |
| 配置入口 | Cline 侧边栏 → 齿轮（Settings）→ Provider 下拉选 `OpenAI Compatible` |

### 鉴权

Cline 在请求时携带 `Authorization: Bearer <KEY>`，填入腾讯云 Key 即可。

## 3. 端到端流程

### 步骤 1：安装并打开 Cline

VS Code 扩展市场安装 Cline，点击侧边栏机器人图标打开面板。

### 步骤 2：选择 Provider 并填写

1. 点齿轮进入 Settings。
2. Provider 下拉选择 **OpenAI Compatible**。
3. Base URL 填：`https://tokenhub.tencentmaas.com`
4. API Key 填：`HY3_API_KEY`。
5. Model ID 填：`hy3`。
6. 保存。

> 截图位置：`./screenshots/cline-settings.png`（展示 Provider=OpenAI Compatible、Base URL、Key、Model ID 四处填写）
> ![Cline 设置](./screenshots/cline-settings.png)

### 步骤 3：第一次对话

在 Cline 输入框发送：

```
用一句话介绍你自己
```

返回 Hy3 回复即接入成功。

### 步骤 4：跑通一个真实任务

让它直接改文件：

```
在当前工作区新建 hello.py，打印「Hello, Hy3!」，并运行它
```

Cline 会调用 Hy3 生成文件、执行，并在终端/输出区展示结果。

> 截图位置：`./screenshots/cline-demo.png`（展示 Cline 调用 Hy3 创建并运行文件的过程）
> ![Cline 跑通任务](./screenshots/cline-demo.png)

## 4. 常见注意事项

- **Provider 必须选「OpenAI Compatible」**：选错成 OpenAI 官方会走 OpenAI 域名，导致 401。
- **Model ID 区分大小写**：填 `hy3`，与控制台一致；若返回 404 先核对模型 ID。
- **Base URL 到 `/v1` 为止**：不要带 `/chat/completions`。
- **Roo Code 同理**：Roo Code 与 Cline 配置几乎一致，Provider 选 `OpenAI Compatible` 后填相同三项即可。
