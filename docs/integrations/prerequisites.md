# 公共准备与端点检查

## 1. 准备凭据

在腾讯云 TokenHub 创建 API Key。建议只在当前 shell 或工具自身的 Secret Storage
中保存，不把它写进被 Git 跟踪的文件。

```bash
export HY3_API_KEY="replace-with-your-tokenhub-key"
export HY3_BASE_URL="https://tokenhub.tencentmaas.com/v1"
export HY3_MODEL="hy3"
```

地域端点：

| 地域 | Base URL |
|---|---|
| 广州 | `https://tokenhub.tencentmaas.com/v1` |
| 新加坡 | `https://tokenhub-intl.tencentmaas.com/v1` |

Base URL 应保留末尾的 `/v1`。模型 ID 使用小写 `hy3`。

## 2. 先验证 TokenHub

在配置第三方工具前，先运行仓库内的检查器：

```bash
python docs/integrations/scripts/check_hy3_endpoint.py --protocol both
```

它按顺序检查：

1. `GET /models` 是否包含 `hy3`；
2. Chat Completions 是否能返回文本；
3. Responses API 是否能返回文本。

只使用 Chat Completions 的工具可执行：

```bash
python docs/integrations/scripts/check_hy3_endpoint.py --protocol chat
```

只验证环境和请求形状、不发网络请求：

```bash
python docs/integrations/scripts/check_hy3_endpoint.py --dry-run
```

## 3. 手工最小请求

Chat Completions：

```bash
curl -sS "$HY3_BASE_URL/chat/completions" \
  -H "Authorization: Bearer $HY3_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "hy3",
    "messages": [{"role": "user", "content": "只回复：HY3_OK"}],
    "temperature": 0
  }'
```

Responses API：

```bash
curl -sS "$HY3_BASE_URL/responses" \
  -H "Authorization: Bearer $HY3_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "hy3",
    "input": "只回复：HY3_RESPONSES_OK"
  }'
```

## 4. 安全录屏

录屏前检查：

- 终端历史中不出现 `export HY3_API_KEY=...`；
- UI 中 API Key 已被掩码；
- 请求日志不输出 `Authorization`；
- 示例仓库中 `.env` 已被 `.gitignore` 忽略；
- 截图只保留工具名、模型 ID、任务和脱敏结果。

建议先用下面命令扫描暂存内容：

```bash
git diff --cached | grep -nE \
  '(HY3_API_KEY=.{8,}|Authorization: Bearer .{8,}|api[_-]?key["'\'']?[=:].{8,})'
```

## 5. 常见错误

| 现象 | 检查 |
|---|---|
| `401` / `Unauthorized` | Key 是否有效；是否误带引号、换行或空格 |
| `404` | Base URL 是否漏了 `/v1`；工具是否又自动追加了一次 `/v1` |
| `model_not_found` | 模型 ID 是否为 `hy3`；先检查 `GET /models` |
| `429` | 降低并发，遵守响应中的重试提示，采用指数退避 |
| 普通对话成功、工具调用失败 | 工具是否走原生 OpenAI tools；中间代理是否完整转发流式 tool call |
| GUI 能保存但不响应 | IDE 扩展通常读不到 shell 的环境变量，改用其 Secret Storage 或专用 `.env` |
