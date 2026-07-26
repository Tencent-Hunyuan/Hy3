# Hy3 集成文档

本目录收录 Hy3 大模型在各主流编码工具中的接入指南。所有工具均通过腾讯云 TokenHub（OpenAI 兼容协议）接入 Hy3。

## 支持的工具

| 工具         | 类型          | 订阅要求     | 文档                     |
| :----------- | :------------ | :----------- | :----------------------- |
| Cursor       | AI 代码编辑器 | Pro 及以上   | [cursor.md](./cursor.md) |
| Cline        | VSCode 扩展   | 免费         | [cline.md](./cline.md)   |
| WorkBuddy    | AI 桌面工作台 | 账号登录     | [workbuddy.md](./workbuddy.md) |
| Claude Code  | 命令行工具    | API 额度     | [claudecode.md](./claudecode.md) |
| Kilo Code    | VSCode 扩展   | 免费         | [kilocode.md](./kilocode.md)   |

## 通用配置

所有工具接入 Hy3 的核心配置一致：

| 配置项    | 值                                    |
| :-------- | :------------------------------------ |
| Base URL  | `https://tokenhub.tencentmaas.com/v1` |
| API Key   | 你的 TokenHub API Key                 |
| 模型 ID   | `hy3`                                 |
| 协议      | OpenAI Chat Completions API           |

## 通用注意事项

- **Hy3 默认为极速响应模式，暂不支持切换思考模式**。
- API Key 从腾讯云 TokenHub 控制台获取。