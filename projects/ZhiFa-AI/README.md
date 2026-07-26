# ZhiFa AI — 基于 Hy3 的专业法律智能助手

**应用仓库**：https://github.com/jimmybai666/ZhiFa-AI

## 项目简介

智法AI 是一款面向法律场景的 AI 助手，以腾讯混元 Hy3 为核心推理引擎，结合 RAG 检索增强生成与实时互联网搜索，为用户提供法律问答、合同审查、案情预测、法条检索四大能力。系统全程通过 API 调用 Hy3，配备 Web 可视化前端，开箱即用。

## 核心能力

- **法律智能问答**：RAG 多源检索 + 多轮对话 + 来源溯源，回答附带法律条文与网页引用
- **智能合同审查**：支持 Word/PDF/文本输入，逐条风险分析 + 红线修订 + 一键导出审查报告
- **案情预测**：双路检索（相似案例 + 刑法条文），罪名识别与刑期预测
- **法律知识库检索**：内置法律法规库与刑事案例库，支持语义检索和分类浏览

## Hy3 在系统中的角色

Hy3 作为核心推理引擎，贯穿全链路：

| 功能模块 | Hy3 介入环节 | 具体任务 |
|----------|-------------|---------|
| 法律问答 | 网页提炼 + 答案生成 | 过滤提炼搜索结果；结合法条与网页内容生成带引用的专业回答 |
| 合同审查 | 拆解 + 逐条分析 + 汇总 | 结构化拆解条款；逐条判断风险等级并给修改建议；生成审查报告 |
| 案情预测 | 查询扩展 + 综合分析 | 生成多角度检索查询；综合案例与法条预测罪名和刑期 |
| 多轮对话 | 上下文理解 | 维护对话历史，理解追问与指代 |

**调用方式**：通过 OpenAI 兼容接口调用 `tencent/hy3`，全程 API 调用，无本地推理/微调/部署。

## 技术栈

Python · Flask · LangChain · ChromaDB · DuckDuckGo Search · PaddleOCR · Hy3 API

## 本地运行

```bash
cd ZhiFa
conda create -n zhifa python=3.10 -y
conda activate zhifa
pip install -r requirements.txt

# 配置 .env（填入 API Key）
# 首次运行初始化向量库
python scripts/init_law_vectorstore.py
python scripts/init_case_vectorstore.py

# 启动
python run.py
# 访问 http://localhost:5000
```

## Demo 演示

| Demo | 内容 |
|------|------|
| Demo 1 | 系统全览：各功能页面展示与基本操作流程 |
| Demo 2 | 法律智能问答：多轮对话 + 来源引用 |
| Demo 3 | 智能合同审查：纯文本 + PDF + 停止审查 |
| Demo 4 | 案情预测：相似案例 + 法条检索 |
| Demo 5 | 法律知识库检索：分类筛选 + 语义搜索 |

详细演示请访问[应用仓库](https://github.com/jimmybai666/ZhiFa-AI)查看 GIF 与视频。

## 许可证

MIT License
