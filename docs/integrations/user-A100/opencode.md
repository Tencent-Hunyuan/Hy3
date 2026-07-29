# OpenCode 接入 Hy3

实测版本：`1.18.9`，Windows x64，2026-07-29。

![OpenCode 脱敏验证记录](assets/opencode-verification.png)

> 脱敏验证图来自统一样例的实际复跑，仅保留结果与已知限制。

参考：[安装与使用](https://opencode.ai/docs/)、
[Provider 配置](https://opencode.ai/docs/providers/)、
[配置文件](https://opencode.ai/docs/config/)。

## 安装

```powershell
npm install opencode-ai
.\node_modules\.bin\opencode.cmd --version
```

## 配置

`opencode.json`：

```json
{
  "$schema": "https://opencode.ai/config.json",
  "model": "hy3/hy3",
  "small_model": "hy3/hy3",
  "autoupdate": false,
  "share": "disabled",
  "provider": {
    "hy3": {
      "npm": "@ai-sdk/openai-compatible",
      "name": "Tencent Hunyuan Hy3",
      "options": {
        "baseURL": "https://tokenhub-intl.tencentcloudmaas.com/v1",
        "apiKey": "{env:HY3_API_KEY}",
        "timeout": 120000
      },
      "models": {
        "hy3": {
          "name": "Hy3"
        }
      }
    }
  }
}
```

```powershell
$env:HY3_API_KEY = Read-Host "Hy3 API Key" -MaskInput
$env:OPENCODE_CONFIG = Resolve-Path .\opencode.json
```

## 第一次对话

```powershell
opencode run "请只回复：HY3_OPENCODE_OK" --model hy3/hy3
```

实测返回：`HY3_OPENCODE_OK`。

## 端到端任务

```powershell
opencode run `
  "Fix src/duration.js so all existing tests pass. Do not modify tests or add dependencies. Run npm test after editing." `
  --model hy3/hy3 --auto
```

结果：

- OpenCode 读取代码和测试，多轮修改 `src/duration.js`；
- 自行运行到 4 passed / 0 failed；
- CLI 输出 `5400`；
- 隐藏空白检查通过。

## 注意事项

- 模型格式是 `provider/model`，本例为 `hy3/hy3`。
- `share: "disabled"` 可避免意外分享会话。
- `--auto` 只应用在一次性的测试副本。
- 实测中模型首次生成了适用于 `cmd.exe` 的 `cd /d`，但 OpenCode 实际在 PowerShell 执行，命令失败；随后模型改用 `Set-Location` 并完成任务。
