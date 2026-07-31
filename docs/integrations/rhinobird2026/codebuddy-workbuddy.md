# CodeBuddy / WorkBuddy × 腾讯混元 Hy3 接入指南

> 适用版本：CodeBuddy IDE / WorkBuddy ≥ 1.20（自定义 Provider 支持 OpenAI 兼容）
> 难度：⭐⭐（配置项最齐全，可视化 UI 友好）
> 协议：OpenAI 兼容 / 自定义 Provider

---

## 1. 为什么用 CodeBuddy / WorkBuddy 跑 Hy3

CodeBuddy 是腾讯自研 AI IDE，WorkBuddy 是其桌面 Agent 形态；两者底层共享一套 **Provider 注册中心**，可以一行 JSON 接入任意 OpenAI 兼容端点。优势：

- **国产闭环**：腾讯云 + 混元 + CodeBuddy/WorkBuddy 全部同家，延迟最低、合规最简单。
- **多端复用**：IDE 内 Coding、Chat、Agent；桌面端 WorkBuddy 可同时跑"调代码 + 跑脚本 + 操作 Office/WPS"。
- **可视化 Provider 配置**：不需要改配置文件，UI 里点选即可。

---

## 2. 安装与版本要求

| 项目 | 要求 |
| --- | --- |
| CodeBuddy IDE | ≥ 1.20（更新到最新稳定版） |
| WorkBuddy | ≥ 1.20（可在 <https://www.codebuddy.cn/> 下载） |
| 系统 | Windows 10+ / macOS 11+ / Ubuntu 20.04+ |
| 鉴权 | 腾讯云 API Key（或 OpenRouter Key，或自建代理 Key） |
| 网络 | 客户端能直连 `hunyuan.tencent.com` 或你选的代理 |

---

## 3. 配置项

### 3.1 在腾讯云控制台拿到 Hy3 凭据

1. 打开 <https://console.cloud.tencent.com/hunyuan> → 开通服务 → 创建 API Key。
2. 复制 SecretId / SecretKey（**注意：腾讯云控制台是 TC3-HMAC-SHA256 签名，不是 Bearer**，需要先用 SDK 拿短期 Token；最省事的方式是直接选 OpenRouter，见下）。

> 如果不想折腾腾讯云签名，推荐走 **OpenRouter**，统一 Bearer 鉴权。

### 3.2 推荐路径：用 OpenRouter 接入 CodeBuddy

1. 打开 CodeBuddy → 左下角齿轮 → `Model Provider` → `Add Custom Provider`。
2. 填写：

   | 字段 | 值 |
   | --- | --- |
   | Provider Name | `Hy3 via OpenRouter` |
   | Base URL | `https://openrouter.ai/api/v1` |
   | API Key | `sk-or-v1-xxxx`（你自己的） |
   | Protocol | `OpenAI Compatible` |
   | Default Model | `tencent/hunyuan-a13b` |

3. 点 `Test Connection`，看到 `200 OK` 即成功。
4. 在 `Models` 列表里勾选 `hunyuan-a13b` 启用。

### 3.3 WorkBuddy 端配置

WorkBuddy 把 Provider 配置统一在 `~/.workbuddy/providers.json`：

```json
{
  "providers": {
    "hy3-openrouter": {
      "type": "openai",
      "baseUrl": "https://openrouter.ai/api/v1",
      "apiKey": "sk-or-v1-xxxx",
      "defaultHeaders": {
        "HTTP-Referer": "https://github.com/yourname/hy3-integrations",
        "X-Title": "hy3-rhinobird2026"
      },
      "models": [
        {"id": "tencent/hunyuan-a13b", "label": "Hy3 A13B"},
        {"id": "tencent/hunyuan-pro", "label": "Hy3 Pro"}
      ]
    }
  }
}
```

保存后重启 WorkBuddy，在任意对话窗口的模型下拉里就能看到 `Hy3 A13B` / `Hy3 Pro`。

### 3.4 鉴权 & 协议

- **协议**：OpenAI Chat Completions + Function Calling + Tool Calls。
- **鉴权**：`Authorization: Bearer <KEY>`。
- **特殊 header**：`HTTP-Referer` / `X-Title` 可选但建议带上（同 OpenRouter 指南）。
- **签名协议**：若直连腾讯云官方（不走 OpenRouter），需使用 TC3-HMAC-SHA256 签名，**不推荐在 IDE 客户端里手撸**——直接走 OpenRouter 或在本地起个签名的代理。

