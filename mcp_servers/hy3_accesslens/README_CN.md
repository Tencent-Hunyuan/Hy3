# Hy3 AccessLens MCP

[English](README.md)

Hy3 AccessLens 是一个“证据优先”的无障碍审查 MCP Server，面向本地 HTML、JSX、
TSX、Vue 与 Svelte 源文件。它把确定性静态检查与 Hy3 推理拆开，形成一个边界清晰的
闭环：

```text
扫描源码 -> Hy3 分析用户影响和优先级 -> Hy3 生成修复计划 -> 确定性比较候选版本
```

Server 全程只读：不会修改文件，不会执行被检查的代码，也不会把模型输出包装成
WCAG 合规证明。

## 为什么做这个方向

普通代码审查往往会把“可观察事实、模型猜测、修改建议”混在一起。AccessLens 将三者
分离：

- 静态发现带稳定 ID、源码行号、片段、严重度和 WCAG 条款映射；
- Hy3 只围绕已有 ID 解释影响、排序和规划，不能新增或删除静态发现；
- 修复后再由确定性工具对比原文件与候选文件；
- 目录白名单、大小限制、后缀检查、UTF-8 校验和符号链接拒绝共同限制读取范围。

## MCP Tools

| Tool | 是否需要 Hy3 | 功能 |
| --- | --- | --- |
| `accesslens_scan_file` | 否 | 运行 13 类确定性检查，返回带证据的发现。 |
| `accesslens_review_page` | 是 | 让 Hy3 对已有发现排序并解释用户影响。 |
| `accesslens_plan_fixes` | 是 | 让 Hy3 针对当前选中的 finding ID 生成只读修复计划。 |
| `accesslens_compare_files` | 否 | 对比原文件和候选文件，报告规则级变化。 |

四个工具均使用官方 MCP Python SDK，通过本地 `stdio` 提供服务。

## 环境要求

- Python 3.10+
- 两个推理工具需要本地或托管的 OpenAI 兼容 Hy3 服务
- CodeBuddy、Cursor、Codex、Cline 或其他 MCP 客户端

## 一键安装

在当前目录执行：

```powershell
# Windows PowerShell
.\scripts\install.ps1
```

```bash
# macOS / Linux
./scripts/install.sh
```

脚本会创建 `.venv` 并安装 Server。也可以直接使用 pip：

```bash
python -m pip install .
```

参考 `.env.example` 设置环境变量。真实密钥只能保存在本机环境中，不要提交到仓库。

## 配置项

| 环境变量 | 是否必需 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `ACCESSLENS_ALLOWED_ROOTS` | 实际使用时必填 | 当前目录 | 允许读取的目录；Windows 用 `;`、POSIX 用 `:` 分隔多个目录。 |
| `ACCESSLENS_MAX_FILE_BYTES` | 否 | `512000` | 单个源码文件大小上限。 |
| `ACCESSLENS_MAX_FINDINGS` | 否 | `200` | 最大返回发现数；报告会披露截断状态和总数。 |
| `ACCESSLENS_MAX_FINDING_IDS` | 否 | `50` | 单次修复计划最多接收的 ID 数。 |
| `HY3_API_KEY` | 推理工具必需 | 未设置 | Hy3 凭据；本地服务可使用 `EMPTY`。 |
| `HY3_BASE_URL` | 否 | `http://127.0.0.1:8000/v1` | OpenAI 兼容地址；非本机地址必须使用 HTTPS。 |
| `HY3_MODEL` | 否 | `hy3` | 服务端暴露的模型名。 |
| `HY3_REASONING_EFFORT` | 否 | `no_think` | 可选 `no_think`、`low`、`high`。 |
| `HY3_TIMEOUT_SECONDS` | 否 | `60` | 请求超时时间。 |
| `HY3_MAX_RESPONSE_CHARS` | 否 | `100000` | 模型响应超过该字符数时拒绝。 |

直接启动：

```bash
python -m hy3_accesslens
```

进程通过标准输入输出等待 MCP 消息，终端没有普通提示是正常现象。

