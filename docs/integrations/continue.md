# 在 Continue 中使用 Hy3

Continue 适合在 IDE 内做代码问答、编辑、重构和补全。Hy3 可以通过 OpenAI 兼容配置接入 Continue。

## 准备工作

1. 安装 VS Code 或 JetBrains IDE。
2. 安装 Continue 扩展。
3. 准备腾讯云 TokenHub API Key。

## 配置

在 Continue 配置文件中加入 OpenAI 兼容模型。示例：

```yaml
models:
  - name: Hy3
    provider: openai
    model: hy3
    apiBase: https://tokenhub.tencentmaas.com/v1
    apiKey: ${{ secrets.TOKENHUB_API_KEY }}
```

不同版本的 Continue 配置字段可能略有差异。如果 UI 提供“OpenAI Compatible”入口，可直接填写：

```text
Base URL: https://tokenhub.tencentmaas.com/v1
Model: hy3
API Key: <TOKENHUB_API_KEY>
```

## 第一次对话

选中一个函数或 README 片段，向 Continue 提问：

```text
请总结这段代码的作用，并指出最值得补充测试的地方。
```

检查结果：

- Continue 能把选中的代码作为上下文发送给 Hy3。
- Hy3 能返回代码理解和测试建议。

## 任务验证

输入：

```text
请把这个函数改成支持空数组输入，并补充一个最小测试用例。
```

验收标准：

- 代码修改范围清晰。
- 输出解释包含为什么要处理空数组。
- 测试能覆盖新增边界条件。

## 截图/GIF

- `assets/continue-config.png`：模型配置。
- `assets/continue-context-chat.gif`：选中代码后提问。
- `assets/continue-edit.gif`：Hy3 生成修改和测试建议。

## 常见问题

- 如果配置文件报错，先用 Continue UI 添加 OpenAI 兼容模型，再对照自动生成的配置调整。
- 如果上下文过长，减少选区范围或关闭不必要的文件上下文。
- 不要把 API Key 直接提交到 `.continue/config` 或仓库中。
