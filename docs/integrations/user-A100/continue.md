# Continue CLI 接入 Hy3

实测：Continue CLI `1.5.47`；同机扩展版本 `2.0.0`；Windows x64；2026-07-29。

![Continue 脱敏验证记录](assets/continue-verification.png)

> 脱敏验证图来自统一样例的实际复跑，仅保留结果与已知限制。

参考：[CLI 使用](https://docs.continue.dev/guides/cli)、
[配置优先级](https://docs.continue.dev/cli/configuration)、
[YAML 参考](https://docs.continue.dev/reference)。

## 安装

```powershell
npm install @continuedev/cli
.\node_modules\.bin\cn.cmd --version
```

## 配置

`config.yaml`：

```yaml
name: Hy3 TokenHub Local
version: 1.0.0
schema: v1

models:
  - name: Hy3
    provider: openai
    model: hy3
    apiBase: https://tokenhub-intl.tencentcloudmaas.com/v1
    apiKey: ${{ secrets.HY3_API_KEY }}
    roles:
      - chat
      - edit
      - apply
```

CLI 可以从当前进程环境变量解析 `secrets.HY3_API_KEY`：

```powershell
$env:HY3_API_KEY = Read-Host "Hy3 API Key" -MaskInput
```

## 第一次对话

```powershell
cn --config .\config.yaml -p "请只回复：HY3_CONTINUE_OK" --readonly --silent
```

实测返回：`HY3_CONTINUE_OK`。

## 端到端任务

```powershell
cn --config .\config.yaml -p `
  "Fix src/duration.js so all existing tests pass. Do not modify tests or add dependencies. Run npm test after editing." `
  --auto --silent
```

第一轮结果是 4/4 公开测试通过，但隐藏检查发现 `1h 30m` 被错误接受。追加明确的 README
约束后，Continue 修正实现；最终公开测试、CLI 输出和隐藏检查全部通过。

## 注意事项

- Continue IDE 扩展不能读取启动终端的环境变量；IDE 场景应使用工作区 `.env`、
  `.continue/.env` 或全局 Continue `.env`，并确保文件被忽略。CLI 则可以直接读取进程环境变量。
- 本次 Windows 运行中，模型曾尝试 `head` 等 Unix 命令，导致额外重试。
- 只跑现有测试不足以证明完全符合 README；隐藏验收发现并修复了内部空白问题。
- `--auto` 只应用在一次性的测试副本。
