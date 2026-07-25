# ARS — 学术研究多 Agent 助手（个人深度研究助手方向）

**项目仓库**：https://github.com/Landddddddddddd/ars

## 简介
ARS（Academic-Research-Skills）是一个端到端的多 Agent 学术研究助手，覆盖
「研究方向 → 选题 → 文献调研 → 论文成稿」全流程，对应参考方向
「个人深度研究助手（plan + 搜索 + 长文报告 + 引用）」。

## 功能
- 选题：输入宽泛方向 → 生成多个聚焦课题供选。
- 深度研究：文献调研 / 文献溯源 / 研究问题 / 质疑（4 个 Agent）。
- 论文起草：提纲 / 写作 / 引用编织 / 内审 / 修订 / 标题摘要（6 个 Agent）。
- 真实文献检索（OpenAlex，免 key），杜绝编造引用。
- Web 前端 + SSE 实时展示每个 Agent 的思考与产出，可导出 Markdown。
- 多模型 Provider 抽象，可对接任意 OpenAI 兼容 API。

## 运行
```bash
npm install
npm run dev   # 打开 http://localhost:5173
```

## 技术栈
TypeScript monorepo · Hono + SSE（后端）· React + Vite（前端）· SQLite · 多模型 Provider 抽象。
