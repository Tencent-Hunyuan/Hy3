# Aider 接入 Hy3

实测版本：`0.86.2`，Python 3.12，Windows x64，2026-07-29。

![Aider 脱敏验证记录](assets/aider-verification.png)

> 脱敏验证图来自统一样例的实际复跑，仅保留结果与已知限制。

参考：[安装说明](https://aider.chat/docs/install.html)、
[OpenAI-compatible 模型](https://aider.chat/docs/llms/openai-compat.html)。

## 安装

建议使用独立虚拟环境：

```powershell
python -m venv .aider-env
.\.aider-env\Scripts\python.exe -m pip install aider-chat
```

## 配置

`aider.conf.yml`：

```yaml
model: openai/hy3
openai-api-base: https://tokenhub-intl.tencentcloudmaas.com/v1
auto-commits: false
check-update: false
show-model-warnings: false
```

只在当前终端注入 Key：

```powershell
$env:OPENAI_API_KEY = Read-Host "Hy3 API Key" -MaskInput
```

## 第一次对话

```powershell
aider --config aider.conf.yml --no-git --no-stream `
  --message "请只回复：HY3_AIDER_OK"
```

实测返回：`HY3_AIDER_OK`。

## 端到端任务

```powershell
aider --config aider.conf.yml --no-stream --yes-always `
  --test-cmd "npm test" --auto-test `
  --file src/duration.js --file test/duration.test.js `
  --message "Fix src/duration.js so every existing test passes. Do not modify the tests or add dependencies. Run the test command after editing."
```

结果：

- Aider 修改 `src/duration.js` 并自行运行测试；
- 4 passed / 0 failed；
- CLI 输出 `5400`；
- 隐藏空白检查通过。

## 注意事项

- 模型名必须写成 `openai/hy3`，而不是只写 `hy3`。
- Base URL 到 `/v1` 即可，Aider 会追加 Chat Completions 路径。
- 非 TTY 的 Windows 自动化运行会出现 prompt-toolkit 警告，但本次不影响调用。
- 本次完成后 Aider 的会话摘要步骤出现警告；文件差异与测试已经成功，需把它记录为限制而不是误判整次失败。
