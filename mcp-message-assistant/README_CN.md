# Hy3 邮件与消息处理 MCP Server

[English](./README.md)

这是一个本地运行的 MCP Server。它读取用户主动提供的邮件或消息文件，使用 Hy3 完成优先级判断、行动项提取、回复草稿和收件箱摘要。

它不会发送、删除或修改任何消息。

## 提供的工具

| 工具 | 功能 |
| --- | --- |
| `load_messages` | 读取 `.eml`、`.json`、`.jsonl`、`.txt` 和 `.md` 文件，并统一为消息列表。 |
| `triage_messages_with_hy3` | 判断消息类别、优先级、是否需要回复和明确截止时间。 |
| `extract_action_items_with_hy3` | 提取任务、负责人、截止时间、等待状态和未解决问题。 |
| `draft_replies_with_hy3` | 生成回复草稿，并标出必须由用户确认的细节。 |
| `generate_inbox_digest_with_hy3` | 生成按照紧急程度和下一步行动组织的摘要。 |

## 安装

在当前目录运行：

```bash
./scripts/install.sh
```

安装后启动命令位于：

```text
.venv/bin/hy3-message-assistant-mcp
```

## 必要配置

`HY3_API_KEY` 必须通过环境变量或 MCP 客户端配置传入。使用不需要鉴权的本地 Hy3 服务时，可以设为 `EMPTY`。

```bash
export HY3_API_BASE=http://127.0.0.1:8000/v1
export HY3_API_KEY=EMPTY
export HY3_MODEL=hy3
export MESSAGE_ASSISTANT_ALLOWED_ROOTS=/absolute/path/to/message-data
```

其他可选变量见 [`.env.example`](./.env.example)。

## Cursor 配置

将 [`configs/cursor.project.mcp.json`](./configs/cursor.project.mcp.json) 的内容放到项目的 `.cursor/mcp.json`，替换其中的绝对路径和本地凭据。

可直接在 Cursor Agent 中输入：

```text
直接使用 hy3-message-assistant.load_messages 读取
/absolute/path/to/mcp-message-assistant/examples/sample_messages.json，
然后把返回结果交给 triage_messages_with_hy3。
不要运行终端，不要另写脚本。
```

## CodeBuddy 配置

将 [`configs/codebuddy.project.mcp.json`](./configs/codebuddy.project.mcp.json) 复制到项目根目录的 `.mcp.json`。该配置通过环境变量引用凭据，不保存真实密钥。

项目级命令示例：

```bash
codebuddy mcp add-json --scope project hy3-message-assistant \
  '{"type":"stdio","command":"./mcp-message-assistant/.venv/bin/hy3-message-assistant-mcp","args":[],"env":{"HY3_API_BASE":"http://127.0.0.1:8000/v1","HY3_API_KEY":"EMPTY","HY3_MODEL":"hy3","MESSAGE_ASSISTANT_ALLOWED_ROOTS":"."}}'
```

## 测试与演示

```bash
.venv/bin/python -m unittest discover -s tests -v
HY3_DRY_RUN=1 .venv/bin/python examples/demo_workflow.py
.venv/bin/python examples/protocol_smoke_test.py
```

样例数据位于：

- `examples/sample_messages.json`
- `examples/sample_email.eml`

## 隐私与限制

- 消息内容会发送到用户配置的 Hy3 服务，请只使用可信服务处理私人数据。
- Server 只能读取 `MESSAGE_ASSISTANT_ALLOWED_ROOTS` 指定的目录。
- 当前不连接真实邮箱或聊天平台，也不会发送消息。
- 附件暂不解析，复杂 HTML 邮件会转为纯文本。
- 大段正文会按照配置限制截断。

## 常见问题

- 路径无法读取：检查 `MESSAGE_ASSISTANT_ALLOWED_ROOTS`。
- 提示缺少凭据：设置 `HY3_API_KEY`。
- 接口返回 502：检查 Hy3 服务和 `HY3_API_BASE`。
- 没有可用 Hy3 服务：设置 `HY3_DRY_RUN=1` 验证完整 MCP 调用链。

## 许可证

Apache 2.0，参见仓库根目录许可证。
