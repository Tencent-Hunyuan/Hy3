# Cursor × 腾讯混元 Hy3 接入指南

> 适用版本：Cursor ≥ 0.40（Settings → Models → OpenAI API Key + Custom OpenAI Base URL）
> 难度：⭐⭐（IDE 内部走 OpenAI 协议，配置略多于 OpenRouter）
> 协议：OpenAI Chat Completions（Custom Provider）

---

## 1. 为什么用 Cursor 跑 Hy3

Cursor 内部所有模型调用都走 **OpenAI 兼容协议 + 自定义 base URL**，因此只要 Hy3 提供 OpenAI 兼容端点（腾讯云官方、火山方舟转售、OpenRouter 转发），Cursor 都能直接当后端用。

适用场景：

- 想在 IDE 里让 Hy3 改 bug、补测试、解释大段代码。
- 团队已经为 Cursor 付费，但希望"用国产模型 + 国产数据合规"。
- 想验证 Hy3 在 **代码 / 长上下文 / 工具调用** 上的真实表现。

---

## 2. 安装与版本要求

| 项目 | 要求 |
| --- | --- |
| Cursor | ≥ 0.40，建议 0.45+（自定义模型面板已稳定） |
| 操作系统 | macOS 12+ / Windows 10+ / Ubuntu 20.04+ |
| Hy3 端点 | 任意 OpenAI 兼容端点：①腾讯云官方 ②OpenRouter ③自建代理 |
| 网络 | 客户端能访问所选端点（境内端点要保证无 GFW 阻断） |

Cursor 客户端无需额外插件，官方内置"Custom Model"能力。

---

## 3. 配置项

### 3.1 在腾讯云 / OpenRouter 拿到 base url + model name + api key

| 来源 | base URL | 鉴权 | 备注 |
| --- | --- | --- | --- |
| 腾讯云官方 | `https://hunyuan.tencent.com/v1`（具体以控制台为准） | `HUNYUAN_API_KEY` | 国内延迟最低，需实名 |
| OpenRouter | `https://openrouter.ai/api/v1` | `sk-or-v1-...` | 一份钱多家用，建议首选 |
| 自建代理 | `https://your-proxy.com/v1` | 自定义 | 注意代理要做日志脱敏 |

常见 Hy3 模型名（按你的端点文档为准）：

- `hunyuan-pro`
- `hunyuan-standard`
- `hunyuan-lite`
- `hunyuan-turbo`
- `hunyuan-functioncall`（强工具调用推荐）
- `hunyuan-code`（代码场景）

### 3.2 在 Cursor 里配置

1. 打开 Cursor → `Settings` → `Models`（旧版是 `Cursor Settings` → `Models`）。
2. 找到 `OpenAI API Key`，填入你的 Key（OpenRouter Key 或腾讯云 Key 都行）。
3. 展开 `Override OpenAI Base URL`，填入 `https://openrouter.ai/api/v1`（或你自己的代理）。
4. 点 `+ Add Custom Model`，输入 `tencent/hunyuan-a13b`（OpenRouter 模式）或 `hunyuan-pro`（腾讯云直连模式）。
5. 关闭 `Privacy Mode`（如端点在国内可保持关闭；如走境外通道，建议开启）。
6. 保存。

### 3.3 鉴权 & 协议

- Cursor 把 Key 放在本地 `~/.cursor/config.json`（macOS / Linux）或 `%APPDATA%\Cursor\config.json`（Windows）。
- 协议固定走 OpenAI `/v1/chat/completions`；**Function Calling、Tool Use、Citations 全部由 Cursor 客户端组装后再发到 base URL**，因此端点必须支持 OpenAI 新协议（Hy3 全系支持）。
- 不支持 Anthropic 协议的 `x-api-key` 头；不要把 Anthropic 专用 Key 贴进来。

---

## 4. 端到端第一次对话

### 4.1 最简单的第一次

