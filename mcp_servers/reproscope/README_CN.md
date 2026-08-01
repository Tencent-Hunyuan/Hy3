# Hy3 ReproScope MCP Server

Hy3 ReproScope 是一个面向科研复现审查和技术方案迁移评估的本地 MCP Server。它使用 Hy3 从论文、实验材料、专利、设计文档和开源方案中提取结构化证据，再由本地 Python 完成统计重算、评分聚合、工件校验、证据图构建和报告生成。

Server 通过 stdio 运行，可接入 CodeBuddy、WorkBuddy、Visual Studio Code、Cursor、Cline 等支持 MCP 的客户端。项目还提供只读 Python 仓库审计，以及可选的实验性 ISAC 物理层检查。

本项目用于腾讯犀牛鸟 2026「Build an MCP Server powered by Hy3」实战 Issue。

[English](README.md) | 简体中文

## 演示

[观看 CodeBuddy MCP 最终演示（MP4，24.3 MiB）](docs/assets/demo-0.15.0-codebuddy-mcp.mp4)

录屏展示了真实 stdio MCP 报告调用、错误工件路径或血缘被拒绝，以及迁移报告最终以 `status=completed`、
Artifact Schema 1.21 和 `graph_validated=true` 成功生成。[客户端验证记录](docs/CLIENT_VALIDATION_CN.md)还记录了
CodeBuddy 与 Visual Studio Code 对 10 个 Tool 的发现结果。演示使用仓库内合成材料。

## 主要功能

- **论文复现审查**：提取实验主张、设置、指标、基线和消融信息，对齐本地结果并评估证据完整性。
- **确定性结果比较**：从 CSV、JSON 或 JSONL 读取实验结果，由 Python 重算样本数、均值、标准差和差异。
- **技术方案迁移评估**：提取方案组件、依赖、假设和资源要求，结合目标环境给出复用、改造、风险和验证计划。
- **静态仓库审计**：只读分析 Python 版本、依赖、锁文件、入口、安装测试命令和配置声明，不运行仓库代码。
- **可追溯工件**：记录来源定位、SHA-256、父工件、运行状态和 Artifact Schema，防止错误混用分析结果。
- **证据图与报告**：生成经过本地校验的证据图、JSON manifest 和 Markdown 报告。
- **正确拒答**：证据覆盖不足时不强行给出总分或确定性迁移结论。
- **实验性 ISAC 检查**：显式启用或保守自动激活通感一体物理层检查，所有领域发现均不改变通用评分。

## 工作方式

```mermaid
flowchart TB
    subgraph R["论文复现审查"]
        A["论文与补充材料"] --> B["提取实验主张"]
        C["复现结果与训练日志"] --> D["本地重算与结果比较"]
        B --> D --> E["可靠性评估"] --> F["证据图与报告"]
    end
    subgraph T["技术方案迁移评估"]
        G["论文、专利或开源方案"] --> H["提取方案画像"]
        I["目标项目背景"] --> J["条件化迁移评估"]
        H --> J --> K["迁移证据图与报告"]
    end
    subgraph S["静态仓库审计"]
        L["Python 仓库"] --> M["依赖、入口与配置声明"] --> N["复现条件与缺口"]
    end
```

Hy3 负责主张提取、指标语义、证据关系和迁移推理；本地 Python 负责路径限制、文件解析、统计计算、引用校验、固定量表、工件血缘和报告渲染。模型输出不能覆盖本地重新计算的统计量和结构校验结果。

## MCP Tools

| Tool | 关键输入 | 输出 |
| --- | --- | --- |
| `reproscope_extract_claims` | 论文路径、分析重点、可选 Profile | 实验主张、设置、缺失信息和可选 ISAC 分析 |
| `reproscope_compare_results` | 论文、复现结果、指标提示、可选主张工件 | 指标映射、本地重算、差异和 Claim 关系 |
| `reproscope_score_paper` | 论文、复现材料和前序工件 | 六维可靠性评估与证据覆盖率 |
| `reproscope_build_evidence_graph` | 主张、比较和评分工件 | 经过校验的论文证据图 |
| `reproscope_render_report` | 前序工件和报告标题 | Markdown 审查报告与 JSON manifest |
| `reproscope_extract_solution_profile` | 方案材料和分析重点 | 目标、组件、依赖、假设和资源画像 |
| `reproscope_assess_transfer` | 源方案、目标背景和方案画像 | 条件化迁移评估、风险和验证计划 |
| `reproscope_build_transfer_graph` | 方案画像和迁移评估工件 | 经过校验的迁移证据图 |
| `reproscope_render_transfer_report` | 方案画像、迁移评估和迁移图 | Markdown 迁移报告与 JSON manifest |
| `reproscope_audit_repository` | Python 仓库目录 | 静态复现条件、准备度指标和缺口 |

