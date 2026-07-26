# Hy3 AI 学习助手

- **开发者**：[Johnny-Zz](https://github.com/Johnny-Zz)
- **对应 Issue**：#4
- **独立项目仓库**：https://github.com/Johnny-Zz/hy3-ai-study-assistant
- **v1.0.0 Release**：https://github.com/Johnny-Zz/hy3-ai-study-assistant/releases/tag/v1.0.0
- **演示视频**：https://github.com/Johnny-Zz/hy3-ai-study-assistant/releases/download/v1.0.0/AI.-H264.mp4

## 项目简介

Hy3 AI 学习助手是一个基于 Hy3 API 和个人 Markdown 笔记构建的命令行学习应用。用户可以配置多个 Markdown 文件或文件夹，通过 Rich CLI 完成带来源的 RAG 问答、学习计划生成、自动出题、答案批改，以及待复习问题和错题保存。

## Hy3 在项目中的作用

Hy3 通过 OpenAI-compatible API 接入，主要负责：

- 自然语言意图识别；
- 基于本地笔记上下文生成 RAG 回答；
- 生成结构化学习计划；
- 根据笔记自动生成复习题；
- 批改用户答案并生成错题解析。

笔记扫描、文件读取和关键词检索在本地完成。

## 已实现功能

- 支持同时配置多个 Markdown 文件和文件夹；
- 基于个人笔记进行带来源的 RAG 问答；
- 自然语言命令意图识别；
- 自动生成学习计划；
- 自动出题、答案批改和错题保存；
- Rich 卡片式交互 CLI；
- 两个完整端到端 Demo；
- H.264 MP4 演示视频；
- MIT License 开源；
- Python 3.13 环境下通过 116 项测试。
