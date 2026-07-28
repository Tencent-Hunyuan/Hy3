# Hy3 ReproScope 0.4.0 历史在线验证记录

> 本文是 2026-07-23 对 0.4.0 的历史验证快照，正文中的 52 项测试和 29 个 Python 文件只代表当次状态。
> 当前 0.5.0 的真实 Hy3 E2E 证据见 [LIVE_VALIDATION_0_5_CN.md](LIVE_VALIDATION_0_5_CN.md)。

## 1. 验证范围

本记录用于说明 `hy3-reproscope-mcp 0.4.0` 在真实腾讯云 TokenHub Hy3
接口上的本地端到端验证结果。验证使用仓库中的合成论文和合成实验数据，不包含私人论文、
真实业务数据或密钥。

本记录刻意区分三类证据：

- **Codex 当次独立验证**：在本地直接执行 0.4.0 验证工作区代码所得的结果。
- **用户声明的 CodeBuddy 验证**：用户已在 CodeBuddy 中完成手动调用，结果与项目描述基本一致；
  本轮没有重新控制 CodeBuddy，也没有独立复核客户端截图。
- **第二 MCP 客户端验证**：尚未完成。

## 2. 环境

| 项目 | 值 |
| --- | --- |
| 验证日期 | 2026-07-23 |
| 仓库 commit | `2ad09d8`，另有本轮未提交的数值边界修复和验证脚本 |
| 操作系统 | Windows |
| Python | 3.13.5 |
| 包版本 | `hy3-reproscope-mcp 0.4.0` |
| MCP Python SDK | 1.28.1 |
| API 类型 | 腾讯云 TokenHub，OpenAI-compatible Chat Completions |
| Provider | `tokenhub` |
| 模型 | `hy3` |
| 推理模式 | 使用本地环境配置；未在记录中保存完整请求 |

本地 `.env` 仅用于向验证进程注入环境变量。Server 本身仍只读取父进程或 MCP Client
传入的环境变量，不会自动读取 `.env`。验证过程中没有打印 API Key 或 Authorization
Header；`.env` 保持在 `.gitignore` 中。

## 3. 执行方式

仓库新增了显式启用的在线验证脚本：

```powershell
$env:REPROSCOPE_RUN_LIVE = "1"
python scripts/run_live_validation.py
```

脚本要求调用者提前注入 `HY3_*` 和 `REPROSCOPE_*` 环境变量。未设置
`REPROSCOPE_RUN_LIVE=1` 时会立即退出，因此默认 `pytest` 和 CI 不会访问真实 API。

验证输入：

- `examples/sample_paper.md`
- `examples/sample_results.csv`
- `examples/sample_train.log`

执行顺序：

```text
reproscope_extract_claims
  -> reproscope_compare_results
  -> reproscope_score_paper
  -> reproscope_build_evidence_graph
  -> reproscope_render_report
```

前三个 Tool 调用 Hy3。证据图和 Markdown 报告由本地确定性代码生成。

## 4. 真实 Hy3 调用结果

在线流程总耗时约 393.5 秒。共发出 3 次 TokenHub Chat Completions 请求，均返回
HTTP 200。

| Tool | 结果 | 脱敏摘要 |
| --- | --- | --- |
| `reproscope_extract_claims` | 通过 | 6 条 Claim，9 条实验设置；引用均可解析 |
| `reproscope_compare_results` | 通过 | 2 个指标映射；本地 Python 重算统计量和差值 |
| `reproscope_score_paper` | 通过 | 固定六维量表覆盖率 1.0；总分 29.0，等级 `insufficient` |
| `reproscope_build_evidence_graph` | 通过 | 29 个节点、24 条边；本地结构校验通过 |
| `reproscope_render_report` | 通过 | 生成包含来源、引用、证据图和审计轨迹的 Markdown 报告 |

### 4.1 Claim 与设置

- run ID：`claims_b87a3abae7ff`
- Claim 数量：6
- 实验设置数量：9
- source inventory：1
- citation 数量：6
- 未解析引用：0

### 4.2 指标比较

- run ID：`compare_1db946b7434e`
- source inventory：3
- metric citation 数量：6
- 未解析引用：0

确定性计算结果：

| 指标 | 状态 | 本地均值 | n | 绝对差 | 相对差 | 严重度 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `accuracy` | `computed` | 0.876 | 5 | -0.034 | -3.7363% | `material` |
| `latency_ms` | `missing_paper_value` | 14.3 | 5 | 无 | 无 | `unknown` |

`latency_ms` 在论文材料中没有可用报告值，因此没有构造相对差或严重度。

### 4.3 评分

- run ID：`score_5b082d649dcf`
- 固定量表维度：6
- rubric coverage：1.0
- overall score：29.0
- reliability band：`insufficient`
- source inventory：3

