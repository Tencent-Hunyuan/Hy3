# 🚗 中国乘用车多文档 RAG 问答助手 · Vehicle-RAG

> 基于 Hy3 API 构建的端到端检索增强生成（RAG）问答系统，覆盖政策法规、学术论文与市场数据的可信智能问答。
>
> 🔑 **零本地推理** — 全程通过 Hy3 API 调用，不做训练、微调或本地模型部署。

---

## 目录

- [项目简介](#项目简介)
- [数据资产](#数据资产)
- [系统架构](#系统架构)
- [Hy3 在系统中的角色](#hy3-在系统中的角色)
- [快速开始](#快速开始)
- [端到端 Demo](#端到端-demo)
- [项目结构](#项目结构)
- [CodeBuddy 协作说明](#codebuddy-协作说明)

---

## 项目简介

Vehicle-RAG 是一个面向中国乘用车领域的多文档 RAG 问答系统，能够：

- 📄 **理解政策文件** — 通过语义检索定位条款原文，逐条引用溯源
- 📚 **解读学术论文** — 支持中英双语混合检索，英文论文检索后用中文回答
- 📊 **分析结构化数据** — 销量 CSV、人口统计数据的精确查询与趋势解读（**数字决不经过 LLM 生成**）
- 🔀 **跨文档混合检索** — 并行查询文档向量库与结构化数据，由 Hy3 融合生成综合回答

### 设计原则

| 原则 | 说明 |
|---|---|
| 全部智能来自 API | Embedding 与 Chat 均由 Hy3 API 提供，本地仅做存储与编排 |
| 异构数据分治 | PDF → RAG 向量检索，CSV → pandas 精确计算 |
| 可溯源 | 每个回答均附来源（文件名 + 页码/条款），前端可展开核对原文 |
| 数字不过 LLM | 销量/人口数据的数值结论由 pandas 计算，LLM 仅做自然语言解读 |

---

## 数据资产

| 类别 | 来源 | 格式 | 处理策略 |
|---|---|---|---|
| 政策文件 | 《关于促进汽车消费的若干措施》 | PDF（3 页，中文）| 按条款编号切块 → 向量化 |
| 学术论文 | *Forecast of passenger car market structure…* | PDF（17 页，英文）| 按段落 + 700 字滑动窗口切块 → 向量化 |
| 学术论文 | *The dual-credit policy…* | PDF（16 页，英文）| 同上 |
| 市场销量 | `15-14乘用车销售情况_2007_2024.csv` | CSV（18 行）| pandas 结构化查询 |
| 人口数据 | 2-6 城镇人口比重 / 2-8 城乡构成（8 个 CSV） | CSV（宽表 + 分年表）| pandas 查询，多编码兼容 |

---

## 系统架构

```
用户 ── Web 前端 (Streamlit)  /  CLI (demo_cli.py)
          │
          ▼
   编排层 (orchestrator.py)
   ├─ 意图路由 (router.py)     ← Hy3 Chat (JSON 分类)
   ├─ RAG 链路 (rag_chain.py)  ← Hy3 Embedding + Hy3 Chat
   └─ 数据链路 (tools_csv.py)  ← pandas + Hy3 Chat (解读)
          │
          ▼
   Hy3 API
   ├─ Chat:         hy3 模型
   └─ Embedding:    kinfra-text-embedding-4b (dim=2560)
          │
   ┌──────┴──────────┐
   向量库                结构化数据
   ChromaDB (281 chunks)  pandas DataFrame
```

### 调用流程

```
1. 用户提问
2. router.py → Hy3 Chat 分析意图 → doc_qa / data_qa / hybrid / reject
3. doc_qa  → retriever.py → Hy3 Embedding 向量检索 → rag_chain.py → Hy3 Chat 生成 + 引用
   data_qa → Hy3 Chat 提取查询参数 → tools_csv.py (pandas 计算) → Hy3 Chat 解读
   hybrid  → doc_qa 与 data_qa 并行 → Hy3 Chat 融合结果
4. 前端展示：回答正文 + 引用卡片 + 自动图表
```

---

## Hy3 在系统中的角色

Hy3 是系统的**唯一智能引擎**，承担以下全部 AI 计算职责：

| 角色 | 使用位置 | 调用方式 | 说明 |
|---|---|---|---|
| **语义理解 (Embedding)** | `ingest.py`, `retriever.py` | `kinfra-text-embedding-4b` via `config.get_embeddings()` | 将 281 个文档片段转为 2560 维向量，存入 ChromaDB；查询时同样将问题向量化做语义搜索 |
| **问答生成 (Chat)** | `rag_chain.py` | `hy3` via OpenAI SDK | 基于检索到的上下文生成带引用的中文回答 |
| **意图路由 (Chat)** | `router.py` | `hy3` via OpenAI SDK（JSON 输出） | 将用户问题分类为 doc_qa / data_qa / hybrid / reject |
| **参数提取 (Chat)** | `orchestrator.py` | `hy3` via OpenAI SDK（JSON 输出） | 从自然语言中提取结构化查询参数（车型、年份、指标等） |
| **数据解读 (Chat)** | `orchestrator.py` | `hy3` via OpenAI SDK | 将 pandas 计算结果总结为流畅自然的分析结论 |
| **融合分析 (Chat)** | `orchestrator.py` | `hy3` via OpenAI SDK | 在 hybrid 模式下，融合文档检索与数据查询的结果 |

> ⚠️ 以上所有能力均通过 API 调用获得，**仓库内不含任何模型权重、推理脚本或训练代码**。

### 调用统计（单次问答）

| 路径 | Embedding 调用 | Chat 调用 |
|---|---|---|
| doc_qa（纯文档问答） | 1 次（问题向量化） | 2 次（路由 + 生成） |
| data_qa（纯数据问答） | 0 | 3 次（路由 + 参数提取 + 解读） |
| hybrid（混合问答） | 1 次 | 4 次（路由 + 生成 + 参数提取 + 融合） |

---

## 快速开始

### 1. 环境要求

- Python ≥ 3.11
- Windows / macOS / Linux

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 配置 API Key

```bash
# 复制环境变量模板
copy .env.example .env   # Windows
# cp .env.example .env    # macOS / Linux

# 编辑 .env，填入你的 API Key
```

`.env` 必填项：

```ini
HY3_API_KEY=sk-xxx
HY3_CHAT_BASE_URL=https://tokenhub.tencentmaas.com/v1
HY3_EMBEDDING_BASE_URL=https://tokenhub.tencentmaas.com/v1
HY3_CHAT_MODEL=hy3
HY3_EMBEDDING_MODEL=kinfra-text-embedding-4b
```

### 4. 验证连通性

```bash
python src/check_connectivity.py
```

预期输出：全部 `[OK]`。

### 5. 构建向量索引（首次必须运行）

```bash
python src/ingest.py --reset
```

这将解析 `data/` 下的 3 份 PDF，切块、向量化后存入 ChromaDB。预期输出：

```
[解析] 《关于促进汽车消费的若干措施》 → 13 chunks
[解析] Forecast… → 165 chunks
[解析] The dual-credit policy… → 103 chunks
[DONE] 向量库共 281 条记录
```

### 6. 启动应用

```bash
# Web 前端（推荐）
streamlit run src/app.py

# CLI 交互
python demo_cli.py
```

Streamlit 将在 `http://localhost:8501` 启动。

---

## 端到端 Demo

系统内置 4 个端到端演示问题，通过 `demo_cli.py` 可一键运行：

```bash
python demo_cli.py
```

| Demo | 类型 | 问题 | 验证要点 |
|---|---|---|---|
| 1 | 📄 政策 RAG | 《关于促进汽车消费的若干措施》中新能源车的支持措施？ | 4 类措施 + 引用 p1/p2/p3 |
| 1b | 📚 论文 RAG | 双积分政策对中国电动车销量的影响？ | 233 万辆等数据 + 引用 6 页 |
| 2 | 📊 销量查询 | 2015-2024 SUV 销量趋势？哪年增速最高？ | 峰值 1131 万 + 增速 58.5% + 10 数据点 |
| 2b | 👥 人口查询 | 全国城镇化率 2015-2024 提升量？ | 57.3%→67.0% + 9.7pp |

---

## 项目结构

```
Vehicle-RAG/
├── src/
│   ├── config.py              # API 配置、路径常量、get_embeddings() 封装
│   ├── check_connectivity.py  # 依赖/数据/API 连通性验证
│   ├── ingest.py              # PDF 解析 → 切块 → 向量化 → ChromaDB 入库
│   ├── retriever.py           # 向量语义检索 + doc_type 过滤
│   ├── router.py              # Hy3 Chat 驱动的意图分类路由
│   ├── rag_chain.py           # RAG 检索 → 拼装 Prompt → Hy3 Chat 生成 + 引用
│   ├── tools_csv.py           # 销量/人口 pandas 结构化查询
│   ├── orchestrator.py        # 统一编排：router + rag_chain + tools_csv
│   └── app.py                 # Streamlit Web 前端（聊天 + 引用 + 图表）
├── data/                      # 原始数据（3 PDF + 10 CSV）
├── storage/                   # ChromaDB 持久化向量库（281 chunks，gitignore）
├── demo_cli.py                # CLI 交互入口（4 个预设 Demo）
├── requirements.txt           # Python 依赖
├── .env.example               # 环境变量模板
└── README.md                  # 本文件
```

---

## CodeBuddy 协作说明

本项目由人类开发者提出需求与目标，**CodeBuddy AI 编程助手协作实现**。

### 协作方式

- **需求澄清**：人类提供总体目标（"构建中国乘用车 RAG 问答助手"），CodeBuddy 通过探索 `data/` 目录、盘点数据资产来细化实施方案
- **分阶段交付**：CodeBuddy 将项目拆为 6 个阶段（P1–P6），逐阶段编写代码并验证，确保每步可运行
- **持续迭代**：遇到 API 报错、编码兼容、ChromaDB 接口冲突等问题时，CodeBuddy 实时分析错误、修复并重测
- **方案决策**：CodeBuddy 对架构决策提出建议（如异构数据分治、预计算向量替代 ChromaDB 内置 EF、System Prompt 多轮调优），人类确认后执行

### CodeBuddy 主要贡献模块

| 模块 | 关键贡献 |
|---|---|
| `config.py` | 双 base_url 支持、`encoding_format="float"` 封装、`get_embeddings()` 工具函数 |
| `ingest.py` | 多编码兼容 PDF 解析、条款级/段落级切块策略、批量 API 向量化 + 指数退避重试 |
| `retriever.py` | 预计算向量方式绕开 ChromaDB EF 绑定限制、cosine distance → similarity 转换 |
| `router.py` | JSON 结构化输出的意图分类 Prompt 设计 |
| `rag_chain.py` | 多轮调优的 System Prompt（从"每条必引"到"综合引用"）、流式与非流式双模生成 |
| `tools_csv.py` | 模糊匹配车型名称、多编码降级读取 CSV、统一查询接口 |
| `orchestrator.py` | 全链路编排（路由→检索/查询→生成→融合）、return 结构统一（Answer dataclass） |
| `app.py` | 专业的 Streamlit 前端设计系统（CSS 变量、卡片化引用、自动图表、步骤状态面板） |

### 踩坑记录

- **Embedding 400 错误**：OpenAI SDK 新版默认发 `encoding_format="base64"`，而 kinfra-text-embedding-4b 仅支持 float → 在 `config.get_embeddings()` 中统一强制 `encoding_format="float"`
- **ChromaDB EF 签名冲突**：自带 embedding function 在 get_collection 时要求签名完全匹配 → 改用预计算向量 + `client.get_collection()` 无需 EF 参数
- **CSV 编码**：人口数据文件为 GBK 编码 → 实现 `_read_csv_safe()` 多编码降级读取
- **System Prompt 过于保守**：最初要求每个论断必须逐条引用，导致模型频繁表示"无法确定" → 放宽为"至少 1–2 处引用 + 综合多份资料"
- **PowerShell CLIXML 干扰**：Windows 下控制台输出被 XML 标签包裹 → 用 `cmd /c` + 文件重定向绕过

---

> 本项目完全基于 Hy3 API 构建，展示了"不做微调、不做本地推理、纯 API 编排"即可实现生产级 RAG 系统的可行路径。
