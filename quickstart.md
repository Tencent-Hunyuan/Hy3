# Hy3 API 快速入门指南（基于 DeepSeek API 模拟开发）

欢迎使用 Hy3 API 快速入门指南。

本指南的目标是：**帮助您在 5 分钟内跑通第一次 API 调用，在 30 分钟内掌握 Hy3 API 的主要使用场景**。

---

## ⚠️ 重要说明：我们使用 DeepSeek API 来代替 Hy3

> **为什么可以使用 DeepSeek API 来代替？**
> 
> Hy3 和 DeepSeek 都**完整兼容 OpenAI 的 Chat Completion API 标准**。这意味着：
> - 请求格式（`messages`、`temperature`、`tools` 等）完全一致
> - 响应格式（`choices[0].message.content`、`usage.total_tokens` 等）完全一致
> - 您可以**使用完全相同的 Python 代码或 curl 命令**来调用两者
> 
> **唯一的区别是以下三个配置项**：
> 
> | 配置项 | DeepSeek（本指南使用） | Hy3（目标环境） |
> | :--- | :--- | :--- |
> | `BASE_URL` | `https://api.deepseek.com/v1` | `http://localhost:8000/v1`（或您的部署地址） |
> | `API_KEY` | `sk-xxxxx`（您的 DeepSeek Key） | `EMPTY`（本地部署无需真实密钥） |
> | `MODEL_NAME` | `deepseek-chat` | `hy3` |
> 
> **在您读完本指南并跑通所有示例后，只需要修改上面的三个配置项，您的代码就能无缝切换到 Hy3。**

---

## 1. 基础信息

| 配置项 | 说明 | 本指南使用 |
| :--- | :--- | :--- |
| **Base URL** | API 服务的根地址，包含版本号 `/v1` | `https://api.deepseek.com/v1` |
| **API Key** | 身份验证凭证 | 您自己申请的 DeepSeek Key |
| **Model 名称** | 指定使用哪个模型 | `deepseek-chat` |
| **速率限制** | 每分钟请求数 (RPM) / 每分钟 Token 数 (TPM) | DeepSeek 免费版约 50 RPM / 10,000 TPM |

---

## 2. 准备工作（5 分钟）

### 2.1 获取 DeepSeek API Key

1. 访问 [DeepSeek 平台](https://platform.deepseek.com/) 注册或登录。
2. 进入「API Keys」页面，点击「创建 API Key」。
3. 复制生成的 `sk-xxxxx` 格式的密钥，**妥善保存**（只显示一次）。

### 2.2 安装依赖（Python 环境）

确保您的电脑已安装 Python 3.8 以上版本，然后安装以下库：

```bash
pip install openai python-dotenv