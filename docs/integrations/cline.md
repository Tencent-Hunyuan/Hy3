# 在 Cline 中使用 Hy3

Cline 是 VS Code 中常用的 Agent 编程扩展，适合用 Hy3 完成代码生成、文件修改、命令执行和调试。

## 准备工作

1. 安装 VS Code。
2. 在扩展市场安装 Cline。
3. 准备腾讯云 TokenHub API Key。

## 配置

打开 Cline 设置页，选择 OpenAI Compatible 或自定义 OpenAI 兼容提供商，然后填写：

```text
Base URL: https://tokenhub.tencentmaas.com/v1
Model ID: hy3
API Key: <TOKENHUB_API_KEY>
```

首次试用可以新建一个空白测试文件夹，避免误改正式项目。

## 第一次对话

在 Cline 对话框输入：

```text
请解释当前工作区的文件结构，并告诉我下一步应该先读哪个文件。
```

如果 Hy3 返回了项目结构和阅读顺序，说明模型配置成功。

## 任务验证

输入：

```text
请创建一个极简 HTML 页面，包含一个输入框、一个按钮和一个结果区域。点击按钮后，把输入内容转成待办事项卡片。
```

验收标准：

- Cline 能创建或修改文件。
- 结果页面能在浏览器打开。
- 对话记录中能看到 Hy3 对实现步骤的解释。

## 截图/GIF

- `assets/cline-provider.png`：OpenAI Compatible 配置，Key 打码。
- `assets/cline-first-chat.gif`：Hy3 分析工作区。
- `assets/cline-demo.gif`：Hy3 创建页面并展示运行效果。

## 常见问题

- 如果 Cline 找不到模型，确认模型 ID 填 `hy3`。
- 如果请求超时，可缩短上下文或减少一次性读取文件数量。
- 如果命令执行需要批准，按 Cline 的安全提示逐项确认。
