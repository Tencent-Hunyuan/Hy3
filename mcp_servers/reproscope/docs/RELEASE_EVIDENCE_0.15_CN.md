# ReproScope 0.15.0 发布证据矩阵

这份矩阵是 PR checklist 的事实来源。状态只允许写成 `通过`、`待真实验证`、`不适用` 或 `未核验`，不能用历史 0.5.x 截图代替当前版本证据。

| 项目声明 | 代码证据 | 自动化测试 | 真实 Hy3 | MCP Client | 当前状态 |
| --- | --- | --- | --- | --- | --- |
| 10 个 Tool 可发现 | `src/hy3_reproscope_mcp/server.py`、`scripts/stdio_smoke.py` | `tests/test_server.py`、`tests/test_stdio.py` | 不适用 | 需要 CodeBuddy + VS Code | 本地通过，客户端待验证 |
| 论文五工具链 | `src/hy3_reproscope_mcp/tools.py` | `tests/test_tools.py`、`tests/test_workflow_cases.py` | 需要 0.15.0 当前调用 | 至少一端完整链 | 待真实验证 |
| 技术迁移四工具链 | `transfer_*.py`、`repository_*.py` | `tests/test_transfer_*.py` | 需要 0.15.0 当前调用 | 至少一端完整链 | 待真实验证 |
| 静态仓库审计 | `repository_scanner.py` | `tests/test_repository_scanner.py` | 不需要 | 可选 | 本地通过；不证明依赖可安装 |
| ISAC explicit | `profiles/isac_phy/`、`models.py` | `tests/test_isac_profile.py` | 需要真实当前论文调用 | 任一客户端 | 待真实验证 |
| ISAC auto 正/负样本 | `profiles/isac_phy/detector.py` | `tests/test_isac_profile.py`、synthetic fixtures | 需要真实论文和负样本 | 任一客户端 | 仅合成回归 |
| ISAC 校准 harness | `profiles/isac_phy/calibration.py`、`scripts/run_isac_calibration.py` | `tests/test_isac_calibration.py`、synthetic calibration fixture | 不需要 | 不需要 | 合成描述性指标通过；真实专家/held-out 校准待完成 |
| 证据不足拒答 | `errors.py`、工具边界和归一化逻辑 | `tests/test_workflow_cases.py`、offline eval | 需要当前版本复核 | 任一客户端 | 本地通过，真实待验证 |
| Artifact lineage 和 hash | `workspace.py`、`lineage.py` | `tests/test_artifact_integrity.py`、`test_run_manifest.py` | 可选 | 通过报告/manifest 证明 | 本地通过 |
| Schema 兼容拒绝 | `Workspace.require_artifact_schema`、`tools._read_result_artifact` | old/missing/future/exact 测试 | 不需要 | 不需要 | 本地通过 |
| 离线评测结果 | `scripts/run_offline_eval.py`、`run_transfer_offline_eval.py` | evaluation tests | 不需要 | 不需要 | 2 paper cases/49 checks；2 transfer cases/67 checks |

## 解释边界

- 49 和 67 是固定工程回归案例中的检查项数量，不是独立论文数量。
- CAR=1.0 当前只表示预期拒答案例的 `1/1` 正确，不外推为领域 benchmark。
- ISAC finding 固定 `affects_score=false`；当前仅有显式 Evidence Card 驱动的合成描述性校准 harness，尚未完成专家标注、真实 Calibration 或 Held-out 校准。
- 仓库审计只读取和静态解析声明，不执行第三方代码、安装命令或数据下载命令。
- 截图和录屏必须脱敏：不得出现 API Key、Authorization Header、`.env` 内容、用户名、私有论文路径或私有 endpoint。

## 真实验证记录要求

每个当前版本案例至少保存：客户端版本、Python 版本、package 版本、Schema、run ID、关键 Artifact hash、脱敏截图和结果状态。关键案例至少重复两次，记录确定性字段是否稳定以及自然语言非关键差异。

客户端最小调用矩阵也必须覆盖新增工作流：至少一端完成 `reproscope_extract_solution_profile`、
`reproscope_assess_transfer`、`reproscope_build_transfer_graph` 和 `reproscope_render_transfer_report` 的完整迁移链，
并至少一端真实调用 `reproscope_audit_repository`；仅论文 `compare_results` 一次调用不能替代这些门禁。