---

## 4. 端到端第一次对话

### 4.1 CodeBuddy 内的第一次补全

1. 打开 CodeBuddy → 新建文件 `demo.py`。
2. 输入：

   ```python
   # 写一个并发下载器：支持最多 5 个并发
   ```

3. 等 1-2s，看到 `Hy3 A13B` 模型标签出现在状态栏 → 灰色补全建议出现 → `Tab` 接受。

### 4.2 真实任务：让 Hy3 给你写测试

1. 选中刚才生成的 `download` 函数。
2. `Ctrl+Shift+P` → `CodeBuddy: Generate Tests`。
3. 顶部模型选 `hunyuan-pro`。
4. Hy3 会自动用 `pytest` 写一组测试样例并插入到 `test_demo.py`。

### 4.3 WorkBuddy 端：用 Hy3 跑一个真实工作流

打开 WorkBuddy 桌面应用，在对话窗口输入：

```text
请帮我做两件事：
1. 列出我 Downloads 目录下最近 7 天修改过的 .py 文件
2. 对每个文件，让 Hy3 生成一段中文摘要
```

工作流：

- WorkBuddy 调用本地工具列文件 → 把列表发给 Hy3 → Hy3 逐文件读 + 生成摘要。
- 这一路同时验证了 **工具调用** 与 **多步 Agent**。

### 4.4 CodeBuddy Composer（Agent 模式）

1. `Ctrl+I` 打开 Composer。
2. 模型选 `hunyuan-functioncall`。
3. 输入：

   ```text
   在当前仓库加一个 GitHub Actions 流水线：每次 push 跑 pytest 并上传 coverage。
   ```

4. Hy3 会自动创建 `.github/workflows/ci.yml` 并写好内容。

### 4.5 截图 / GIF

- `assets/codebuddy-1-provider.png`：Provider 配置面板看到 `hy3-openrouter` 已添加。
- `assets/codebuddy-2-inline.png`：内联补全 `并发下载器` 的截图。
- `assets/codebuddy-3-composer.png`：Composer 写 GitHub Actions 的 GIF。
- `assets/workbuddy-1-list-and-summarize.png`：WorkBuddy 跑多步 Agent 的截图。

---

## 5. 配置里的常见注意事项

1. **Base URL 不要带末尾斜杠**：`https://openrouter.ai/api/v1/` 会在拼接 `/chat/completions` 时多出一个 `/`，造成 404。
2. **Key 千万别粘到聊天里**：CodeBuddy 的输入历史会保留到本地数据库，发出去就回收不来了。
3. **模型下拉默认按英文名排序**：在 `Providers → Models` 里手动把 `Hy3 A13B` 拖到第一位，会显著提升使用频率。
4. **直连腾讯云需要签名**：上面写了强烈不推荐手写 TC3-HMAC-SHA256。如果你必须直连，**最简单的方案是用 `tencentcloud-sdk-python` 起一个本地 FastAPI 代理**（30 行代码），把签名做完再透传 OpenAI 协议。示例仓库见 `demos/hy3-bridge/`。
5. **WorkBuddy 的 `defaultHeaders` 写法**：必须是字符串键值对，不要写成 `default_headers`，配置读取对大小写敏感。
6. **Composer 在大仓库会非常慢**：Hy3 单次最大上下文有限，建议 Composer 选 `hunyuan-pro` 并勾选 `Use Repo Map` 让 CodeBuddy 先做 RAG 检索。
7. **CodeBuddy 1.20 之前版本没有可视化 Provider UI**：必须手改 `~/.codebuddy/providers.json`，配置项参考 WorkBuddy 的写法（键名一致）。

---

## 6. 验证清单

- [ ] CodeBuddy Provider 面板 `Test Connection` 返回 200
- [ ] 内联补全工作正常
- [ ] `Generate Tests` 成功生成 pytest 用例
- [ ] WorkBuddy 桌面端对话窗口下拉里能看到 `Hy3`
- [ ] Composer 让 Hy3 写 GitHub Actions 成功
- [ ] 截图 / GIF 齐全

完成后，CodeBuddy/WorkBuddy 就完整接入 Hy3，可以覆盖 90% 的日常 AI 编程 + 办公场景。

---

> 上一篇：[Cursor × Hy3](./cursor.md) · 下一篇：[Cline × Hy3](./cline.md)
