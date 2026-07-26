# Hy3 误解诊断学习助手 MCP

一个本地 `stdio` MCP Server，用来判断学习者究竟哪里理解错了。

它先从学习者自己的课程资料中检索权威片段，再调用 Hy3 对照这些证据
分析学习者的复述，输出：

- 已正确理解的内容；
- 遗漏的关键点；
- 可能存在的具体误解；
- 经服务端校验的资料出处；
- 只针对薄弱点生成的复习问题。

> 检索是基础设施，误解诊断闭环才是产品。

本项目面向
[Tencent-Hunyuan/Hy3 issue #3](https://github.com/Tencent-Hunyuan/Hy3/issues/3)，
目标分支为 `rhinobird2026`。

**当前证据边界：** 本地 lint/format、75 项测试（含真实 stdio，Python 3.12
与 3.14）、打包、隔离 wheel CLI、固定完整 SHA 的 Git 子目录 CLI 安装，以及
经 SHA 核验的 stdio 工具列表/本地 browse 会话均已通过；
[Draft PR #158](https://github.com/Tencent-Hunyuan/Hy3/pull/158) 已创建。
真实 TokenHub、CodeBuddy、Cursor 和演示媒体仍未完成。Python 3.10 是声明的
最低版本，但本沙箱未能下载对应运行时，因此没有单独实测。

## 核心学习流程

```text
导入资料
  -> 基于证据解释概念
  -> 学习者用自己的话复述
  -> 诊断正确点、遗漏和误解
  -> 针对薄弱点生成问题
  -> 再次回答并复查
```

本项目不会把 PDF 解析、SQLite、FTS5/BM25、分类管理或 MCP 兼容性包装成
Hy3 的能力。这些由本地 Server 实现；Hy3 负责证据综合、教学解释、复述
诊断和问题生成。

## MCP tools

| Tool | 是否调用 Hy3 | 功能 |
|---|---:|---|
| `hy3_tutor_import_materials` | 否 | 将可提取文字的 PDF、Markdown 或 TXT 导入指定课程，并附加人工标签；相同内容只保留一条记录，重新导入会更新其权威课程、标签、标题和路径。 |
| `hy3_tutor_browse_materials` | 否 | 按关键词、课程和标签浏览或检索资料；没有 API Key 也可使用。 |
| `hy3_tutor_explain` | 是 | 检索证据并生成适合指定学习水平的解释；模型只能引用服务端提供的 source ID。 |
| `hy3_tutor_diagnose` | 是 | 将学习者的自由文本复述与资料证据对照，返回正确点、遗漏、可能误解和下一步建议。 |
| `hy3_tutor_review_questions` | 是 | 根据指定或已诊断的薄弱点，生成有资料依据的形成性复习问题。 |

Hy3 tool 正常只发起一次模型请求；如果模型返回的 JSON 无法通过 Pydantic
校验，最多进行一次修复重试。

## 支持的资料

- 含文本层的 PDF；
- Markdown（`.md`、`.markdown`）；
- UTF-8 纯文本（`.txt`）。

首版不支持扫描 PDF OCR。PDF 只承诺页级引用；Markdown 使用标题与行号；
TXT 使用行号。复杂多栏、表格和公式的抽取可能失败。

## 环境要求

- Python 3.10 或更高版本；
- 推荐安装 [`uv`](https://docs.astral.sh/uv/)，也可使用 `pipx`；
- 使用 Hy3 tool 时，需要兼容 OpenAI API 的 Hy3 凭据；
- 明确配置允许读取的本地资料目录。

资料导入和本地检索不要求 `HY3_API_KEY`。

请使用当前服务条款明确允许程序化应用调用的 API 凭据。不要默认个人订阅或
Token Plan Key 一定允许自定义后端；应以腾讯当前条款或活动主办方答复为准。
默认连接 TokenHub，也支持配置自部署的 OpenAI-compatible Hy3 endpoint。

## 安装

安装 `uv` 后，从固定 Git commit 单命令运行：

```powershell
uvx --from "git+https://github.com/QianMo0729/Hy3.git@f7b78fcd1223e7cdcc49c18f0fcb88cb1966bad3#subdirectory=mcp_servers/misconception_tutor" hy3-misconception-tutor
```

上述固定 commit 命令已经完成 CLI 启动验证。如果 GUI 客户端找不到 `uvx`，
Windows 可运行 `where.exe uvx`，再把返回的绝对路径写入客户端配置。如果人为
设置了很长的 `UV_CACHE_DIR` 并触发 Windows 传统路径长度限制，可改用较短的
绝对缓存路径重试。

开发分支推送后的备用安装：

```powershell
git clone --branch codex/hy3-misconception-tutor-mcp https://github.com/QianMo0729/Hy3.git
cd Hy3
uv tool install .\mcp_servers\misconception_tutor
hy3-misconception-tutor
```

正常启动后，Server 会安静等待 MCP `stdio` 消息，不会打开网页或显示交互式
提示符。

本地开发：

```powershell
cd mcp_servers\misconception_tutor
uv sync --extra test
Copy-Item .env.example .env
# 编辑 .env，填入本机绝对路径；需要调用 Hy3 时再填真实 API Key。
uv run hy3-misconception-tutor --version
uv run --env-file .env hy3-misconception-tutor --check-config
uv run pytest
```

Server 不会自动加载 `.env`。本地开发时可把 `.env.example` 复制为不纳入 Git 的
`.env`，但必须显式使用 `uv run --env-file .env ...`。MCP 客户端也必须通过自身
的本地配置或启动进程环境传入同样的变量。

## 环境变量

| 变量 | 是否必需 | 默认值 | 说明 |
|---|---:|---|---|
| `HY3_API_KEY` | Hy3 tool 必需 | 无 | API Key，只从环境读取。 |
| `HY3_BASE_URL` | 否 | `https://tokenhub.tencentmaas.com/v1` | OpenAI-compatible API 地址。 |
| `HY3_MODEL` | 否 | `hy3` | 模型 ID。 |
| `HY3_ALLOWED_ROOTS` | 导入必需 | 无 | 资料白名单绝对路径；Windows 用 `;`、macOS/Linux 用 `:` 分隔多个目录。 |
| `HY3_STUDY_DATA_DIR` | 否 | 系统用户数据目录 | SQLite 存储绝对路径，不依赖 MCP 客户端的工作目录。 |
| `HY3_REQUEST_TIMEOUT_SECONDS` | 否 | `120` | 单次请求超时，范围 5–600 秒。 |
| `HY3_REASONING_EFFORT` | 否 | `low` | 只接受 `low` 或 `high`。 |
| `HY3_MAX_EVIDENCE_CHARS` | 否 | `48000` | 单次模型请求的证据字符上限。 |
| `HY3_MAX_OUTPUT_TOKENS` | 否 | `16000` | 模型思考加输出的 token 上限，范围 256–128000。 |

Windows 示例：

```powershell
$env:HY3_ALLOWED_ROOTS = "C:\Study\CourseA;D:\Books"
$env:HY3_API_KEY = "<仅在本机设置，不要提交>"
uv run hy3-misconception-tutor --check-config
```

`--check-config` 打印 API Key 脱敏摘要，不会显示 Key。显式配置的资料根目录和数据
目录必须是绝对路径；未展开的 `${VAR}`、`%VAR%` 和 `REPLACE_WITH_...` 示例值
会在访问文件或网络前被拒绝。

## CodeBuddy 项目级配置

CodeBuddy 的项目配置文件位于仓库根目录 `.mcp.json`。示例：
[`configs/codebuddy.mcp.example.json`](configs/codebuddy.mcp.example.json)。
示例使用 CodeBuddy 的 `${VAR}` 环境插值。如果变量未设置，CodeBuddy 会保留
`${VAR}` 原文并报告诊断警告；本 Server 会拒绝该未展开值，不会把它误当作 Key
或路径。启动 CodeBuddy 前必须设置 `HY3_API_KEY` 和绝对路径形式的
`HY3_ALLOWED_ROOTS`。

下面的项目级 CLI 命令只注册启动命令，必要环境变量仍需在本机另行提供：

```powershell
codebuddy mcp add --scope project hy3-misconception-tutor -- uvx --from "git+https://github.com/QianMo0729/Hy3.git@f7b78fcd1223e7cdcc49c18f0fcb88cb1966bad3#subdirectory=mcp_servers/misconception_tutor" hy3-misconception-tutor
```

首次连接时需要在 CodeBuddy 中批准该 Server。下面是计划使用的 demo prompt，
尚未在真实 CodeBuddy 中验证：

```text
把 C:\Study\Hy3\README_CN.md 导入课程“Hy3 自学”，标签为“Hy3”和“推理”。
然后依据资料解释保留式思考。我会用自己的话复述，请只诊断我遗漏或理解错误的
地方，并显示资料出处。
```

录屏必须展示至少一次完整的 Hy3-backed tool 调用，仅显示绿色连接状态或 tool
列表不算验证完成。

## Cursor 项目级配置

把 [`configs/cursor.mcp.example.json`](configs/cursor.mcp.example.json)
复制为本地 `.cursor/mcp.json`，替换其中字面量 `REPLACE_WITH_...`，并且不要
提交填入真实值后的文件。示例刻意不依赖 `${env:VAR}` 插值；保留示例占位符会
触发清晰的配置错误。建议先在普通终端运行一次 `uvx` 命令以预热缓存，降低首次
启动延迟或客户端超时风险。

计划使用、但尚未在真实 Cursor 中验证的 prompt：

```text
请在“Hy3 自学”课程上调用 hy3_tutor_diagnose。主题是上下文长度。
我的理解是：“Hy3 有 256K 上下文，所以 TokenHub 每次都能输入完整 256K token
文档，也就不需要检索。”请根据资料指出其中正确、遗漏和错误的部分，再针对错误
生成 3 道题。
```

## 隐私和引用边界

保存在本地：

- 文档元数据、切块、哈希、课程/标签和检索索引；
- 资料绝对路径，以及默认未加密的 SQLite 数据库。

发送到配置的 Hy3 endpoint：

- 学习者的问题或自由文本复述；
- 本地检索选出的、经过长度限制的精确证据片段；
- 学习水平、语言和题目参数。

不会上传整个资料库，但命中的片段和学习者的复述会离开本机。详细边界见
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)。

绝对路径不会发送给 Hy3，也不会出现在 MCP 返回值中；客户端只得到文件名、
页码/标题/行号位置和片段。模型工具返回的每一条引用，其客户端展示片段与
发给 Hy3 的限长片段完全一致。

`source_id` 是 Server 根据切块版本生成的确定性 ID：同一解析器和切块版本下
保持稳定，切块版本变化时也会变化。它不是密码或访问令牌。模型只能返回本次请求
提供过的 ID，未知 ID 会被拒绝。这能保证引用身份和位置存在，不能自动证明语义
蕴含；引用蕴含率仍需人工评测。

## 检索与重复内容语义

本地词法检索支持混合文字查询：

- 英文/拉丁文字使用 FTS5 `porter unicode61`；
- 三个字及以上 CJK 序列使用 FTS5 `trigram`；长查询会从整段采样窗口，避免
  只保留开头而丢失尾部术语；
- 恰好两个 CJK 字符使用预分词 bigram 路由；
- 中英文混合查询会同时运行适用路由，再用 reciprocal rank fusion 合并。

结果按精确 `source_id` 去重，并抑制同一文档的相邻切块以提高证据多样性。诊断
会分别检索主题和学习者复述，再轮询合并两组结果。超过单次检索长度的输入会被
切成有重叠的限长窗口，并优先覆盖开头、结尾和中段后再合并。两字路由对“推理”
“引用”等术语是必要功能，因为 trigram 无法匹配两个字。

资料库以内容哈希唯一。相同字节重新导入会更新同一记录的权威标题、路径、课程和
标签，不会为同一内容建立多个彼此独立的课程副本。

## 当前验证状态

本地确定性检查、打包和提交检查已经通过；外部服务与客户端仍明确未完成：

| 验收项 | 状态 |
|---|---|
| Ruff lint 和 format | 本地通过 |
| 单元测试与真实 stdio 协议测试 | 本地 Python 3.12 与 3.14，75 项通过 |
| 使用 `uv_build` 构建干净 sdist 和 wheel | 本地通过 |
| 隔离环境 wheel CLI `--version` | 本地通过 |
| 完整 SHA 的 Git 子目录 `uvx` 安装与 CLI `--version` | 在 `f7b78fcd1223e7cdcc49c18f0fcb88cb1966bad3` 通过 |
| 经 SHA 核验的新鲜 checkout stdio 工具列表和本地 browse | 通过；列出 5 个工具 |
| 真实 TokenHub `hy3` 调用 | 未执行；没有测试凭据 |
| CodeBuddy 完整 Hy3 tool 调用 | 未执行 |
| Cursor 完整 Hy3 tool 调用 | 未执行 |
| Demo GIF/视频 | 未录制 |
| 面向 `rhinobird2026` 的 PR | [Draft PR #158](https://github.com/Tencent-Hunyuan/Hy3/pull/158) |

预注册评测方案见 [`docs/VALIDATION.md`](docs/VALIDATION.md)。其中的阈值是
本项目验收目标，不是 Hy3 的通用性能声明。

## 与已有提交的区别

[PR #55](https://github.com/Tencent-Hunyuan/Hy3/pull/55) 已经实现了通用本地
知识库 MCP。本项目不会把资料导入、词法检索或 source ID 校验包装成新的贡献。

本项目刻意聚焦“误解诊断”：学习者必须先用自己的话解释概念，Hy3 再根据课程
证据判断正确点、遗漏和可能误解，后续问题只覆盖被识别出的薄弱点。同时计划在
官方 TokenHub `hy3`、CodeBuddy 和 Cursor 上验证；在证据完成前不会宣称已支持。

## 首版不做

- OCR、DOCX 稳定页码、向量数据库、embedding、知识图谱；
- 自动移动或权威自动分类文件；
- 分数、掌握度、间隔重复；
- 多用户或公网 HTTP 服务；
- “消除幻觉”或“教学诊断一定正确”的宣传。

诊断只作为形成性学习建议，不是正式评分或认证。Server 使用保守的中英文词法
规则拒绝常见评分和“已经掌握”类表述，但这不是完整语义安全证明，也不能构成
教学认证。首版中，相同内容也不能同时拥有多组彼此独立的课程/标签分类。

## License

Apache-2.0，与 Hy3 主仓库一致。
