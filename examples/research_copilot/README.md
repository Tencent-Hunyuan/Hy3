# Hy3 Research Copilot

Hy3 Research Copilot 是一个通过 Hy3 API 运行的科研文档研读 Web 应用。

用户可以上传 PDF、Markdown 或 TXT 文档，并完成：

- 带来源引用的文档问答；
- 单篇文档结构化研读；
- 两篇文档的方法、实验和结果对比；
- Markdown 报告下载。

## Hy3 在系统中的角色

Hy3 负责：

- 文档语义理解；
- 复杂问题推理；
- 结构化研读报告生成；
- 跨文档综合对比；
- 根据检索证据生成带引用的回答。

本地程序只负责：

- 文件解析；
- 文本分块；
- BM25 关键词检索；
- 页面展示；
- 结果下载。

本项目不训练、微调或本地部署 Hy3，不需要下载模型权重，也不需要安装 vLLM。

## 两个端到端 Demo

### Demo 1：单篇文档问答与研读

完整流程：

```text
上传一篇论文
→ 解析文档
→ 建立 BM25 索引
→ 输入问题
→ 检索相关证据
→ 调用 Hy3
→ 显示带引用的回答
→ 生成结构化研读报告
→ 下载 Markdown 报告
```

### Demo 2：双文档对比

完整流程：

```text
上传两篇论文
→ 分别解析并建立索引
→ 检索两篇论文的关键证据
→ 调用 Hy3 进行综合比较
→ 输出统一维度的对比表
→ 显示 A/B 两侧证据
→ 下载 Markdown 对比报告
```

## 环境要求

- Python 3.10 或 Python 3.11；
- 可用的 Hy3 API Base URL；
- 可用的 Hy3 API Key；
- 正确的 Hy3 Model Name；
- Windows、macOS 或 Linux。

普通笔记本电脑即可运行，不需要独立显卡。

## 项目结构

```text
research_copilot/
├── app.py
├── test_api.py
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── src/
│   ├── __init__.py
│   ├── document_parser.py
│   ├── hy3_client.py
│   ├── pipeline.py
│   ├── prompts.py
│   ├── retriever.py
│   ├── schemas.py
│   └── text_splitter.py
├── tests/
│   ├── test_retriever.py
│   └── test_text_splitter.py
└── outputs/
    └── .gitkeep
```

