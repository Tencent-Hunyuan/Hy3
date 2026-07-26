<p align="left">
   <a href="README.md">English</a>&nbsp;｜&nbsp;中文
</p>

# Hy3 集成指南

本目录介绍如何在常用的 AI Agent、CLI 工具、AI IDE 和工作助手中配置并使用 Hy3。

每篇指南都从终端用户视角出发，尽量完整覆盖以下流程：安装或打开工具、配置 Hy3、完成第一次对话，以及使用 Hy3 跑通一个真实任务。英文版本与中文版本并存，表格中的“中文”和“English”链接分别指向对应文档。

## 工具指南

| 工具                 | 类型      | 中文文档                           | English                          |
|--------------------|---------|--------------------------------|----------------------------------|
| GitHub Copilot CLI | AI 编程工具 | [中文](github_copilot_cli_cn.md) | [English](github_copilot_cli.md) |
| CodeBuddy Code     | AI 编程工具 | [中文](codebuddy_code_cn.md)     | [English](codebuddy_code.md)     |
| WorkBuddy          | AI 工作助手 | [中文](workbuddy_cn.md)          | [English](workbuddy.md)          |
| Kilo Code CLI      | AI 编程工具 | [中文](kilo_code_cli.md)         | [English](kilo_code_cli_en.md)   |
| Oh My Pi           | AI 编程工具 | [中文](omp_cn.md)                | [English](omp.md)                |
| Pi                 | AI 编程工具 | [中文](pi_cn.md)                 | [English](pi.md)                 |
| Crush              | AI 编程工具 | [中文](crush_cn.md)              | [English](crush.md)              |
| Trae               | AI IDE  | [中文](trae_cn.md)               | [English](trae.md)               |
| Aider              | AI 编程工具 | [中文](aider_cn.md)              | [English](aider.md)              |

## 使用说明

接入前，请先准备：

- 对应工具的安装环境和可用版本；
- 能够访问腾讯云 TokenHub API 的网络环境；
- 与服务地域匹配的 Hy3 API Key。

不同工具对 Provider、模型 ID、API 地址和 Token 参数的命名可能不同。例如，模型可能写成 `hy3`、`openai/hy3` 或 `TencentTokenHub/hy3`。请以对应工具的集成文档为准，不要直接复制其他工具的配置格式。

当前示例主要使用以下 TokenHub 地址：

- 广州地域：`https://tokenhub.tencentmaas.com/v1`
- 新加坡地域：`https://tokenhub-intl.tencentmaas.com/v1`

API Key 和请求地址必须属于同一地域，并且真实 API Key 不应写入源码、截图、日志或提交到代码仓库。

## 每篇指南应包含的内容

- 工具简介、适用场景和安装方式；
- 工具版本、操作系统和必要的前置条件；
- Base URL、API Key、模型名、Provider 和协议等配置项；
- 第一次对话的完整操作流程；
- 一个可复现的真实任务示例；
- 截图、GIF 或视频，展示配置和运行结果；
- 常见配置问题、报错及解决方法；
- Hy3 快速开始文档和官方工具文档链接。

## Demo 与小作品

每个工具的完整调用示例、提示词、截图和项目文件位于配套仓库 [hy3-agent-configs](https://github.com/luyb177/hy3-agent-configs) 中。

Issue #2 还要求基于上述工具之一制作一个完整的小作品。当前综合展示项目位于该仓库的 [`showcase/`](https://github.com/luyb177/hy3-agent-configs/tree/main/showcase) 目录，使用 Oh My Pi + Hy3 构建了一个用于展示各类 Agent 配置与 Demo 的前端网站。

相关链接：

- [Hy3 Issue #2](https://github.com/Tencent-Hunyuan/Hy3/issues/2)
- [Hy3 Agent Configs](https://github.com/luyb177/hy3-agent-configs)
- [Hy3 集成 Demo 展示站](https://github.com/luyb177/hy3-agent-configs/tree/main/showcase)
