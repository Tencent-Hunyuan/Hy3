# ReproScope 0.15.0 实时 Hy3 验证记录

> 记录日期：2026-07-31
> 版本：`hy3-reproscope-mcp 0.15.0`
> Artifact Schema：`1.21`
> 记录性质：当前版本的脱敏工程证据；不替代领域专家评审，也不把合成输入解释为真实科研结论。

## 1. 结论摘要

最终 0.15.0 wheel `61F776...` 已使用现有私密 TokenHub/Hy3 配置完成论文、技术迁移和 ISAC 三条真实调用链。13 个唯一 run manifest 均为 `completed`，28 个 artifact（26 JSON、2 Markdown）的 content hash 均已独立重算匹配，JSON payload hash 也全部匹配；Schema 均为 `1.21`。

完整脱敏汇总保存在本地忽略的 `.hy3-reproscope/final-wheel-live-summary.json`，SHA-256 为 `4848C29EDEBBD34666825909155924744C71995EDF78CDE22592B8382E88D628`；持久 artifact workspace 为 `.hy3-reproscope/final-wheel-live-artifacts`。较早 `07FE...` wheel 的成功记录和配额恢复前的 402 重试仅作为历史证据，不再是当前阻塞项。

- `scripts/run_live_transfer_validation.py`
- `scripts/run_live_isac_validation.py`

## 2. 论文五工具链

### 2.1 运行环境

| 字段 | 值 |
| --- | --- |
| package / distribution | `0.15.0` / `0.15.0` |
| Provider | `tokenhub` |
| Model | `hy3` |
| Schema | `1.21` |
| 端到端耗时 | `218.221 s` |
| HTTP 结果 | 真实 Hy3 调用完成；请求正文、密钥和 endpoint 私密参数不入库 |
| 输入 | `examples/sample_paper.md`、`sample_results.csv`、`sample_train.log` |
| 输入性质 | 仓库内合成演示材料，不是真实论文 benchmark |

本次实时 run 使用的 wheel SHA-256 为 `61F776DD297EFEDBB52B5D1CEB6A13CA917626E6BB6B30AB052CFA53E8524641`。
`scripts/run_live_wheel_validation.py` 从该 wheel 创建隔离环境，按 `requirements.lock --require-hashes` 安装依赖，
并在显式 1200 秒有界子进程超时下依次完成三条工作流。先前 `07FE0F...` wheel 已成功运行过同类链路；配额恢复前
`72BDA...` 和当前 wheel 的 402/401008 失败尝试保留在机器索引的 `historical_validation.retry_history` 中。

### 2.2 run 与 artifact

| Tool | Run ID | 状态 | Artifact | content hash | payload hash |
| --- | --- | --- | --- | --- | --- |
| `reproscope_extract_claims` | `claims_6788c1e408c0` | `completed` | `claims_6788c1e408c0/extract_claims.json` | `262c978f83bf7b005069fda13caa06ae779824abd86c358f00fd49669cdc245a` | `723432161bc3dc3818dae7f712f0c0b9f710aa960f61c6ac745c458311839691` |
| `reproscope_compare_results` | `compare_a93ccd1b5470` | `completed` | `compare_a93ccd1b5470/compare_results.json` | `584d120df384d4cccde32258c167bde91820f802c1076505e300f5c03f121293` | `17b80d29731675cb7c0c66470abf9ac088a8abea827cb94a9ce8af34da106535` |
| `reproscope_score_paper` | `score_779221beccad` | `completed` | `score_779221beccad/reliability_score.json` | `633963f24a012639651c83a4ecd5b7edeb8a9783fbab319088aeae06b7b68a29` | `4f99ac723f4d025e396219a730146c963d0ab7199ef5a284ac91af9817db49e3` |
| `reproscope_build_evidence_graph` | `graph_73030a8417a7` | `completed` | `graph_73030a8417a7/evidence_graph.json` | `0a7e230e12c6adbb4dd19e4f6058c5f4deaf0a132c9fca1476bf67df9bce0345` | `0a057343ebdc9119435580b0f77c12de1ef5b8f871e3c658f40c189b02d33231` |
| `reproscope_render_report` | `report_d4f1c192ac2e` | `completed` | `report_d4f1c192ac2e/reproscope_report.md` | `3b1fc103b0879778287a02e0955fad240d72558a9094ecf946b69493904cc49c` | 不适用（文本 artifact） |
| 报告 manifest | `report_d4f1c192ac2e` | `completed` | `report_d4f1c192ac2e/report_manifest.json` | `7b493867f48c866f4f3ff34ee96a7b0e9594ca11ff03dc974b4b6cd3609056ae` | `48c298dcd7c0bc141cf09a90c5a9513fac09962440e74a77840e52a02cb510f2` |

五个 manifest 的状态序列均为 `created -> running -> completed`。图验证为 `graph_validated=true`，报告 inventory 包含四个上游 artifact，且报告 manifest 自身不被列入报告正文 inventory。

### 2.3 确定性结果