论文工作流的前三个 Tool 和迁移工作流的前两个 Tool 调用 Hy3；两类证据图、两类报告和仓库审计由本地代码确定性生成。

## 快速开始

准备以下环境：

- Python 3.11 或更高版本
- 可用的 Hy3 API Key 或 OpenAI-compatible Hy3 接口
- 支持 stdio MCP 的客户端

### 1. 安装

克隆仓库后，可在仓库根目录使用一条 pip 命令安装：

```bash
python -m pip install ./mcp_servers/reproscope
```

这已经满足 Python MCP Server 的一键安装要求，不需要额外提供 npm 包。推荐在独立虚拟环境中执行同一安装命令：

```bash
python -m venv mcp_servers/reproscope/.venv
```

Windows：

```powershell
.\mcp_servers\reproscope\.venv\Scripts\python.exe -m pip install .\mcp_servers\reproscope
```

Linux / macOS：

```bash
./mcp_servers/reproscope/.venv/bin/python -m pip install ./mcp_servers/reproscope
```

如需严格复现项目验证环境，可使用带下载哈希的锁文件；`-e` 仅用于本地开发：

```bash
cd mcp_servers/reproscope
python -m pip install --require-hashes -r requirements.lock
python -m pip install -e . --no-deps
```

当前版本从源码安装，尚未发布到 PyPI。

### 2. 添加到 MCP 客户端

以下示例使用腾讯云 TokenHub。请替换 Python 路径、允许读取的目录和 API Key：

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

仓库中的 [.mcp.json](.mcp.json) 和 [客户端示例](examples/mcp-config/) 可以直接作为配置模板。Server 不会自动加载 `.env`，真实密钥应由 MCP 客户端或父进程的私有环境传入。

### 3. 运行示例

`examples/` 中的材料均为公开合成示例，不对应真实论文或项目。

论文复现审查：

```text
请使用 hy3-reproscope 分析 examples/sample_paper.md，
并与 examples/sample_results.csv 和 examples/sample_train.log 中的结果比较。
提取主要实验主张，完成可靠性评估，构建证据图并生成 Markdown 报告。
```

示例论文报告准确率 `0.91`，五次复现结果均值 `0.876`，绝对差 `-0.034`，相对差 `-3.7363%`。这些数值由本地 Python 计算。

技术方案迁移评估：

```text
请分析 examples/sample_solution.md 的方案结构，
结合 examples/sample_target_context.md 评估迁移可行性。
列出可复用组件、必要改造、关键风险和验证步骤，并生成迁移报告。
```

静态仓库审计：

```text
请使用 reproscope_audit_repository 审计 mcp_servers/reproscope，
列出 Python 约束、依赖和锁文件、入口、安装测试命令及复现条件缺口。
不要执行仓库代码或发现的命令。
```

实验性 ISAC 检查：

```text
请使用 reproscope_extract_claims 分析 examples/sample_isac_paper.md，
domain_profile 设置为 "auto"，并列出 Profile 激活原因、指标、假设、风险发现和引用。
```

## 输入与输出

### 支持的输入

| 输入 | 用途 |
| --- | --- |
| PDF、Markdown、TXT | 论文、附录、方案和实验说明 |
| CSV、JSON、JSONL | 结构化实验结果 |
| YAML、YML、LOG | 配置和训练日志的有界结构摘要 |
| Python 仓库目录 | 只读审计元数据、依赖、入口和配置声明 |

PDF 必须包含可提取的文本层；扫描版 PDF 需要先完成 OCR。结构化结果可以使用 `group_filters` 选择单个实验组，或使用有界 `group_by` 查看多个联合分组；混合组不会被直接聚合。

### 输出工件

工件默认保存在 `.hy3-reproscope/<run_id>/`：

| 工作流 | 主要工件 |
| --- | --- |
| 论文复现 | `extract_claims.json`、`compare_results.json`、`reliability_score.json`、`evidence_graph.json`、`reproscope_report.md` |
| 技术迁移 | `solution_profile.json`、`transfer_assessment.json`、`transfer_graph.json`、`transfer_report.md` |
| 仓库审计 | `repository_audit.json` |
| 所有 Tool | `run_manifest.json`；报告另有独立 JSON manifest |

