# CodeBuddy Code 接入 Hy3

实测版本：`2.128.1`，Windows x64，2026-07-29。

![CodeBuddy 脱敏验证记录](assets/codebuddy-verification.png)

> 脱敏验证图来自统一样例的实际复跑，仅保留结果与已知限制。

参考：[安装说明](https://www.codebuddy.cn/docs/cli/installation)、
[CLI 参数](https://www.codebuddy.ai/docs/cli/reference)、
[自定义模型配置](https://www.codebuddy.ai/docs/cli/models)。

## 安装

```powershell
npm install -g @tencent-ai/codebuddy-code
codebuddy --version
```

## 配置

在测试项目中创建 `.codebuddy/models.json`。Key 使用环境变量引用，配置文件不写真实值：

```json
{
  "models": [
    {
      "id": "hy3",
      "name": "Hy3 TokenHub Intl",
      "vendor": "Tencent Hunyuan",
      "apiKey": "${HY3_API_KEY}",
      "url": "https://tokenhub-intl.tencentcloudmaas.com/v1/chat/completions",
      "maxInputTokens": 120000,
      "maxOutputTokens": 8192,
      "supportsToolCall": true,
      "supportsReasoning": true
    }
  ],
  "availableModels": ["hy3"]
}
```

启动前只在当前终端设置 Key：

```powershell
$env:HY3_API_KEY = Read-Host "Hy3 API Key" -MaskInput
```

## 第一次对话

```powershell
codebuddy -p --model hy3 --permission-mode plan `
  --no-session-persistence "Only reply HY3_CODEBUDDY_TOKENHUB_OK"
```

实测返回：`HY3_CODEBUDDY_TOKENHUB_OK`。

## 端到端任务

在一次性的干净测试副本中运行：

```powershell
codebuddy -p -y --model hy3 --tools "Read,Edit,Bash" `
  --max-turns 20 --no-session-persistence `
  "Read README.md and fix src/duration.js so every existing test and every stated requirement passes. Do not modify tests or add dependencies. Run npm test after editing."
```

结果：

- Hy3 修改 `src/duration.js`；
- CodeBuddy 自行运行测试并报告 4 项全部通过；
- 外部再次运行 `npm test`：4 passed / 0 failed；
- `node src/cli.js 1h30m`：`5400`；
- 隐藏空白检查通过。

## 注意事项

- `-p` 非交互模式下，文件和命令工具需要显式权限；`-y` 只应在干净、可丢弃的测试副本中使用。
- `--no-session-persistence` 不等于禁用用户级 memory。实测中 memory 说明显著增加了输入 token。
- 项目级 `models.json` 优先于用户配置；排查端点时先确认项目内是否存在同名模型覆盖。
- 本次只证明表中任务所需的读文件、编辑和命令工具可用，不外推到所有 MCP、图片或并行代理功能。