- claims：4 个 core claims、10 个实验设置，Profile 为 `generic`。
- accuracy：论文值 `0.91`，5 个复现样本均值 `0.876`，stddev `0.0114`，绝对差 `-0.034`，相对差 `-3.7363%`，状态 `computed`，严重度 `material`。
- latency：复现均值 `14.3`，论文没有该指标，状态 `missing_paper_value`，严重度 `unknown`。
- 设置核对：`epochs`、`learning_rate`、`optimizer` 为 `match`；`seed` 为 `missing_in_paper`。
- score：`29.0`，band `insufficient`，rubric coverage 为 `1.0`；图包含 31 个节点、25 条边且 `graph_validated=true`。

这些数值证明的是本地确定性重算、artifact lineage 和 0.15.0 调用链；输入是合成样例，不能外推为 Hy3 在真实论文上的科学质量。

## 3. 技术迁移四工具链

| Tool / artifact | Run ID | 状态 | content hash | payload hash |
| --- | --- | --- | --- | --- |
| `extract_solution_profile` | `solution_8df6f56a3504` | `completed` | `37b1b4e8a0a09de72feffe7139d684c3017c1ac9442292e17f7752d0b2f43dc2` | `ecaf2ac787ba835833a97e66b2902c46e1eaf6965d8f3c2bffa51a114303ef27` |
| `audit_repository` | `repository_264bfe4aae66` | `completed` | `b935a1a931304be082ea49e57ba06753c46d82c3f1c64926479e91e7735eb9ce` | `11cb9196e823818af594837a860d4a61fd8f5be53598e6573f302877ce31a5a5` |
| `assess_transfer` | `transfer_e43bee4df44c` | `completed` | `c67efc4c8e00512ea6901b8e3aa1b1eaa9a1f2f8e5496f80ad3cae38c58183f8` | `6a4de48f336d4d3f04b517c7191eb273bf9c44e25824c9b2f0f4facea96cc299` |
| `build_transfer_graph` | `transfer_graph_f80a70ca2f2e` | `completed` | `fd0a772e22ac5d0ed90d27681aa8f193b5691eca208e4510cc64b1c15bc4a95e` | `32bcc41ccb62650a171c8ca315a68d4a313a2d38b501cd49e75e4a8692443698` |
| `render_transfer_report` | `transfer_report_3e7aeb9cecd6` | `completed` | `5f279fd695bea146593c9dd343156b351f60f659587ee302a64dc32147fb08d7` | 不适用（Markdown） |
| transfer report manifest | `transfer_report_3e7aeb9cecd6` | `completed` | `ddd9eb394eb190cfa88b5eec1225c2e4482cd4094a3cddb8abcc0283cffafe95` | `4354b8a07516ca2328b6b19dcfceccaf62ae2f3eee6de1fc47b7762e171c3a83` |

关键结果为 `overall_score=36.0`、`feasibility_band=high_risk`、`evidence_coverage=1.0`、`rubric_coverage=1.0`。结果保留一个高风险迁移项，未提供目标性能点预测，也未提供法律结论；transfer graph `validated=true`，包含 5 个失效条件、2 个可迁移组件、1 个高风险项和 4 个验证步骤。各 run manifest 均为 `created -> running -> completed`，Schema 均为 `1.21`。

## 4. ISAC 显式与自动激活

| 案例 | Run ID | requested / effective | activation source | 结果摘要 | artifact content hash | artifact payload hash | manifest content hash |
| --- | --- | --- | --- | --- | --- | --- | --- |
| explicit ISAC | `claims_5eefa9a33ae8` | `isac_phy / isac_phy` | `explicit_parameter` | 2 metrics、4 assumptions、12 findings、0 risk | `4322ae920714cfdcf226e093cec99fd82a13957a3a0892694b33abfaedb462f8` | `b213b1a393c8f0f01cc1ef78dde2ab0549d571413a95cffd1f1726afc09acbf5` | `6d08c3c111831d8160d26ad31af48b18baa37992fae855774ecbcdba51d9ee84` |
| auto positive ISAC | `claims_96800327c92b` | `auto / isac_phy` | `auto_detection` | 2 metrics、3 assumptions、12 findings、2 risk | `7e5255b589beddd6d1588f983c20db1bd33b1c45d8dfc8afc6d854acdcfd39e7` | `5a2aa6d051f2b718b77b1d20dac4d810b3b406e53aa722d6d05500ea8869a265` | `651f381a97ec028d26dea8e6d2dc03c12398398b67c43b533d2c1ac5dc217a66` |
| auto radar negative | `claims_29f32a86aa14` | `auto / generic` | `default_generic` | 0 metrics、0 assumptions、0 findings | `7a95562f4efb9a706bcaba055e990124cb1999c8ec202325ca3f9da096f3cb7d` | `0cd1be306fe744a4e550f5e7142eb5ffc2291e70da7cf0fdde033ee2fa2dde86` | `c16f4116e14e7d305ecaa5bb90c8ea773a41d6e212f3c44773f7b13ecab867c5` |