1. 新建任意文件 `hello.py`。
2. 写一行注释：`# 实现一个二分查找函数`。
3. 选中行 → `Ctrl+K`（或 `Cmd+K`）→ 选 `Generate`。
4. 在弹窗顶部模型下拉里选 `hunyuan-a13b`（你刚加的自定义模型）。
5. 等 Hy3 输出补全，按 `Tab` 接受。

### 4.2 真实任务：让 Hy3 帮你修一个真实 bug

打开任意有 bug 的代码文件，假设：

```python
def merge_sort(arr):
    if len(arr) <= 1:
        return arr
    mid = len(arr) // 2
    left = merge_sort(arr[:mid])
    right = merge_sort(arr[mid:])
    return merge(left, right)
```

操作步骤：

1. `Ctrl+L` 打开 Chat 面板。
2. 模型下拉选 `hunyuan-pro`（建议：长文 + 推理用 Pro）。
3. 输入：

   ```text
   这段 merge_sort 缺一个 merge 函数，请补全，并解释为什么这样写是稳定的。
   ```

4. Hy3 会回复完整 `merge` 实现 + 文字解释。直接在面板里 `Apply` 即可写回文件。

### 4.3 Agent 模式跑通工具调用

1. `Ctrl+I` 打开 Composer（Agent 面板）。
2. 模型选 `hunyuan-functioncall`（或 `hunyuan-turbo`）。
3. 输入：

   ```text
   在当前目录新建一个 hello.txt，里面写"hello from hy3"。
   ```

4. Hy3 会发起工具调用 → 写文件 → 反馈结果。

> 这一步就是 issue 要求的 **"工具调用 / Agent 核心能力"** 验证。

### 4.4 截图 / GIF 建议

- `assets/cursor-1-models.png`：Models 面板里看到 `hunyuan-a13b` 已添加。
- `assets/cursor-2-inline.png`：`Ctrl+K` 补全二分查找的截图。
- `assets/cursor-3-agent.png`：Composer 让 Hy3 写文件的 GIF。

---

## 5. 配置里的常见注意事项

1. **Override Base URL 末尾不要带 `/v1/`**：Cursor 会自动补 `/v1/chat/completions`，多写会变成 `/v1//v1/...` 直接 404。
2. **自定义模型名必须与端点完全一致**：`tencent/hunyuan-a13b` 是 OpenRouter 写法；腾讯云直连是 `hunyuan-a13b` 或 `hunyuan-pro`。复制粘贴时**注意前缀**。
3. **大文件上下文要选对模型**：Cursor 一次性会把当前文件 + 引用文件塞进 prompt，超长上下文务必选 `hunyuan-pro` 或 `hunyuan-turbo`，不要选 `hunyuan-lite`（会爆 4k 上下文）。
4. **网络抖动时的 504**：如果走 OpenRouter，第一次 Composer 调用会冷启动 3-5s，耐心等；连续失败 3 次可在 `Settings → Network` 切到备用端点。
5. **Privacy Mode 关闭会上传遥测到端点**：境内合规场景建议关闭 Privacy Mode，让数据直接走腾讯云而非 Cursor 中转。
6. **不要在多台机器复用同一个 Key**：Cursor 本地存储 Key 是明文，换设备要主动 `Revoke` 旧 Key。
7. **Agent 模式写文件前先开确认**：Cursor 默认会展示 diff，手动点 `Accept`，不要一键全 Accept 防止误删。

---

## 6. 验证清单

- [ ] `Models` 面板能看到 `hunyuan-*` 模型
- [ ] `Ctrl+K` 补全成功一次
- [ ] Chat 面板补全 merge 函数成功
- [ ] Composer 模式让 Hy3 写文件成功
- [ ] 截图 / GIF 存到 `assets/`

完成后可以无缝切换到团队工作流，相当于在 Cursor 内完整使用 Hy3 的全部能力。

---

> 上一篇：[OpenRouter × Hy3](./openrouter.md) · 下一篇：[CodeBuddy / WorkBuddy × Hy3](./codebuddy-workbuddy.md)
