# Cline × 腾讯混元 Hy3 接入指南

> 适用版本：Cline ≥ 3.10（VS Code 插件，自定义 OpenAI Compatible Provider）
> 难度：⭐⭐（在 VS Code 内配置，纯 UI 交互）
> 协议：OpenAI Compatible

---

## 1. 为什么用 Cline 跑 Hy3

Cline（前身 Claude Dev）是 VS Code 上最活跃的开源 Agent 插件之一，所有模型调用都走 **OpenAI 兼容协议 + 自定义 base URL**。优势：

- **完全开源**（Apache 2.0），无中间商；适合团队私有化。
- **工具调用 / Agent 体验接近 Cursor Composer**，但比 Cursor 更轻量、对国产模型更友好。
- **VS Code 一键安装**，无需额外软件。

---

## 2. 安装与版本要求

| 项目 | 要求 |
| --- | --- |
| VS Code | ≥ 1.85（任何主流发行版均可） |
| Cline 插件 | ≥ 3.10（从 VS Code Marketplace 搜索 `Cline` 安装） |
| Hy3 端点 | 任意 OpenAI 兼容：OpenRouter / 腾讯云直连 / 自建代理 |
| Node.js | ≥ 18（仅在你用 Cline 的 `Run Command` 工具时才需要） |
| 网络 | 客户端能访问所选端点 |

---

## 3. 配置项

### 3.1 安装插件

1. 打开 VS Code → 左侧 `Extensions` → 搜索 `Cline`。
2. 选作者 ` saoudrizwan`，点 `Install`。
3. 安装完成后左侧活动栏会出现 Cline 图标。

### 3.2 配置 Provider

1. 点 Cline 图标 → 右上角齿轮 `Settings`。
2. `API Provider` 选 `OpenAI Compatible`。
3. 填写：

   | 字段 | 值 |
   | --- | --- |
   | Base URL | `https://openrouter.ai/api/v1` |
   | API Key | `sk-or-v1-xxxx` |
   | Model ID | `tencent/hunyuan-a13b` |

4. 勾选 `Supports Images`（如果你要用混元多模态）/ `Supports Computer Use` / `Supports Prompt Caching` 都可保持默认 false。
5. 保存。

### 3.3 鉴权 & 协议

- Cline 把配置存到 VS Code 的 SecretStorage（Windows: 凭据管理器 / macOS: Keychain / Linux: libsecret），不会明文落盘。
- 协议：OpenAI `/v1/chat/completions` + `tools`（Function Calling）。
- Cline 在每次 Agent 循环里都会用 `tools`，因此端点必须支持 OpenAI 新协议（Hy3 全系支持）。

---

## 4. 端到端第一次对话

### 4.1 第一次跑通

1. 打开一个空目录 `demo/`，在 Cline 面板输入：

   ```text
   在当前目录新建一个 hello.js，输出 "hello from hy3"。
   ```

2. Hy3 通过 Cline 的 `write_to_file` 工具创建文件。
3. 同意执行 → 文件被写入 → Cline 报告成功。

### 4.2 真实任务：让 Hy3 修一个真实 bug

打开一个已知有 bug 的文件，比如 `buggy.py`：

```python
def divide(a, b):
    return a / b

print(divide(10, 0))
```

操作：

1. 在 Cline 面板输入：

   ```text
   运行 buggy.py，看报什么错，然后用最小改动修复它，使程序输出 "inf"。
   ```

2. Cline 会：
   - 调用 `execute_command` 跑 `python buggy.py` → 捕获 `ZeroDivisionError`。
   - 改文件：在 `divide` 里加 `if b == 0: return float('inf')`。
   - 重跑 → 输出 `inf`。
3. 全程展示 Hy3 的 **推理 + 工具调用** 能力。

### 4.3 多步 Agent 跑通真实任务

```text
1. 在当前目录创建一个 sqlite 数据库 app.db，建表 users(id, name, age)
2. 插入 3 条测试数据
3. 写一个 query.py 读取并打印所有年龄 > 20 的用户
4. 运行 query.py 验证
```

预期：Cline 在 Hy3 驱动下完成 4 步动作，每步都对应一次工具调用。

### 4.4 截图 / GIF 建议

- `assets/cline-1-settings.png`：Cline Settings 面板的 `OpenAI Compatible` 配置。
- `assets/cline-2-write-hello.png`：Hy3 通过 Cline 写 `hello.js` 的截图。
- `assets/cline-3-fix-bug.gif`：Cline 跑通修 bug 全过程的 GIF（建议 ≤15s）。

---

## 5. 配置里的常见注意事项

1. **Base URL 末尾不要加 `/v1`**：Cline 会自己加，写成 `https://openrouter.ai/api/v1` 即可，写成 `https://openrouter.ai/api/v1/` 会变成 `/v1//chat/completions`。
2. **Model ID 必须是端点能识别的字符串**：`tencent/hunyuan-a13b` 仅 OpenRouter 可用；腾讯云直连是 `hunyuan-a13b`。
3. **Cline 不会自动 Retry 工具调用失败**：如果 Hy3 返回的工具参数格式不对（少见，但偶尔发生），可以在 prompt 里加一句"必须输出合法 JSON 参数"。
4. **大仓库慎开 `Use Git Diff` 默认行为**：Cline 默认每次修改都展示 diff，对 Hy3 token 消耗很大；可改用 `Apply Patch` 模式更省。
5. **Prompt Caching 字段不要勾**：Hy3 当前不缓存，Cline 勾了会多发无意义 header，导致端点 400。
6. **Cline 走 VS Code 代理设置**：如果你的 VS Code 配了 `http.proxy`，Cline 会自动继承；如果要绕过，写到 `cline.customHeaders` 里。
7. **沙箱模式与本机命令**：Cline 默认会问"是否允许执行命令"，生产环境建议在 Settings → Auto-Approve 关闭所有 `execute_command`，避免 Hy3 Agent 误删文件。

---

## 6. 验证清单

- [ ] Cline Settings 中 `Test` 按钮（如果有）或第一次对话能成功
- [ ] 4.1 写 `hello.js` 成功
- [ ] 4.2 修 `ZeroDivisionError` 成功
- [ ] 4.3 sqlite 多步任务成功
- [ ] 截图 / GIF 齐全

完成后，Cline 在 VS Code 内就完整可用 Hy3。

---

> 上一篇：[CodeBuddy / WorkBuddy × Hy3](./codebuddy-workbuddy.md) · 下一篇：[Dify × Hy3](./dify.md)