JSON 工件包含 Schema、run ID、来源、warning、内容哈希和父工件关系。后续 Tool 会在组合工件前验证版本、路径、哈希和直接父级。

## 关键设计

### 语义推理与确定性计算分离

| 阶段 | Hy3 | 本地 Python |
| --- | --- | --- |
| 材料理解 | 主张、设置、缺失项、方案结构 | 安全读取、来源定位和哈希 |
| 指标与迁移语义 | 候选映射、条件和风险解释 | 列校验、统计重算和规则约束 |
| 评估 | 维度级证据判断 | 固定权重、覆盖率和拒答门槛 |
| 输出 | 结构化候选内容 | Schema、引用、血缘、证据图和报告 |

### 证据优先

- 每个来源记录稳定 ID、局部定位和 SHA-256。
- JSON 工件记录 canonical payload hash；报告 manifest 记录上游工件和 Markdown 文件哈希。
- 证据不足的维度不会自动记为零分；可评估权重不足时返回 `insufficient`。
- 迁移结论始终以目标背景为条件，不在缺少目标测量时预测精确性能。

### 安全边界

- 只读取 `REPROSCOPE_ALLOWED_ROOTS` 内的文件，工件只能从独立 workspace 读取。
- 输入文本始终按不可信证据处理；Prompt Injection 检测是缓解措施，不是绝对安全保证。
- 仓库审计只做静态解析，不安装依赖、不运行入口、测试、训练或输入中出现的命令。
- 调用远程 Hy3 时会发送材料片段；使用者需要先确认数据合规性。

## 评估量表

论文复现可靠性：

| 维度 | 权重 |
| --- | ---: |
| 复现结果一致性 | 30% |
| 实验设置透明度 | 20% |
| 基线公平性 | 15% |
| 消融实验质量 | 15% |
| 统计报告质量 | 10% |
| 数据与实现可用性 | 10% |

技术迁移可行性：

| 维度 | 权重 |
| --- | ---: |
| 源方案证据可靠性 | 20% |
| 假设兼容性 | 20% |
| 依赖可行性 | 15% |
| 资源可行性 | 15% |
| 改造可控性 | 15% |
| 验证准备度 | 15% |

两套量表都要求至少 50% 权重具有可评估证据。迁移评估中存在高风险项或覆盖率低于 80% 时，不会给出 `promising` 结论。

## 实验性 ISAC Profile

ISAC Profile 是 `reproscope_extract_claims` 的可选检查层，不是独立 Server 或独立评分器。它提供版本化术语、24 个规范指标、28 个假设和 12 条风险规则，并要求分类和发现引用当前材料中的有效来源。

`domain_profile="generic"` 使用默认通用审查，`"isac_phy"` 显式启用，`"auto"` 仅在通信与感知联合信号达到本地阈值时启用。缺少有效引用的强结论会被删除或降为 `unknown`，所有 ISAC finding 均设置 `affects_score=false`。

该 Profile 用于辅助研究人员定位通感一体物理层证据和风险，不替代领域专家评审、真实系统测试或专家标注的 held-out benchmark。

## 使用边界

- ReproScope 分析已有材料，不自动执行论文代码或完成复现实验。
- 静态仓库审计不证明依赖能够安装、命令能够运行或结果能够复现。
- 复杂 PDF 表格、公式、任意 YAML 语义、自由格式日志和专业单位仍可能需要人工复核。
- 分组统计最多检查 100 个候选联合分组，复杂实验设计应先筛选。
- 评分描述当前材料对复现可靠性的支持程度，不判断学术不端、创新性或录用价值。
- 迁移评估中的许可证、专利和来源信息只是筛查信号，不构成法律结论。
- ISAC Profile 当前是实验性建议层，不声称具备专家校准后的领域效果。

## 开发

```bash
python -m pip install --require-hashes -r requirements.lock
python -m pip install -e . --no-deps
ruff check .
ruff format --check .
pytest
python scripts/run_offline_eval.py
python scripts/run_transfer_offline_eval.py
python -m build --no-isolation
```

更多资料：

- [客户端验收](docs/ACCEPTANCE.md)
- [客户端证据与最终演示](docs/CLIENT_VALIDATION_CN.md)
- [演示流程](docs/DEMO_SCRIPT.md)
- [ISAC 校准接口](docs/ISAC_CALIBRATION_CN.md)

## License

[Apache License 2.0](LICENSE)
