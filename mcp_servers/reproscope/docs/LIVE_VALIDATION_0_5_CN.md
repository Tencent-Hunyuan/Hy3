# Hy3 ReproScope 0.5.0 在线验证记录

> 验证日期：2026-07-27
> 验证对象：`feat/hy3-reproscope-mcp` 未提交工作树，HEAD `4005cdd`
> 证据性质：Codex 在本地使用合成输入和真实腾讯云 TokenHub Hy3 API 执行

## 1. 验证结论

`hy3-reproscope-mcp 0.5.0` 当前源码完成了以下真实五工具工作流：

```text
reproscope_extract_claims
  -> reproscope_compare_results
  -> reproscope_score_paper
  -> reproscope_build_evidence_graph
  -> reproscope_render_report
```

前三个 Tool 调用真实 Hy3，后两个 Tool 使用本地确定性代码。五个 Tool 均生成
`run_manifest.json`，最终状态均为 `completed`，状态历史均为
`created -> running -> completed`。

本次共观察到 5 次 TokenHub Chat Completions 请求，全部返回 HTTP 200。业务流程只有
3 个 Hy3 Tool，因此额外 2 次请求说明真实触发了 `complete_structured` 的单次 JSON
修复路径。五工具总耗时为 649.066 秒。

## 2. 环境与输入

| 项目 | 值 |
| --- | --- |
| 操作系统 | Windows |
| Python | 3.13.5 |
| 源码版本 | `0.5.0` |
| 验证后发行元数据 | `0.5.0`，与源码一致 |
| MCP Python SDK | 1.28.1 |
| Provider | 腾讯云 TokenHub |
| 模型 | `hy3` |
| Reasoning effort | `high` |
| Artifact Schema | 1.10 |

输入仅使用仓库内的合成材料：

- `examples/sample_paper.md`
- `examples/sample_results.csv`
- `examples/sample_train.log`

API Key 由父进程环境变量注入。验证摘要不保存 endpoint、API Key 或 Authorization
Header；自动脱敏检查结果为 `secret_present=false`、`sensitive_labels_present=false`。

## 3. Tool 结果

| Tool | Run ID | 结果 |
| --- | --- | --- |
| `reproscope_extract_claims` | `claims_bf93cd10709c` | 6 条 Claim，11 条实验设置 |
| `reproscope_compare_results` | `compare_833a6de1417e` | 2 个指标映射，4 类本地设置核对 |
| `reproscope_score_paper` | `score_163295b65ced` | 总分 36.43，band 为 `insufficient`，rubric coverage 为 0.7 |
| `reproscope_build_evidence_graph` | `graph_0d6d52568def` | 31 个节点、30 条边，`graph_validated=true` |
| `reproscope_render_report` | `report_3f73f820153f` | Markdown、报告 manifest 和运行 manifest 均已生成 |

### 3.1 确定性指标

| 指标 | 状态 | 本地均值 | n | 绝对差 | 相对差 | 严重度 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `accuracy` | `computed` | 0.876 | 5 | -0.034 | -3.7363% | `material` |
| `latency_ms` | `missing_paper_value` | 14.3 | 5 | 无 | 无 | `unknown` |

本地设置核对结果：

- `epochs=match`
- `learning_rate=match`
- `optimizer=match`
- `seed=missing_in_paper`

### 3.2 Warning

| Tool | Warning code |
| --- | --- |
| Comparison | `METRIC_MAPPING_UNRESOLVED`、`METRIC_VALUES_RECALCULATED` |
| Score | `RUBRIC_PARTIAL_COVERAGE`、`SCORE_NORMALIZED` |

这些 warning 均保留在结构化工件和最终报告中。`latency_ms` 缺少论文报告值，
因此本地代码没有伪造差值和严重度。评分仅覆盖固定量表的 70%，结果不能解释为论文
造假、创新性或录用价值结论。

## 4. 工件与完整性

以下路径位于被忽略的 `.test-tmp/live-0.5-artifacts/`，不会提交到 Git：

