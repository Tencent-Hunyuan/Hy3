# Tool 1 验收对照表：深度研究助手

更新时间：2026-07-28（第三次规范复核）

本表严格对照 `help/深度研究助手.md` 与 `help/agent.md`。其中“本地模拟已验证”仅代表使用 `tests/` 下的模拟网页、模拟搜索响应和模拟 Hy3 响应完成了自动化验证；不代表真实 API 或真实 MCP 客户端已经联调成功。

## 功能与流程

| 需求 | 实现位置 | 自动化验证 | 当前状态 |
| --- | --- | --- | --- |
| 一个完整 MCP tool，一次调用完成研究流程 | `mcp_server/src/hy3_dev_mcp/features/deep_research/handler.py`、`service.py` | `tests/integration/test_deep_research_service.py` | 本地模拟已验证 |
| tool 名称、功能说明和全部参数描述清晰可发现 | `handler.py` | `test_server.py`、运行时 schema 复核 | 本地模拟已验证 |
| 接收问题、技术对象和可选版本 | `schemas.py` 的 `ResearchRequest`，`handler.py` | `test_document_discovery.py`、`test_deep_research_service.py` | 本地模拟已验证 |
| 分析技术对象、目标内容、版本与核验目标 | `research_plan.py` | `test_research_plan.py` | 本地模拟已验证 |
| 未指定版本时，以当前稳定版本为研究目标并明确前提 | `research_plan.py`、`service.py`、`stable_version.py` | `test_stable_version.py`、`test_deep_research_service.py` | 本地模拟已验证；真实发布说明待联调 |
| 指定版本时不静默替换为当前版本 | `document_discovery.py`、`service.py` | `test_deep_research_service.py` | 本地模拟已验证 |
| 优先读取官方技术文档或 API 参考 | `document_discovery.py`、`service.py` | `test_document_discovery.py`、`test_deep_research_service.py` | 本地模拟已验证 |
| 仅在需要稳定版/版本差异证据或官方资料不足时读取发布说明、变更日志、官方公告 | `document_discovery.py`、`service.py` | `test_document_discovery.py`、`test_deep_research_service.py` | 本地模拟已验证 |
| 官方文档不足后才读取用户确认的补充资料 | `source_policy.py`、`service.py` | `test_deep_research_service.py` | 本地模拟已验证 |
| 未确认的通用搜索结果只作为候选入口，不能作为研究证据 | `document_discovery.py`、`source_policy.py`、`service.py` | `test_document_discovery.py`、`test_deep_research_service.py` | 本地模拟已验证 |
| 读取网页正文，不使用搜索标题或摘要直接下结论 | `document_fetcher.py`、`document_extractor.py`、`service.py` | `test_document_fetcher.py`、`test_document_extractor.py`、`test_deep_research_service.py` | 本地模拟已验证 |
| 提取标题、URL、版本或更新时间、章节、锚点和相关正文 | `document_extractor.py`、`schemas.py` | `test_document_extractor.py` | 本地模拟已验证 |
| 清洗导航、页脚、脚本、样式、重复内容 | `document_extractor.py` | `test_document_extractor.py` | 本地模拟已验证 |
| Hy3 仅基于已抓取文档证据分析 | `hy3_analysis.py`、`service.py` | `test_hy3_analysis.py`、`test_deep_research_service.py` | 本地模拟已验证；真实 Hy3 待联调 |
| 逐条验证摘要、版本依据、关键发现的来源 ID、章节锚点和逐字证据引文 | `hy3_analysis.py`、`service.py` | `test_hy3_analysis.py`、`test_deep_research_service.py` | 本地模拟已验证 |
| 用户确认的入口页无关时，继续发现同域官方 API/技术文档 | `document_discovery.py`、`service.py` | `test_deep_research_service.py` | 本地模拟已验证 |
| 区分事实、推断、版本差异、来源冲突和不确定项 | `hy3_analysis.py`、`conflict_detection.py`、`schemas.py` | `test_hy3_analysis.py`、`test_conflict_detection.py` | 本地模拟已验证 |
| 将正常的多版本页面标为版本差异，而非错误地标为来源冲突 | `conflict_detection.py` | `test_conflict_detection.py` | 本地模拟已验证 |
| 检测两个发布说明对当前稳定版本的明确矛盾 | `conflict_detection.py` | `test_conflict_detection.py` | 本地模拟已验证 |
| 输出摘要、版本前提、关键发现、来源、章节、不确定项、冲突和后续建议 | `schemas.py`、`service.py` | `test_deep_research_service.py` | 本地模拟已验证 |

## 安全与运行边界

| 需求 | 实现位置 | 自动化验证 | 当前状态 |
| --- | --- | --- | --- |
| 仅允许 HTTP/HTTPS 公网文档地址 | `document_fetcher.py` | `test_document_fetcher.py` | 本地模拟已验证 |
| 拒绝 localhost、回环、私网、保留地址和不安全重定向 | `document_fetcher.py` | `test_document_fetcher.py` | 本地模拟已验证 |
| 固定经校验的 DNS 公网 IP，降低 DNS Rebinding 风险 | `document_fetcher.py` | `test_document_fetcher.py` | 本地模拟已验证 |
| 日志写入 stderr，stdout 保留给 MCP stdio 协议 | `server.py` | 启动配置复核 | 本地代码已复核；真实客户端待联调 |
| Hy3/Tavily 凭据仅从环境变量读取 | `config.py`、`handler.py`、`hy3_analysis.py` | `test_config.py`、源码扫描 | 本地模拟已验证 |
| 缺少真实 Hy3 配置时明确报错，不伪造可用结果 | `config.py`、`service.py` | `test_config.py`、`test_deep_research_service.py` | 本地模拟已验证 |
| 不使用虚假 API Key、服务地址或可运行配置占位符 | 运行时代码与 README | 源码/README 关键词扫描 | 本地代码已复核 |
| 文档 URL 不接受嵌入式用户名或密码，日志和报告会移除 URL 查询、锚点及嵌入式凭据 | `schemas.py`、`document_fetcher.py` | `test_document_discovery.py`、`test_document_fetcher.py` | 本地模拟已验证 |

## 本次验证命令与结果

在 `mcp_server` 目录执行：

```powershell
.\.venv\Scripts\python.exe -m compileall -q src tests
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m pip check
```

当前自动化结果：`63 passed`，`pip check` 通过。测试使用的 `Acme` 文档、模拟 Hy3 响应和模拟 Tavily 响应全部仅存在于 `mcp_server/tests/`，不属于运行时配置或对外可用服务。

## 尚未完成的真实端到端验收

以下不是遗漏代码，而是依赖运行者提供真实外部信息，当前不能伪造：

1. 真实 `HY3_API_KEY`、`HY3_BASE_URL` 与可访问模型的实际调用。
2. 真实 `TAVILY_API_KEY` 的自动文档发现。
3. 真实官方 HTML、Markdown、版本文档和发布说明抓取。
4. 在至少两个 MCP 客户端中以 stdio 配置实际调用 `deep_research`。

在上述项目完成前，Tool 1 只能表述为“本地模拟测试通过，待真实端到端联调”，不能表述为已完成真实交付或已通过最终验收。
