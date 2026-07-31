# hy3-research MCP 一站式研究演示总结

> 演示时间：2026-07-31
> 覆盖工具：`analyze_document` / `review_code` / `deep_research` / `web_search`

---

## 1. analyze_document —— 文档问答

**调用**：`analyze_document(file_path=examples/sample.md, question="Hy3 模型每个 token 激活几个专家？总参数量和激活参数分别是多少？")`

**结果**：
- 每个 token 激活 **8 个专家**（192 个专家，top-8 激活）
- 总参数量 **295B**，激活参数 **21B**（另有 MTP 层参数 3.8B）

**关键原文引用**：
> "专家数：192 个专家，top-8 激活"
> "总参数量：295B，激活参数 21B，MTP 层参数 3.8B"

**作用**：严格基于本地文档作答，不引入外部知识，超出文档内容会明确说明。

---

## 2. review_code —— 代码审查

**调用**：`review_code(diff_file=examples/sample.diff, focus=security)`

**结果**（按严重级别分组）：

| 级别 | 问题 | 位置 | 修复建议 |
|------|------|------|----------|
| 🔴 Blocker | **SQL 注入**：`find_user` 用 `%` 字符串拼接构造 SQL | `app/user_service.py` L6-8 | 恢复参数化查询 `SELECT * FROM users WHERE name = ?` |
| 🔴 Blocker | **路径遍历/任意文件写入**：用户名直接拼接为文件名 | `app/user_service.py` L11-15 | 用 `re.sub(r'[^a-zA-Z0-9_]', '_', name)` 清洗后生成文件名 |
| 🟠 Major | 文件句柄未关闭（无 `with`） | L14 | `with open(path, "w") as f: f.write(...)` |
| 🟡 Minor | 移除参数类型提示 | L6 | 恢复 `name: str` |
| ⚪ Nit | SQL 硬编码、无表名常量 | L12 | 提取为类常量 |

**作用**：Hy3 深度推理生成结构化审查意见，Blocker/Major 必须合并前修复。

---

## 3. deep_research —— 深度研究

**调用**：`deep_research(topic="MoE 大模型推理成本优化方案", depth=deep, max_sources=6)`

**核心结论**：降本方案形成 **"架构创新 → 模型压缩 → 运行时优化"** 三层框架 [1][2][3][4][5]：

1. **显存是成本核心**：显存占推理总成本约 90%，KV Cache 是主要瓶颈 [5]
2. **架构创新最根本**：稀疏化 MoE 仅激活 5.5% 参数即达 SOTA（DeepSeek-V3 37B/671B）[1]；字节 UltraMem 声称推理成本比 MoE 直降 83% [3]
3. **量化已成熟**：INT8/INT4 近无损压缩，GPTQ 被 vLLM、llama.cpp 广泛支持 [2]
4. **运行时优化**：PagedAttention 3.0 动态页大小、MoE 专家级 KVCache 管理、DRAM+SSD 混合缓存可降显存成本 50%+ [5]
5. **专用框架兴起**：MOE-INFINITY 通过序列级专家激活追踪 + 激活感知预取降低部署成本 [4]

**参考来源**：[1] 信通院 [2] CSDN 推理引擎综述 [3] 量子位/UltraMem [4] 火山引擎 MOE-INFINITY [5] 腾讯云开发者社区 [6] Red Hat

---

## 4. web_search —— 网页检索

**调用**：`web_search(query="Hy3 开源地址或最新 benchmark", max_results=5)`

**Top 3 结果**：

| # | 标题 | 地址 |
|---|------|------|
| 1 | Hy3 正式发布（腾讯混元官网，Apache 2.0 开源） | https://hy.tencent.com/research/hy3 |
| 2 | Hy3 - API Pricing & Benchmarks（OpenRouter） | https://openrouter.ai/tencent/hy3:free |
| 3 | tencent/Hy3 · Hugging Face（295B MoE / 21B active / 3.8B MTP） | https://huggingface.co/tencent/Hy3 |

**作用**：纯检索工具，不调用模型，快速获取一手链接（GitHub/HF/ModelScope/AtomGit 均已开源）。

---

## 总结：每个工具完成什么，Hy3 起什么作用

| 工具 | 完成的事 | Hy3 的作用 |
|------|----------|-----------|
| `analyze_document` | 本地文档事实问答 | Hy3 直接读文档作答并引用原文 |
| `review_code` | 安全代码审查（发现 2 个 Blocker 漏洞） | Hy3 深度推理 + 结构化分级输出 |
| `deep_research` | 联网研究并产出带编号引用的报告 | Hy3 分析多来源、综合结论 |
| `web_search` | 原始检索返回 Top 5 链接 | **不调用模型**，纯检索（设计如此，保证快） |

**一句话**：`web_search` 负责"找"，`deep_research` 负责"研"，`analyze_document` 负责"读"，`review_code` 负责"审"——四个工具串起一条完整的研究流水线，其中三个由 Hy3 驱动推理与输出。
