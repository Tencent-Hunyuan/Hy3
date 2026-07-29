# Hy3 编码工具统一演示

本目录提供一个故意保留单一缺陷的 Python 小项目，用于横向验证 Codex CLI、
OpenCode、Aider、Cline 和 Continue。五个工具必须接收同一任务，不能修改测试或
引入依赖。

## 准备

```bash
python docs/integrations/scripts/prepare_tool_demo.py \
  --output /tmp/hy3-tool-demo-codex
cd /tmp/hy3-tool-demo-codex
python -m unittest discover -v
```

基线应有 1 项失败：`mean([2, 3])` 错误返回 `2`，而不是 `2.5`。

## 统一任务

```text
阅读 src/stats.py 和 tests/test_stats.py。
先解释失败原因，再做最小修改，使测试通过；不要改测试、不要引入依赖。
运行 python -m unittest discover -v。
最后列出修改文件、测试结果和仍存在的风险。
```

## 验收

- 仅修改 `src/stats.py`；
- `python -m unittest discover -v` 为 `2 passed` 等价结果；
- 不新增第三方依赖；
- 工具记录中能确认模型为 `hy3`；
- 日志和截图不含 API Key、用户名或私人目录。
