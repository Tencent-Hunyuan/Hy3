# ISAC 校准层边界

本文件描述 0.16 方向的第一步工程化工作：为 ISAC Profile 提供显式标注驱动的离线校准接口。它不是新的 MCP Tool，也不改变 0.15.0 的 Artifact Schema、Generic reliability score 或 ISAC 自动激活阈值。

## Evidence Card

每个案例包含一个 `label` 和至少一个 `prediction`：

- `case_id`：稳定的案例 ID；
- `split`：`development`、`calibration`、`held_out`、`negative` 或 `demo`；
- `expected_isac`：人工或合成材料是否应当被识别为 ISAC；
- `expected_risk_rule_ids`：该案例应命中的风险规则 ID 集合；
- `expected_citations` 与 `expected_unsupported_assertion_ids`：引用正确性和应拒答断言的显式标签；
- `annotation_source`：`expert`、`reviewed` 或 `synthetic`；
- `predictions`：同一案例的一次或多次已记录预测，用于主预测指标和 inter-run stability。

`ISACEvidenceCard` 和 `ISACPrediction` 使用 Pydantic 严格校验，拒绝重复或格式错误的规则 ID。当前规则 ID 只校验 `ISAC-Rddd` 形状；是否属于当前注册表仍由现有 Profile 归一化层负责。

## 输出指标

`evaluate_isac_calibration` 只做描述性统计：

- 激活 precision、recall、F1、TP/FP/TN/FN；
- false activation rate；
- 风险规则集合的 precision、recall、F1；
- 引用集合的 precision、recall、F1，以及 unsupported assertion rate；
- 针对显式 unsupported 标签的 correct abstention rate（CAR）；
- 预期拒答案例的 correct abstention rate；
- 有多次预测的案例的 inter-run stability；
- 各 split 的同类指标和缺失 split 警告。

没有标注时不生成指标。分母为零的指标返回 `null`，不被改写为 0。报告固定为 `descriptive_calibration`，不能据此宣称领域 benchmark、专家一致性或 held-out 泛化能力。

## 当前状态

`evals/synthetic_isac_calibration.json` 是公开、合成的回归 fixture，覆盖四类 split 和重复预测稳定性。它只证明计算路径和边界行为，不代表真实论文样本、专家标注或 0.16 校准结果。

`load_calibration_cases` 默认要求 fixture 的 `profile_version` 等于当前安装的 ISAC Profile 版本；版本不匹配会在库 API 层拒绝，避免脚本入口之外的调用误把旧标注集当作当前校准结果。

真实校准仍需外部补充：

1. 由领域专家标注的 development/calibration/held-out/negative 案例；
2. 每个规则的证据卡、引用正确性和错误激活定义；
3. 在不参与阈值调节的 held-out 集合上重新运行；
4. 发布前保存脱敏的版本、Profile/registry hash、run ID 和结果 artifact。

运行合成回归：

```bash
python scripts/run_isac_calibration.py
```