### CodeBuddy 项目级配置

将 `examples/clients/codebuddy.mcp.json` 复制到前端项目根目录并命名为
`.mcp.json`，替换 Python 路径和允许目录占位符。`HY3_API_KEY` 继续从本机环境读取。
也可以显式指定配置：

```bash
codebuddy --mcp-config ./examples/clients/codebuddy.mcp.json --strict-mcp-config
codebuddy mcp list
```

批准项目级 MCP 后，可在客户端输入：

```text
请调用 accesslens_scan_file 检查 /绝对路径/before.html，按证据解释前三项问题，
不要声称已经通过 WCAG 认证。
```

### Cursor

将 `examples/clients/cursor.mcp.json` 复制为前端项目下的 `.cursor/mcp.json`，替换
占位符，并从已设置 `HY3_API_KEY` 的环境启动 Cursor。Cursor Agent 可检查连接和工具发现：

```bash
cursor-agent mcp list
cursor-agent mcp list-tools hy3-accesslens
```

### Codex

把 `examples/clients/codex.config.toml` 合并到项目 `.codex/config.toml`，或者执行：

```bash
codex mcp add hy3-accesslens --env ACCESSLENS_ALLOWED_ROOTS=/前端项目绝对路径 \
  --env HY3_API_KEY=YOUR_KEY -- python -m hy3_accesslens
```

## 可复现 Demo

仓库提供一个故意包含无障碍问题的页面和修复候选：

```bash
python scripts/stdio_smoke.py
python scripts/run_eval.py
```

`stdio_smoke.py` 会真实启动 MCP 子进程，完成 `initialize`、验证输出 schema、列出
四个工具并调用 `accesslens_scan_file`。工具同时返回 MCP `structuredContent` 和兼容
文本内容。`run_eval.py` 会扫描并比较 `examples/site/before.html` 与
`after.html`。已提交结果见 `evaluation/report.md`，真实客户端验证边界见
`docs/client-validation.md`。

## 静态检查范围

当前确定性层覆盖：

- 文档语言与标题；
- 图片替代文本、表单标签；
- 无名称按钮与链接；
- 标题层级跳跃、正数 `tabindex`；
- 重复 ID、无效 ARIA 引用；
- 被 `aria-hidden` 隐藏的可聚焦元素；
- 缺少标题的 iframe；
- 缺少静态字幕轨的视频（标记为人工复核）。

浏览器状态、CSS 可见性、键盘行为、对比度、动态 DOM 和读屏器输出仍需要人工或浏览器
测试。

## 安全边界

- 只读取白名单目录；
- 解析前拒绝符号链接、非普通文件、不支持的后缀、超大文件和无效 UTF-8；
- 不执行、不写回被检查的源码；
- 在 Hy3 提示中把源码片段明确标记为不可信数据；
- 请求发送前遮盖常见 API Key 和 Bearer Token；
- 严格校验 Hy3 JSON，失败后只重试一次，并拒绝未知 finding ID；
- 对发现数量、修复计划 ID 数和模型响应大小设置明确上限；
- 非本地 HTTP 地址直接拒绝，远程 Hy3 服务必须使用 HTTPS。

## 开发与测试

```bash
python -m pip install -e ".[dev]"
python -m ruff check .
python -m pytest
python -m build
```

测试覆盖扫描契约、框架组件处理、输出上限、路径边界、密钥遮盖、Hy3 非法响应恢复、
finding ID 完整性、按严重度比较、输出 schema，以及真实 MCP stdio 往返。

## 限制

- 模板语法采用尽力而为的静态解析，不会渲染浏览器 DOM。
- 未设置 `HY3_API_KEY` 时，两个确定性工具可用，两个 Hy3 推理工具会明确报错。
- 本工具用于辅助审查，不构成 WCAG 或任何地区法律的合规认证。
- 客户端截图或录屏只能来自真实会话；协议测试和 fixture Hy3 adapter 均会明确标注，
  不冒充在线模型实测。

## License

Apache-2.0，与 Hy3 主仓库一致。