该分数表示当前合成材料对复现可靠性和实验严谨度的支持程度，不表示论文造假、
学术不端、创新性或录用价值。

### 4.4 证据图与报告

- graph run ID：`graph_c05f1f9534e5`
- graph validated：`true`
- graph source runs：3
- report run ID：`report_d60cab72bdbb`
- 报告已关联上述 evidence graph

报告包含：

- Core claims
- Metric comparisons
- Reliability assessment
- Claim-Evidence-Result Graph
- Source inventory
- Audit trail

## 5. 本地工件

以下工件位于被忽略的 `.hy3-reproscope/` 工作区，仅作为本地验证证据，不应提交：

| 工件 | 相对路径 | SHA-256 |
| --- | --- | --- |
| Claim | `claims_b87a3abae7ff/extract_claims.json` | `7534A253E2800552932EFCE1552FEA5CBF9B4FDEC50E5F2A8C1DF333697552E2` |
| Comparison | `compare_1db946b7434e/compare_results.json` | `09CB0D69FF95A3150E83A1A08E2A7BD78F43969F44F387C1813468F365D25155` |
| Score | `score_5b082d649dcf/reliability_score.json` | `BB71917AFD99AFDA27718E6290B189262B7B7B751783B937DCA989DD00BE41F0` |
| Evidence graph | `graph_c05f1f9534e5/evidence_graph.json` | `082AB79082671D1D5B49233AE2E303AAFDD73EF2532E41B9E2DE7E8EBEFB9C2A` |
| Markdown report | `report_d60cab72bdbb/reproscope_report.md` | `127EFE926014911A51C17B478F8730C91A91833B860553E90BEC3D46828BE16F` |

验证中出现的 warning code：

- `METRIC_MAPPING_UNRESOLVED`
- `METRIC_VALUES_RECALCULATED`
- `SCORE_NORMALIZED`
- `SYNTHETIC_SOURCE`

这些 warning 没有阻断流程，并在结构化结果中保留。

## 6. 确定性复验

在同一份已确认的指标映射上重复运行本地计算两次，结果完全一致：

```text
accuracy:   mean=0.876, n=5, delta=-0.034, relative=-3.7363, severity=material
latency_ms: mean=14.3,  n=5, delta=None,   relative=None,    severity=unknown
```

本轮同时增加了以下回归保护：

- CSV、JSON、JSONL 中的 `NaN`、`Infinity` 和 `-Infinity` 不参与统计；
- 结构化模型拒绝非有限浮点数；
- 论文基准值为零时不伪造相对差，严重度保持 `unknown`；
- 未匹配指标不会保留 Hy3 给出的严重度。

## 7. 自动化、打包与 stdio 结果

| 检查 | 结果 |
| --- | --- |
| `ruff check .` | 通过 |
| `ruff format --check .` | 29 个 Python 文件均已格式化 |
| `pytest` | 52 passed |
| `python -m build` | wheel 和 sdist 均构建成功 |
| 全新虚拟环境安装 wheel | 通过 |
| `pip check` | 无损坏依赖 |
| wheel 模块入口 stdio | initialize 和 5 Tool `tools/list` 通过 |
| wheel console script stdio | initialize 和 5 Tool `tools/list` 通过 |

最终构建产物为 `hy3_reproscope_mcp-0.4.0-py3-none-any.whl` 和
`hy3_reproscope_mcp-0.4.0.tar.gz`。发布时应对最终产物重新计算哈希，不把构建哈希当作源码中的固定常量。

sdist 已检查包含 `scripts/stdio_smoke.py`、`scripts/run_live_validation.py` 和本轮两份验证/
调研文档。wheel 包含模块入口和 console script 元数据。

## 8. MCP 与客户端证据状态

| 验证项 | 状态 | 证据性质 |
| --- | --- | --- |
| Server 初始化与 `tools/list` | 已由自动化 stdio 测试覆盖 | Codex 可重复执行 |
| 0.4.0 代码真实 Hy3 五工具工作流 | 通过 | Codex 当次独立验证 |
| CodeBuddy | 用户声明已通过 | 本轮未独立控制客户端 |
| Cursor/Cline/其他第二客户端 | 待完成 | 最终 Ready PR 前补充 |
| Demo GIF/视频 | 待完成 | 最终 Ready PR 前补充 |

## 9. 已知限制

- 本次成功响应没有触发一次 JSON repair，因此只能确认正常结构化路径；repair 路径仍由
  单元测试覆盖，不能写成“真实在线已触发并通过”。
- 模型实际使用的是当前账号可用的 `hy3`，不是 README 示例中的 `hy3-preview`。
- 在线结果来自合成案例，不等同于对真实论文的科学结论。
- 第二客户端和最终录屏仍未完成，因此当前证据适合首次推送和 Draft PR，不足以支持
  最终 Ready PR 验收。