三份 manifest 均为 `created -> running -> completed`，Schema 均为 `1.21`。第二次在线运行设置 `HY3_MAX_TOKENS=32000`、`HY3_REASONING_EFFORT=low`，避免自动正例在默认 16000 token 预算下被截断；这只是请求参数记录，不是模型质量结论。ISAC findings 固定 `affects_score=false`，上述结果只证明当前示例材料的真实 Hy3 调用和本地归一化链。

## 5. 当前客户端证据

两张用户提供的当前版本工具发现截图已保存：

- [CodeBuddy 0.15.0 十工具发现](assets/codebuddy-0.15.0-tool-discovery.png)
- [Visual Studio Code 0.15.0 十工具发现](assets/vscode-0.15.0-tool-discovery.png)

The CodeBuddy full-pipeline capture supplied after the 0.15.0 run adds a client-side
cross-step assertion for `transfer_graph.graph_validated=true`. This is stronger than tool discovery,
but it remains a user-provided GUI capture; the persisted JSON artifact is the authoritative evidence.
For both clients, verify the top-level `graph_validated` boolean in `transfer_graph.json`, or use the
same marker exposed by `reproscope_render_transfer_report` and `transfer_report_manifest.json`.

截图可证明当前版本各发现 10 个 Tool，且未包含 API key、Authorization header、`.env` 内容或私有 endpoint。用户另行提供的 CodeBuddy 全流程截图包含十步顺序执行和 `transfer_graph.graph_validated=true` 跨步断言。Visual Studio Code 1.131.0 使用最终候选 wheel 完成 `reproscope_audit_repository`：run `repository_8246ee4f34e0`、Schema 1.21、0 gaps、0 warnings、未截断、未执行代码；artifact content/payload hash 为 `8f271a...`/`34342b...`。脱敏记录见 [CLIENT_VALIDATION_0_15_INDEX.json](CLIENT_VALIDATION_0_15_INDEX.json)，并由 `validate_client_evidence.py` 校验。由两张发现截图组成的最小证据 montage 位于 [demo-0.15.0-client-discovery-montage.gif](assets/demo-0.15.0-client-discovery-montage.gif)，不是完整交互录屏。

## 6. 在线验证命令

下面的 PowerShell 命令从私有 `.env` 加载变量但不打印变量值；运行前请确认端点可达。命令只写入仓库忽略的 `.hy3-reproscope/live_*` 目录。

```powershell
$repo = (Resolve-Path '.').Path
$project = Join-Path $repo 'mcp_servers\reproscope'
$envFile = Join-Path $project '.env'
Get-Content -LiteralPath $envFile | ForEach-Object {
  $line = $_.Trim()
  if (-not $line -or $line.StartsWith('#')) { return }
  $pair = $line -split '=', 2
  if ($pair.Count -eq 2) {
    $name = $pair[0].Trim()
    $value = $pair[1].Trim()
    if (($value.StartsWith('"') -and $value.EndsWith('"')) -or ($value.StartsWith("'") -and $value.EndsWith("'"))) {
      $value = $value.Substring(1, $value.Length - 2)
    }
    Set-Item -Path ("Env:" + $name) -Value $value
  }
}
$env:REPROSCOPE_RUN_LIVE = '1'
$env:REPROSCOPE_ALLOWED_ROOTS = $project
$env:REPROSCOPE_WORKSPACE = Join-Path $project '.hy3-reproscope\live_transfer_0_15_20260731'
& (Join-Path $project '.verify-venv\Scripts\python.exe') (Join-Path $project 'scripts\run_live_transfer_validation.py')
```

ISAC 验证只需把最后两行的 workspace 和脚本替换为：

```powershell
$env:REPROSCOPE_WORKSPACE = Join-Path $project '.hy3-reproscope\live_isac_0_15_20260731'
$env:HY3_MAX_TOKENS = '32000'
$env:HY3_REASONING_EFFORT = 'low'
& (Join-Path $project '.verify-venv\Scripts\python.exe') (Join-Path $project 'scripts\run_live_isac_validation.py')
```

## 7. 外部证据状态

1. ReproScope CI [run 30689787695](https://github.com/Cetaceos/Hy3/actions/runs/30689787695) 已在提交
   `36253a6` 上完成 Linux 3.11/3.12/3.13、Windows 3.11 和 macOS 3.11 五项全绿；手动 live job 按设计跳过。
2. PR #187 正文已同步为 0.15.0 十工具、技术迁移、ISAC、lockfile、安全边界和当前证据状态。
3. 领域专家标注、真实 Calibration/Held-out、引用准确率和风险阈值尚未产生；当前 `evals/synthetic_isac_calibration.json` 只输出描述性合成指标，UAR/CAR 不能解释为 benchmark。
4. 当前最终 wheel 已获授权并实际发送仓库合成样例；配额恢复后论文、迁移与 ISAC 三条链全部完成，当前 run ID、
   artifact hash、汇总哈希和历史失败边界均已进入 `LIVE_VALIDATION_0_15_INDEX.json`。
