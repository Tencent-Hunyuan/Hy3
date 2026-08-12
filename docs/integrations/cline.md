# Cline 接入 Hy3

## 工具简介

[Cline](https://github.com/cline/cline) 是 VS Code 中的 AI 编码 Agent 插件，能读文件、执行命令、调用工具。它原生支持「OpenAI Compatible」提供方，可直接接 Hy3 做代码生成与编辑。

## 适用场景

- 在 VS Code 里用 Hy3 做编码、重构、Bug 修复
- 利用 Hy3 的工具调用能力让 Cline 自主完成多步开发任务

## 前置条件

- VS Code + 已安装的 Cline 扩展
- Hy3 端点（推荐 SiliconFlow：`https://api.siliconflow.com/v1`，Model `tencent/Hy3`，以及 API Key）

## 配置步骤

### 1. 打开 API 设置

打开 Cline 面板 → 点击齿轮（设置）→ **API Provider** 下拉选择 **OpenAI Compatible**。

### 2. 填写端点

- **Base URL**：`https://api.siliconflow.com/v1`
- **API Key**：你的 Hy3 Key
- **Model ID**：`tencent/Hy3`

### 3. 保存并验证

点击保存，发送「帮我写一个快速排序」测试代码生成。

## 配置参数表

| 字段 | 值 |
| --- | --- |
| API Provider | OpenAI Compatible |
| Base URL | `https://api.siliconflow.com/v1` |
| API Key | 你的 Hy3 Key |
| Model ID | `tencent/Hy3` |

## 验证对话

```
你：用 Python 写一个二分查找函数。
Hy3（Cline）：生成代码并在编辑器中写入文件……
```

## 配置示意图

![Cline 配置示意](./assets/cline.svg)

## 提示

- Cline 走 OpenAI function calling，Hy3 支持 `hy_v3` 工具解析，可正常完成多步编码任务。
- 复杂任务（如整仓库重构）建议配合 `reasoning_effort: high` 使用。