| 工件 | 相对路径 | SHA-256 |
| --- | --- | --- |
| Claim | `claims_bf93cd10709c/extract_claims.json` | `f3b64bb9f3c44dd5dafeb699fa2c52303a324e0ff9d4e1118e0f65141b64eb05` |
| Claim run manifest | `claims_bf93cd10709c/run_manifest.json` | `7784abce97e5d728616a08140a5d4ecfec9350328035163476ff753991fd3694` |
| Comparison | `compare_833a6de1417e/compare_results.json` | `14bcca134abd448994aab6b7b915347388991c47070c679e9e49689ab12d21ba` |
| Comparison run manifest | `compare_833a6de1417e/run_manifest.json` | `258acea340455843b309e00c4269e2a3c0698cf4699abec06f194a7d8260fc23` |
| Score | `score_163295b65ced/reliability_score.json` | `3dbc096c15c79d290f4cf5080eb348ce0fa0e4b57655d7c3df3260196031a00c` |
| Score run manifest | `score_163295b65ced/run_manifest.json` | `70db8ee4d340560148bf0191934d0255c0a3a0620f1b09d1390b9f5dba254f8c` |
| Evidence graph | `graph_0d6d52568def/evidence_graph.json` | `96461154873344e44332078a6da41b6afa75e807544f1a0ab45fca8ee9123180` |
| Graph run manifest | `graph_0d6d52568def/run_manifest.json` | `c9f384aa0ec29140078ecb29feeb28148fed83230aad04e1c14cec65116e31e0` |
| Markdown report | `report_3f73f820153f/reproscope_report.md` | `baaf35a6f46912bb264bf2e1baf0adbd01e447df1873bdad5e8b3b6b0f4d14fd` |
| Report manifest | `report_3f73f820153f/report_manifest.json` | `b90548c25f3fc64d687aad2a00f5919efc3201b17e10ae4a9432f9d601025f48` |
| Report run manifest | `report_3f73f820153f/run_manifest.json` | `99acdec34bdbeeb98595aa3169df05f1b0f64a68515434e42a9c0abc4693f981` |

验证后重新读取全部 JSON 工件、重算文件 SHA-256 和 payload hash，并核对 manifest
引用。结果为 5 份运行清单和 6 个被引用业务工件全部通过。

## 5. 验证脚本修复

业务工作流完成后，初版脱敏摘要器曾因把 `artifact_type=json` 误当作缺少
`run_manifest` 而退出。工件本身未失败，五份 manifest 均已写入并处于
`completed`。随后完成以下修复：

- 按规范路径 `<run_id>/run_manifest.json` 读取运行清单，不再把通用文件类型当作语义类型；
- 增加 `--summarize-existing`，可以从已完成工作区恢复摘要而不重复调用 API；
- 增加源码版本和发行元数据一致性检查；
- 修正本地 editable-install 元数据从 0.4.0 滞后到 0.5.0 的问题；
- 摘要同时记录业务工件和运行 manifest 的 file hash、payload hash 与 Schema。

该问题只影响验证摘要生成，不影响 MCP Tool 结果、工件内容或运行生命周期。

修复后重新执行本地质量门禁：Ruff lint 和 format check 通过，130 项测试通过，
离线评测套件 2/2 案例与 45/45 检查通过，wheel 和 sdist 构建成功。

## 6. 当前验收边界

本记录可以证明：

- 当前 0.5.0 源码能够调用真实 TokenHub Hy3 完成五工具链；
- 正常结构化路径和一次性 JSON repair 路径均有真实在线证据；
- 确定性指标、设置核对、评分归一化、证据图、报告和运行生命周期均成功；
- 生成工件可通过文件哈希、payload hash 和 lineage 复核。

本记录不能替代：

- CodeBuddy 的最终持久化截图或录屏证据；
- 最终 Demo GIF 或视频；
- 真实论文、复杂 PDF 和领域数据的模型质量评测；
- GitHub Actions 远端运行证据。

Visual Studio Code 第二客户端验证已于 2026-07-28 完成，详见
[CLIENT_VALIDATION_CN.md](CLIENT_VALIDATION_CN.md)。

0.4.0 的历史记录保留在 [LIVE_VALIDATION_CN.md](LIVE_VALIDATION_CN.md)。
