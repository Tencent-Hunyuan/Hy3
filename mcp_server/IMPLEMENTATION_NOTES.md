# 实现说明

## 模块边界

- `hy3_mcp.config`：环境变量加载和校验。
- `hy3_mcp.client`：Hy3 HTTP 调用及错误归一化。
- `hy3_mcp.content`：有界、安全的本地文本、目录、CSV/JSON 读取与检索。
- `hy3_mcp.server`：MCP 工具定义。
- `hy3_mcp.cli`：可安装的 `hy3-mcp` 命令。

这种分层让协议层、数据源和模型调用彼此独立。新增客户端不需要修改 Server；
只需用对应客户端的 MCP JSON 格式启动同一个 `hy3-mcp serve` 命令。

## 设计限制

- 当前知识库检索是本地关键词检索，不是向量数据库。
- CSV/JSON 工具读取有界样本，不替代 pandas 或统计数据库。
- Server 只读本地文件，不写入、移动或删除用户数据。
- `stdio` 模式面向单用户本地客户端，不提供公网多租户服务。

## 扩展建议

后续可以把额外数据源实现为独立模块，例如搜索 API、SQLite 或向量数据库，
并继续通过 `hy3_mcp.server` 注册工具。不要将客户端专用逻辑放进推理客户端，
也不要把 API Key 写入示例配置。
