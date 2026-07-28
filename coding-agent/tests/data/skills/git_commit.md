---
name: git_commit
description: 规范化提交代码，生成符合约定的 commit message
trigger: 用户要求提交/commit 代码，或准备合入分支
---

# 规范化 Git 提交

1. 运行 `git status` 确认改动范围
2. 运行 `git diff --stat` 查看改动摘要
3. 按约定格式撰写 commit message：
   - `feat:` 新功能
   - `fix:` 缺陷修复
   - `docs:` 文档
   - `refactor:` 重构
4. 执行 `git add -A && git commit -m "<message>"`
