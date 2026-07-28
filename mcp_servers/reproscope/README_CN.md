# Hy3 ReproScope MCP Server

Hy3 ReproScope 是一个通过 MCP 使用的论文复现审查工具。将论文、复现实验结果和训练日志交给它，它会提取论文中的实验主张，核对本地结果，评估复现证据的完整性，并生成带来源引用的 Markdown 报告。

它以本地 stdio 模式运行，可接入 CodeBuddy、WorkBuddy、Cursor、Cline 等支持 MCP 的客户端。

本项目用于腾讯犀牛鸟 2026「Build an MCP Server powered by Hy3」实战 Issue。

[English](README.md) | 简体中文

## 主要功能

- **提取实验主张**：识别论文中的指标、数据集、实验设置、基线、消融实验和缺失信息。
- **比较复现结果**：将论文指标映射到 CSV、JSON 或 JSONL 中的结果列，重新计算统计量，并在本地核对常见实验设置。
- **评估复现可靠性**：从结果一致性、实验设置、基线、消融、统计报告和实现可用性六个维度进行评价。
- **组织审查证据**：保留文件来源、页码或行号、内容哈希和分析工件之间的关联。
- **生成审查报告**：输出结构化 JSON、证据图和 Markdown 报告，便于复核与后续处理。

## 工作方式

```mermaid
flowchart LR
    A["论文与补充材料"] --> B["提取实验主张"]
    C["复现结果与训练日志"] --> D["比较实验结果"]
    B --> D
    B --> E["可靠性评分"]
    D --> E
    B --> F["证据图"]
    D --> F
    E --> F
    F --> G["Markdown 报告"]
```

Hy3 负责理解论文语义、匹配指标并解释差异；本地 Python 负责文件解析、统计计算、常见实验设置核对、引用校验、固定权重评分和报告生成。模型输出不能覆盖本地重新计算的统计量或已确定的设置匹配关系。

## MCP Tools

| Tool | 关键输入 | 输出 |
| --- | --- | --- |
| `reproscope_extract_claims` | 论文路径、分析重点 | 实验主张、设置和缺失信息 |
| `reproscope_compare_results` | 论文路径、复现结果、指标提示、可选分组筛选和主张工件 | 指标映射、重算结果、差异和 Claim 关系 |
| `reproscope_score_paper` | 论文与复现材料、可选分组筛选和前序工件 | 六维评分和证据覆盖率 |
| `reproscope_build_evidence_graph` | 主张、比较和评分工件 | 经过校验的证据图 |
| `reproscope_render_report` | 前序工件、报告标题 | Markdown 审查报告与 JSON manifest |

推荐按照表中顺序调用。前三个 Tool 使用 Hy3，后两个 Tool 由本地代码完成。

## 快速开始

准备以下环境：

- Python 3.11 或更高版本
- 可用的 Hy3 API Key 或自托管 Hy3 接口
- 支持 stdio MCP 的客户端

### 1. 安装

```bash
cd mcp_servers/reproscope
python -m venv .venv
```

Windows：

```powershell
.\.venv\Scripts\python.exe -m pip install -e .
```

Linux / macOS：

```bash
./.venv/bin/python -m pip install -e .
```

当前版本处于 Alpha 阶段，尚未发布到 PyPI，因此需要从源码安装。

### 2. 添加到 MCP 客户端

