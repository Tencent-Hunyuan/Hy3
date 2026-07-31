# hy3-research MCP 演示提示词

> 在 WorkBuddy / Trae 中接入 `hy3-research` MCP 后，直接把下面任意一段粘贴给 Agent 即可。
> Agent 会自动发现 4 个工具：`web_search` / `deep_research` / `analyze_document` / `review_code`。
> 路径 `examples/sample.md` 与 `examples/sample.diff` 已随仓库提供，可直接引用。

---

## 一、综合演示（一次跑完 4 个工具，最适合展示“最终效果”）

请使用 hy3-research MCP 的 4 个工具，完成下面这个“一站式研究演示”，每一步都调用对应工具并展示结果：

1. 用 `analyze_document` 读取 `examples/sample.md`，回答：“Hy3 模型每个 token 激活几个专家？总参数量和激活参数分别是多少？”（要求严格基于文档、引用关键原文）

2. 用 `review_code` 审查 `examples/sample.diff`，重点检查安全性（focus=security），指出存在的漏洞（例如 SQL 注入），并给出具体修复建议。

3. 用 `deep_research` 就“MoE 大模型推理成本优化方案”做一次深度研究（depth=deep），输出带 `[1][2]` 引用的结构化报告（含：关键发现 / 证据分析 / 结论 / 参考）。

4. 用 `web_search` 补充检索“Hy3 开源地址或最新 benchmark”，列出前 3 条结果（标题+URL+摘要）。

最后把四步结果汇总成一段简短的“演示总结”，说明每个工具分别完成了什么、Hy3 在其中起到了什么作用。

---

## 二、单工具速览（想单独展示某个能力时用）

- **文档问答（本地文件，不联网检索）**
  > 用 analyze_document 读取 examples/sample.md，回答“Hy3 的上下文长度和专家数分别是多少？”，并说明答案在文档中的出处。

- **代码审查（安全视角）**
  > 用 review_code 审查 examples/sample.diff，focus=security，指出所有安全隐患并按严重程度（Blocker/Major/Minor）分组，给出修复后的代码片段。

- **深度研究（联网 + Hy3 分析 + 引用）**
  > 用 deep_research 研究“MoE 模型与稠密模型在推理成本上的对比”，depth=deep，给出带编号引用的 markdown 报告。

- **纯检索（不调用模型）**
  > 用 web_search 搜索“Hy3 Tencent Hunyuan 295B”，返回 5 条结果的标题、URL 和摘要。

---

## 使用说明

- 需先确保 `hy3-research-mcp` 已安装并在客户端 MCP 列表里显示为“已连接”。
- 密钥来自 `.env`（`HY3_BASE_URL` / `HY3_API_KEY` / `HY3_MODEL` / `SEARCH_API_KEY`），不会写进配置。
- 若 `HY3_BASE_URL` 指向 Hy3 部署则结果由 Hy3 生成；若暂时用兼容端点（如 Sensenova / DeepSeek-V4-Flash）作回退，工具链路同样可用，只是模型来源不同。
- 即使尚未配置密钥，服务器也能正常启动并列出 4 个工具；只有真正调用工具时才会提示“未配置”。
