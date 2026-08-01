# ReproScope 0.15.0 实时 Hy3 验证记录

> 记录日期：2026-07-31
> 版本：`hy3-reproscope-mcp 0.15.0`
> Artifact Schema：`1.21`
> 记录性质：当前版本的脱敏工程证据；不替代领域专家评审，也不把合成输入解释为真实科研结论。

## 1. 结论摘要

0.15.0 的五工具论文复现链已使用 `.verify-venv` 中安装的 0.15.0 wheel 和现有私密 TokenHub/Hy3 配置完成一次真实调用。五个 run manifest 均为 `completed`，Schema 均为 `1.21`，并保存了 artifact content hash、payload hash、父 artifact lineage 和报告 manifest。

技术迁移链和 ISAC 显式/自动激活链随后在受控外网重试中完成。第一次重试记录了端点连接失败和一次自动正例 JSON 截断；第二次重试使用同一 0.15.0 wheel，修复了验证脚本的字段读取错误，并以更大的结构化输出预算完成三条 ISAC 案例。失败 run manifest 保留在本地忽略的 workspace 中，不作为成功证据。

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
| 端到端耗时 | `274.403 s` |
| HTTP 结果 | 3 次 HTTP 200；请求正文、密钥和 endpoint 私密参数不入库 |
| 输入 | `examples/sample_paper.md`、`sample_results.csv`、`sample_train.log` |
| 输入性质 | 仓库内合成演示材料，不是真实论文 benchmark |

本次实时 run 使用的 wheel SHA-256 为 `07FE0F3A9165C3FBD793CAC560DC29F32065185EBA4ABB4BCDA2D5E566D9FFD2`。
证据文档、脱敏索引和摘要脚本修复后曾构建过候选 wheel `B97948E8A0E81985BC35A2F17708721A75EA480FB57E0C0E7153498DFC19473E`；
当前代码侧最新 0.15.0 候选 wheel SHA-256 为
`61F776DD297EFEDBB52B5D1CEB6A13CA917626E6BB6B30AB052CFA53E8524641`；wheel 与 sdist 均由
`scripts/check_distribution.py` 校验，但 sdist 自身哈希不写入随 sdist 分发的证据文档或索引字段，避免自引用。
最新候选包含本轮校准、安全边界、结构化加载、静态审计和客户端输出可见性增强。仓库合成样例外发在
2026-08-01 获得明确授权后，`scripts/run_live_wheel_validation.py` 从上述 `61F776...` wheel 创建隔离环境、按
`requirements.lock --require-hashes` 安装依赖并发起真实调用。请求已到达 Hy3，但论文链第一个
`extract_claims` 调用即返回 HTTP 402 / `401008`：免费额度耗尽且未开启后付费。论文链没有 completed
artifact，迁移与 ISAC 链未启动，因此不能把最新候选 hash 当作成功实时链证据。隔离临时 workspace 在失败后
按设计删除，故不发布失败 run ID 或不完整 artifact。成功实时 run 的 0.15.0 包代码仍以 `07FE...` 为准。

### 2.2 run 与 artifact

| Tool | Run ID | 状态 | Artifact | content hash | payload hash |
| --- | --- | --- | --- | --- | --- |
| `reproscope_extract_claims` | `claims_72d584371d93` | `completed` | `claims_72d584371d93/extract_claims.json` | `e56964df7eb5082bd03492379607baa2dd71d765a4a59b5dd2802fc421a211d0` | `dad21c3f62a9163cbf317d4a5cde0dc45fdc03a00e4db99d1b629849208ebf9d` |
| `reproscope_compare_results` | `compare_162fab0953f1` | `completed` | `compare_162fab0953f1/compare_results.json` | `87ca56b30909f274b47170caf022fbbb2ca0081d17dee39ec5921693eb516852` | `94937cd8e55a6ca0c176b0c7edf636133679ab517a59ecc503e9e8bbda9af8b2` |
| `reproscope_score_paper` | `score_006a58fdde8d` | `completed` | `score_006a58fdde8d/reliability_score.json` | `ae71ef90dcc640067744c9e0c436dfd1e2fa524abdd0a5b819bcd862ec9409cd` | `a308f00cb5a4af8a19c856d6c90c76144a1e6c549d940b801e937b5129de8ecb` |
| `reproscope_build_evidence_graph` | `graph_e877d6d38a8b` | `completed` | `graph_e877d6d38a8b/evidence_graph.json` | `f2cbdc74c50c5efa2ef5ae4af2620f603f04e1bfad6deb28ed4d3889c19004f0` | `54725826f394437ebd8b76e61113d95498775b43977d20794a3a45184e5a8a3c` |
| `reproscope_render_report` | `report_c4755f313d94` | `completed` | `report_c4755f313d94/reproscope_report.md` | `f4b0c648715b5402ba2d6079f388f533a62cf7fc64897b400708fdf486832c87` | 不适用（文本 artifact） |
| 报告 manifest | `report_c4755f313d94` | `completed` | `report_c4755f313d94/report_manifest.json` | `62463db2f54abcc6f0ab1d7f6f4dffd799808633eb2fff0eadd15439b2027dd3` | `4f310afde8f3cd0fc144794970773fc1813f4db9a5ea1e3bf088385163893b20` |

五个 manifest 的状态序列均为 `created -> running -> completed`。图验证为 `graph_validated=true`，报告 inventory 包含四个上游 artifact，且报告 manifest 自身不被列入报告正文 inventory。

### 2.3 确定性结果

