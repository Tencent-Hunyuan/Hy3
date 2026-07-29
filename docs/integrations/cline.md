# Cline 接入 Hy3

**验证基线**：VS Code Marketplace `4.0.12`，2026-07-29。
**协议**：OpenAI-compatible Chat Completions。
**状态**：配置路径已核对；真实 Hy3 对话和截图待 API Key。

## 安装

在 VS Code 扩展商店搜索 **Cline**，确认发布者和扩展标识后安装。也可执行：

```bash
code --install-extension saoudrizwan.claude-dev
code --list-extensions --show-versions | grep -i cline
```

扩展升级后，先确认 `OpenAI Compatible` 配置页仍包含 Base URL、API Key 和 Model ID。

## 配置

打开 Cline 设置，依次填写：

| 字段 | 值 |
|---|---|
| API Provider | `OpenAI Compatible` |
| Base URL | `https://tokenhub.tencentmaas.com/v1` |
| API Key | TokenHub API Key |
| Model ID | `hy3` |

API Key 只填入扩展设置，不写进工作区文件。新加坡地域替换 Base URL。
本文把该凭据统一记作 `HY3_API_KEY`，GUI 中应粘贴它的值，而不是变量名。

## 第一次对话

新建一个空白任务，关闭自动批准，输入：

```text
只读取当前项目的 README.md，不执行命令、不修改文件。
用两句话概括项目，并以 HY3_CLINE_OK 结尾。
```

验收：

- Cline 显示模型 `hy3`；
- 读取文件前出现审批；
- 没有生成 diff；
- TokenHub 端有真实请求记录。

## 跑通真实任务

在可公开的临时仓库中输入：

```text
阅读 src/stats.py 和 tests/test_stats.py。
先运行目标测试，解释失败原因；得到批准后做最小修改并复测。
不要修改测试，也不要安装新依赖。
最后列出证据、改动和风险。
```

首次演示逐项批准文件读取、终端命令和写入。测试通过后在 VS Code Source Control 中
检查 diff，不让 Agent 自动推送远程。

## 常见问题

| 现象 | 处理 |
|---|---|
| Provider 下没有自定义字段 | 确认选择的是 `OpenAI Compatible`，不是 `OpenAI` |
| 401 | 重新粘贴 Key，检查是否包含空格；不要把 `Bearer ` 前缀一并填入 |
| 404 | Base URL 保留一个 `/v1`；Model ID 使用 `hy3` |
| 能聊天但不能用工具 | 更新 Cline；检查流式 tool call 是否被代理截断 |
| 重复请求或费用异常 | 关闭自动批准，缩小上下文，避免让失败命令无限重试 |
| 读取了不应上传的文件 | 用工作区忽略规则排除 `.env`、私有数据与大文件 |

## 证据采集

建议保留三张脱敏截图：

1. OpenAI Compatible 配置页：Base URL 和 `hy3` 可见，Key 完全遮挡；
2. Cline 请求读取文件和运行测试的审批卡；
3. 修改 diff 与测试通过结果。

截图尚未完成前，本指南只代表字段级兼容性核对，不代表在线实测通过。

## 官方资料

- [Cline：OpenAI Compatible 配置](https://docs.cline.bot/provider-config/openai-compatible)
- [TokenHub OpenAI 兼容接口](https://cloud.tencent.com/document/product/1823/130078)
