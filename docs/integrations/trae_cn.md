<p align="left">
   <a href="trae.md">English</a>&nbsp;｜&nbsp;中文
</p>

# 在 Trae 中使用 Hy3

本文介绍如何在 Trae 中通过 OpenAI Chat Completions 兼容接口接入 Hy3。具体界面和配置项可能随 Trae 版本更新，请以 [Trae 官方文档](https://www.trae.ai/docs)和[相关社区说明](https://forum.trae.cn/t/topic/11480)为准。

## 1. 安装 Trae

请从 [Trae 官方下载页面](https://www.trae.ai/download)下载并安装适合当前操作系统的版本。

## 2. 添加自定义模型

Trae 提供两种进入模型配置页面的方式：

### 方式一：通过设置进入

依次打开：**设置 → 模型 → 添加模型**。

![Trae 设置中的模型配置入口](assets/01_tare_first.png)

### 方式二：通过对话框进入

在对话框的模型列表中选择**添加模型**。

![Trae 对话框中的模型配置入口](assets/02_trae_second.png)

## 3. 配置 Hy3

在“添加自定义模型”页面选择**自定义配置**，并填写以下信息：

| 配置项 | 广州地域 | 新加坡地域 |
| --- | --- | --- |
| API 格式 | OpenAI Chat Completions | OpenAI Chat Completions |
| 请求地址 | `https://tokenhub.tencentmaas.com/v1` | `https://tokenhub-intl.tencentmaas.com/v1` |
| 模型 ID | `hy3` | `hy3` |
| API Key | 广州地域的 Hy3 API Key | 新加坡地域的 Hy3 API Key |

请确保 API Key 与请求地址属于同一地域，否则可能出现鉴权失败或请求无法访问的情况。

![Trae Hy3 自定义模型配置](assets/03_trae_third.png)

API Key 可前往[腾讯云 TokenHub API Key 管理页面](https://console.cloud.tencent.com/tokenhub/apikey)创建。真实 API Key 不要提交到代码仓库，也不要出现在截图或公开日志中。

## 4. 验证连接

保存配置后，在 Trae 中选择 `hy3` 模型并发送一条简单消息：

```text
你好，请用一句话介绍你自己，并说明当前使用的模型。
```

如果能够正常返回结果，说明 Trae 已成功通过 TokenHub 调用 Hy3。随后可以在一个实际项目中尝试代码分析、功能实现或测试编写任务。

## 5. Demo 展示

完整的端到端 Demo（包括实际调用截图、提示词、项目源码和测试文件）请参见：

- [Hy3 Agent Configs：Trae Demo](https://github.com/luyb177/hy3-agent-configs/tree/main/trae)

该 Demo 使用 Trae + Hy3 创建一个文本文件统计工具，并完成项目文档补充、测试编写、代码审查和运行验证。

## 6. 常见问题

### 请求地址错误

确认使用的是 OpenAI Chat Completions 格式，并且请求地址以 `/v1` 结尾。广州和新加坡地域的地址不能混用。

### API Key 无效

确认 API Key 完整、未过期，并且与所选地域的请求地址匹配。

## 7. 参考链接

- [Trae 官方下载页面](https://www.trae.ai/download)
- [Trae 官方文档](https://www.trae.ai/docs)
- [Trae 社区接入说明](https://forum.trae.cn/t/topic/11480)
- [腾讯云 TokenHub API Key 管理页面](https://console.cloud.tencent.com/tokenhub/apikey)