- claims：5 个 core claims、9 个实验设置、4 个缺失项，Profile 为 `generic`。
- accuracy：论文值 `0.91`，5 个复现样本均值 `0.876`，stddev `0.0114`，绝对差 `-0.034`，相对差 `-3.7363%`，状态 `computed`，严重度 `material`。
- latency：复现均值 `14.3`，论文没有该指标，状态 `missing_paper_value`，严重度 `unknown`。
- 设置核对：`epochs`、`learning_rate`、`optimizer` 为 `match`；`seed` 为 `missing_in_paper`。
- score：`50.28`，band `weak`，evidence/rubric coverage 均为 `0.9`，结论为部分复现；图的 `source_closure_ratio=1.0`、`claim_source_coverage=1.0`、`graph_validated=true`。

这些数值证明的是本地确定性重算、artifact lineage 和 0.15.0 调用链；输入是合成样例，不能外推为 Hy3 在真实论文上的科学质量。

## 3. 技术迁移四工具链

| Tool / artifact | Run ID | 状态 | content hash | payload hash |
| --- | --- | --- | --- | --- |
| `extract_solution_profile` | `solution_a81e611a4b05` | `completed` | `26a4054f13c6e05b24d9684fa262a7a3d8f2f6b04a7b23b09860793544d58df2` | `7cdce395b04d0642704e82654878bc3102924e4dcd2b03e652f518d588ad903e` |
| `audit_repository` | `repository_9e4751e07605` | `completed` | `f73c25b4a0c825da0285f4172f37493c72fe82418a4a065a0b650dddff28e704` | `6dc48c9a24b60b33f476f3c5207d2edc6f813b8de094c594f043714c0968dbdf` |
| `assess_transfer` | `transfer_dbc4869a1d28` | `completed` | `61560ec0d306a76702c9a2559f083e86c4041adc4126e1dfc76d8a3c52a308d0` | `7fe320505252110397fda135adea1380c9cd3b71f81b7091fd3c14aa67be92b7` |
| `build_transfer_graph` | `transfer_graph_c9de65645280` | `completed` | `3f8ecaaf2f41602ca319689e37f6fb133d8849d4afc7bc78faa87f07c5dc407d` | `3254c438392fad1b03b8e45bfd9dd4b8fb9097e64cd4f7e210936895cf23f79d` |
| `render_transfer_report` | `transfer_report_22d597819a81` | `completed` | `7c657c9793ec42ecdb0b585a3a8bf335923d974be56661548a8472798ac994db` | 不适用（Markdown） |
| transfer report manifest | `transfer_report_22d597819a81` | `completed` | `864603d9e78713e2b409879058cf71b1bb1d4986b2223a4b271c31fc1e0ae2bd` | `3484426f5cab90092da2eb324556e0af593bd0e0bd6d0903b3f9af5e3d443ba0` |

关键结果为 `overall_score=32.75`、`feasibility_band=high_risk`、`evidence_coverage=1.0`、`rubric_coverage=1.0`。结果保留一个高风险迁移项，未提供目标性能点预测，也未提供法律结论；transfer graph `validated=true`，包含 8 个失效条件、4 个可迁移组件、1 个高风险项和 4 个验证步骤。各 run manifest 均为 `created -> running -> completed`，Schema 均为 `1.21`。

## 4. ISAC 显式与自动激活

| 案例 | Run ID | requested / effective | activation source | 结果摘要 | artifact content hash | artifact payload hash | manifest content hash |
| --- | --- | --- | --- | --- | --- | --- | --- |
| explicit ISAC | `claims_581f677108fc` | `isac_phy / isac_phy` | `explicit_parameter` | confidence `0.98`；2 metrics、4 assumptions、12 findings、0 risk | `a9e56787bce31fbfd75a3a75723a71e2b8a2b79c872eb2a0f203cb4020a34657` | `cf277171aed70a30bb4dbccb36abe2f015fcf1bed188126e2aedaef6d8b5542f` | `81F4C90042463924DAEED876AB8CE4CB8790A55D17A4565F2D99246DAC3E0B4F` |
| auto positive ISAC | `claims_d3da5239dbe2` | `auto / isac_phy` | `auto_detection` | confidence `0.98`；2 metrics、4 assumptions、12 findings、3 risk | `d03cf004bf4a91935969623d7643c81ae4b40d287662e848157d235aefb1f74f` | `9e6ba6b0f8bf94f839fdc913815ec9f5c1000c44b1096e575606ff1bdcfdb42a` | `6BC8EF600B0D733AE81317E3FC3ACED544809F82459AB8F0838C2D1245010608` |
| auto radar negative | `claims_ca4ade340ba4` | `auto / generic` | `default_generic` | confidence `0.20`；1 generic metric、1 assumption、1 finding | `b9f9a5f984c82d45024d06d9fe63a32543e11ac2187ff5200f5417a0c29c2258` | `6fd4cadfab26a8e6454687a2818fcf4830844aaa129da6de80322e313113d159` | `EA4B0DD2607A97693F2CC355CEFC053626A19C75C108C8166743C61365D209CC` |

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

1. ReproScope CI [run 30684910594](https://github.com/Cetaceos/Hy3/actions/runs/30684910594) 已在提交
   `ab056e3` 上完成 Linux 3.11/3.12/3.13、Windows 3.11 和 macOS 3.11 五项全绿；手动 live job 按设计跳过。
2. PR #187 正文已同步为 0.15.0 十工具、技术迁移、ISAC、lockfile、安全边界和当前证据状态。
3. 领域专家标注、真实 Calibration/Held-out、引用准确率和风险阈值尚未产生；当前 `evals/synthetic_isac_calibration.json` 只输出描述性合成指标，UAR/CAR 不能解释为 benchmark。
4. 当前最终 wheel 已获授权并实际发送仓库合成样例，但被 HTTP 402 / `401008` 配额阻断；服务恢复前无法产生
   当前 wheel 的 completed run ID 和 artifact hash。