下面以[腾讯云 TokenHub](https://cloud.tencent.com/document/product/1823/132252) 为例。请将路径和 API Key 替换为本机配置：

```json
{
  "mcpServers": {
    "hy3-reproscope": {
      "type": "stdio",
      "command": "C:/path/to/Hy3/mcp_servers/reproscope/.venv/Scripts/python.exe",
      "args": ["-m", "hy3_reproscope_mcp"],
      "env": {
        "HY3_API_PROVIDER": "tokenhub",
        "HY3_BASE_URL": "https://tokenhub.tencentmaas.com/v1",
        "HY3_API_KEY": "YOUR_HY3_API_KEY",
        "HY3_MODEL": "hy3",
        "HY3_REASONING_EFFORT": "high",
        "HY3_MAX_TOKENS": "16000",
        "HY3_TIMEOUT_SECONDS": "300",
        "REPROSCOPE_ALLOWED_ROOTS": "C:/path/to/Hy3/mcp_servers/reproscope",
        "REPROSCOPE_WORKSPACE": "C:/path/to/Hy3/mcp_servers/reproscope/.hy3-reproscope"
      }
    }
  }
}
```

模型名称以账号实际开通的服务为准。若使用自托管的 OpenAI 兼容接口，请修改 `HY3_BASE_URL`、`HY3_MODEL` 和 `HY3_API_KEY`。

仓库中的 [.mcp.json](.mcp.json) 提供了可编辑配置模板，使用前同样需要替换路径、API Key 和模型名。

在 CodeBuddy 或 WorkBuddy 中，将上述配置添加到项目级 MCP 设置；Cursor 和 Cline 可以使用同一个 stdio Server 配置。GUI 客户端建议使用虚拟环境 Python 的绝对路径；Linux 和 macOS 对应路径为 `.venv/bin/python`。

### 3. 运行示例

`examples/` 提供了一组不对应真实论文的测试材料：

- `sample_paper.md`：论文实验描述
- `sample_results.csv`：五次复现实验结果
- `sample_train.log`：训练配置和单次运行日志

在 MCP 客户端中输入：

```text
请使用 hy3-reproscope 分析 examples/sample_paper.md，
并与 examples/sample_results.csv 和 examples/sample_train.log 中的复现结果比较。
提取主要实验主张，计算结果差异，完成可靠性评分，最后生成 Markdown 报告。
```

示例论文报告的准确率为 `0.91`。本地五次运行的均值为 `0.876`，绝对差异为 `-0.034`，相对差异为 `-3.7363%`。这些统计量由本地 Python 代码计算，Hy3 负责解释结果差异和证据缺口。

## 输入与输出

### 支持的文件

| 文件类型 | 用途 |
| --- | --- |
| PDF、Markdown、TXT | 论文、附录和实验说明 |
| CSV、JSON、JSONL | 结构化实验结果 |
| YAML、YML、LOG | 配置和训练日志 |

PDF 需要包含可提取的文本。扫描版 PDF 应先完成 OCR。

### 实验组筛选

当 CSV、JSON 或 JSONL 同时包含多个实验组时，可以在比较和评分 Tool 中传入相同的 `group_filters`：

```json
{
  "dataset": "Dataset-A",
  "split": "test",
  "method": "ours"
}
```

筛选在本地统计之前执行，值比较忽略大小写，并支持 `dataset_name`、`data_split`、`model_name` 等常见列名别名。如果筛选字段不存在、没有匹配行，或筛选后仍有其他混合分组，Server 会报错或继续阻止全表聚合。`reproscope_score_paper` 复用 comparison 工件时必须使用完全相同的筛选条件。

### 输出工件

结果默认保存在 `.hy3-reproscope/`：

| 工件 | 内容 |
| --- | --- |
| `extract_claims.json` | 实验主张、设置与缺失信息 |
| `compare_results.json` | 指标映射、重算结果与差异 |
| `reliability_score.json` | 六维评分与证据覆盖率 |
| `evidence_graph.json` | 主张、证据、结果和评价之间的关系 |
| `reproscope_report.md` | 最终审查报告 |
| `report_manifest.json` | 报告输入工件、直接父级与 Markdown 文件哈希 |
| `run_manifest.json` | 每次 Tool 调用的状态历史、来源、父工件、输出和脱敏错误 |

每个 Tool 调用会创建独立的运行目录。成功运行返回主工件和 `run_manifest.json`；失败运行也会尽可能保留
状态为 `failed` 的 manifest，未知内部异常不会写入原始诊断文本。

当前 Schema 1.10 的 JSON 工件包含规范化 payload 哈希。比较、评分和证据图还会记录直接父工件的角色、run ID、路径和文件哈希；后续 Tool 会在组合工件前验证这些信息。最终报告列出实际读取的上游工件及其哈希，`report_manifest.json` 另行记录这些审计信息和 Markdown 文件哈希。报告 manifest 和运行 manifest 均不引用自身，以避免循环哈希。该机制可以检测意外修改和同源不同 run 的错误混用，但不属于数字签名或身份认证。

## 可靠性量表

| 维度 | 权重 |
| --- | ---: |
| 复现结果一致性 | 30% |
| 实验设置透明度 | 20% |
| 基线公平性 | 15% |
| 消融实验质量 | 15% |
| 统计报告质量 | 10% |
| 数据与实现可用性 | 10% |

证据不足的维度不会被直接记为零分。实际完成评分的量表权重低于 50% 时，ReproScope 不生成总分，而是将结果标记为证据不足。

## 使用边界

- ReproScope 分析已有材料，不会自动执行论文代码或完成复现实验。
- 同一结果文件包含多个 dataset、split、scenario 或 method 时，ReproScope 会拒绝全表聚合；可以通过 `group_filters` 在本地选择单一实验组。
- 已知比例指标可以在 percentage 与 fraction 之间确定性换算；linear 与 dB 不会自动互转。
- 本地代码可以核对 epochs、optimizer、learning rate、batch size、weight decay、scheduler 和显式 seed。多值冲突时会保留 unknown/ambiguous，而不是选择其中一个值。
- 设置提取采用受限注册表和确定性规则，不是通用配置解析器；复杂嵌套配置、自定义字段和含糊自然语言仍需人工复核。
- 指标匹配涉及语义判断，复杂单位换算、分组统计和专业指标仍需人工复核。
- 评分反映当前材料对复现可靠性的支持程度，不用于判断学术不端、论文创新性或录用价值。
- 调用远程 Hy3 API 时，论文和实验材料的文本片段会发送给相应服务，请勿上传不符合数据合规要求的内容。
- Server 只读取 `REPROSCOPE_ALLOWED_ROOTS` 内的文件，也不会执行输入文件中的命令或代码。
- Schema 1.6 及以上 JSON 工件被修改后会校验失败；需要调整分析输入时应重新运行上游 Tool，而不是手动编辑工件。

## 开发

安装开发依赖并运行检查：

```bash
python -m pip install -e ".[dev]"
ruff check .
ruff format --check .
pytest
python scripts/run_offline_eval.py
python -m build
```

离线评测套件会用仓库内置的 Hy3 响应依次运行五个 Tool。两个案例分别核验正常评分和证据不足时的正确拒答，
共包含 45 项检查，不需要 API Key。可使用 `--output evaluation-result.json` 保存符合
[`evals/offline_evaluation_suite.schema.json`](evals/offline_evaluation_suite.schema.json) 的机器可读结果；
重复传入 `--fixture` 可运行自定义案例集。

更多资料：

- [验收与客户端验证](docs/ACCEPTANCE.md)
- [双客户端验证记录](docs/CLIENT_VALIDATION_CN.md)
- [演示流程](docs/DEMO_SCRIPT.md)
- [0.5.0 真实 API 验证记录](docs/LIVE_VALIDATION_0_5_CN.md)
- [0.4.0 历史在线验证记录](docs/LIVE_VALIDATION_CN.md)

## License

[Apache License 2.0](LICENSE)
