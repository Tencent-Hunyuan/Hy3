# Cline CLI 接入 Hy3

实测：Cline CLI `3.0.47`；同机 VS Code 扩展 `4.0.12`；Windows x64；2026-07-29。

![Cline 脱敏验证记录](assets/cline-verification.png)

> 脱敏验证图来自统一样例的实际复跑，仅保留结果与已知限制。

参考：[CLI 概览](https://docs.cline.bot/usage/cli-overview)、
[CLI 参数](https://docs.cline.bot/cli/cli-reference)、
[OpenAI-compatible 配置](https://docs.cline.bot/provider-config/openai-compatible)。

## 安装

```powershell
npm install cline
.\node_modules\.bin\cline.cmd --version
```

## 配置

Cline CLI 需要同时知道自定义 Base URL 和 Key。为避免把 Key 写进设置文件：

1. 使用 `--data-dir` 建立隔离状态目录；
2. 在 `<data-dir>/settings/providers.json` 中只保存 provider、模型和 Base URL；
3. 用当前进程的 `OPENAI_API_KEY` 提供 Key。

核心 provider 结构如下：

```json
{
  "version": 1,
  "lastUsedProvider": "openai-compatible",
  "providers": {
    "openai-compatible": {
      "settings": {
        "provider": "openai-compatible",
        "model": "hy3",
        "baseUrl": "https://tokenhub-intl.tencentcloudmaas.com/v1"
      },
      "tokenSource": "manual"
    }
  }
}
```

```powershell
$env:OPENAI_API_KEY = Read-Host "Hy3 API Key" -MaskInput
```

## 第一次对话

```powershell
cline --data-dir .\.cline-local --provider openai --model hy3 `
  --json --auto-approve false "Only reply HY3_CLINE_OK"
```

实测返回：`HY3_CLINE_OK`。

## 端到端任务

```powershell
cline --data-dir .\.cline-local --provider openai --model hy3 `
  --auto-approve true --timeout 240 `
  "Read README.md and fix src/duration.js so every existing test and every stated requirement passes. Do not modify tests or add dependencies. Run npm test after editing."
```

结果：

- Cline 读取 README、源码与测试；
- 首轮实现发现仍接受中间垃圾文本后，自行修正；
- 4 passed / 0 failed；
- CLI 输出 `5400`；
- 隐藏空白检查通过。

## 注意事项

- 仅设置 `OPENAI_BASE_URL` 在本次版本中没有生效，请把 `baseUrl` 写入 provider 元数据。
- `providers.json` 中不要保存真实 `apiKey`；Key 使用 `OPENAI_API_KEY` 临时注入。
- Cline 输出了 `openai-compatible` provider option 的弃用警告，但本次调用和工具执行均成功。
- 自动批准只能用于干净、可丢弃的测试副本；真实项目应改为逐项确认。
