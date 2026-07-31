# Dify × 腾讯混元 Hy3 接入指南

> 适用版本：Dify ≥ 1.0（社区版 / 云版均可），支持自定义 OpenAI-API-Compatible 模型
> 难度：⭐⭐⭐（涉及 Dify 自部署 / Docker / 模型供应商配置，但都是 GUI）
> 协议：OpenAI Compatible（Function Calling 可选）

---

## 1. 为什么用 Dify 跑 Hy3

Dify 是开源的 LLM 应用平台（BaaS），把模型、Prompt、工具、知识库、Agent 编排成可视化 Workflow。

跑通 Hy3 后可以做：

- **企业知识库问答**：Dify 内挂混元 + 内网知识库 → 内网合规的智能客服。
- **可视化 Agent 工作流**：拖拽节点即可让 Hy3 串联多个工具。
- **多模型路由**：在 Dify 里同时挂多个 Hy3 变体，按场景切换 Pro / Lite。

---

## 2. 安装与版本要求

| 项目 | 要求 |
| --- | --- |
| Dify | ≥ 1.0（社区版：<https://github.com/langgenius/dify>；云版：<https://dify.ai/>） |
| 自部署依赖 | Docker 24+ / Docker Compose v2 |
| 资源 | ≥ 2 vCPU / 4 GB RAM（纯模型调用，模型跑在远端） |
| Hy3 端点 | OpenRouter / 腾讯云直连 / 自建代理（任选其一） |
| 网络 | Dify 服务能访问所选 Hy3 端点 |

---

## 3. 配置项

### 3.1 启动 Dify（社区版）

```bash
git clone https://github.com/langgenius/dify.git
cd dify/docker
cp .env.example .env
docker compose up -d
```

启动后访问 <http://localhost/install> 完成初始化。

### 3.2 在 Dify 中添加 Hy3 模型

1. 登录 Dify → 右上角头像 → `Settings` → `Model Provider`。
2. 找到 `OpenAI-API-Compatible`（不是 OpenAI 那个！），点 `Add Model`。
3. 填写：

   | 字段 | 值 |
   | --- | --- |
   | Model Type | `LLM` |
   | Model Name | `hy3-a13b`（自己起，Dify 内唯一） |
   | API Endpoint | `https://openrouter.ai/api/v1` |
   | API Key | `sk-or-v1-xxxx` |
   | Function Calling | ✅（如果走 OpenRouter 的 `tencent/hunyuan-a13b`，必须开） |
   | Vision Support | ❌（Hy3 文字模型） |
   | Stream Support | ✅ |

4. 在 `Model Name` 的下拉里**实际调用时填写** `tencent/hunyuan-a13b`（OpenRouter 模型 ID），不是上一步的 `hy3-a13b`。这个区别是 Dify 设计：上一步的 Name 是 Dify 内部别名，下游实际请求时用 Dify 默认行为。
   - 如果你只想直连腾讯云，则上一步 Model Name 填 `hunyuan-pro`，Endpoint 填 `https://hunyuan.tencent.com/v1`（具体以控制台为准）。
5. 保存。

### 3.3 在 Dify 中创建第一个 Hy3 应用

1. 顶栏 `Studio` → `Create空白应用` → 选 `Chatbot` 模板。
2. 进入应用编辑页 → 右上 `Orchestrate` 面板：
   - `Model` 选 `OpenAI-API-Compatible / hy3-a13b`。
   - 写一个 system prompt，比如：

     ```text
     你是一位严谨的中文技术写作者，回答用 markdown。
     ```

   - 调试区输入：

     ```text
     用一段话介绍腾讯混元 Hy3 的核心能力。
     ```

3. 看到流式中文答复即成功。

### 3.4 鉴权 & 协议

- Dify 会把 Key 存到 PostgreSQL（密文），不写日志。
- 协议：OpenAI `/v1/chat/completions`，支持 `stream=true` 与 `tools`。
- Function Calling：Dify 会把 Workflow 里的工具转成 `tools` 字段发给 Hy3；Hy3 全系支持。

---

## 4. 端到端第一次对话

### 4.1 第一次：单轮对话

按 3.3 步骤跑通"用一段话介绍腾讯混元 Hy3 的核心能力"。

### 4.2 真实任务：搭一个"中文合同风险点提取" Workflow

1. 进 Studio → `Create空白应用` → 选 `Workflow`。
2. 拖入节点：

   ```text
   [开始] → [LLM 节点：模型=hy3-a13b，prompt="提取下面合同中的风险点，按条目输出"] 
         → [代码执行节点：把每条风险点拆成 JSON 数组]
         → [直接回复节点：渲染成 markdown 表格]
   ```

3. LLM 节点 prompt 完整版：

   ```text
   你是一名企业法务助理。请阅读下面合同文本，输出 3-7 条风险点，每条格式为：
   【风险点】xxx
   【依据】xxx
   【建议】xxx

   合同文本：
   {{sys.query}}
   ```

4. 调试区贴一段真实合同 → 跑通 → 看到结构化输出。
5. 这一步同时验证了 **Hy3 推理 + 工具调用 + Workflow 编排**。

### 4.3 真实任务：把 Hy3 挂到知识库

1. 在 Dify 知识库上传 5-10 份企业内 PDF。
2. 创建 Chatbot → 关联知识库 → 上下文模式选 `Retrieval-Augmented Generation`。
3. 模型 `hy3-pro`（推理强）。
4. 用户问"上一季度的销售总结里最重要的风险是什么"，Hy3 会先检索知识库 → 再生成答复。

### 4.4 截图 / GIF 建议

- `assets/dify-1-provider.png`：Dify Settings → Model Provider 中看到 `hy3-a13b` 已添加。
- `assets/dify-2-chatbot.png`：Chatbot 第一次跑通的截图。
- `assets/dify-3-workflow.png`：合同风险点提取 Workflow 的截图。
- `assets/dify-4-rag.gif`：知识库问答的 GIF（可选，但加分）。

---

## 5. 配置里的常见注意事项

1. **OpenAI-API-Compatible ≠ OpenAI**：Dify 有两个供应商，看起来一样但 endpoint 不同。**必须选 OpenAI-API-Compatible**，否则 Hy3 走 OpenAI 官方会被 401。
2. **Function Calling 开关要和模型能力一致**：`hunyuan-pro` / `hunyuan-functioncall` / `hunyuan-turbo` 都可以开；`hunyuan-lite` 不建议开。
3. **Dify 1.0 之前版本没有 OpenAI-API-Compatible 模板**：要升级到 ≥ 1.0，老版本只能走反向代理。
4. **自部署 Dify 默认监听 80 端口**：如已有 Nginx 占用，先 `nginx -s stop` 或改 `.env` 里的 `NGINX_PORT`。
5. **大模型超时**：Dify 默认请求超时 60s，Hy3 首次冷启动可能超时。在 `docker-compose.yaml` 调 `NGINX_PROXY_READ_TIMEOUT=180s`。
6. **Function Calling 偶尔返回空 `arguments`**：Hy3 在 Function Calling 模式下偶发空 arguments；解决办法是 Dify Workflow 节点的 `Retry on Failure` 设为 2 次。
7. **多模型路由**：在 Dify 同一个应用里可挂多个 Hy3 变体（如 Pro + Lite），用 `If/Else` 节点按 prompt 长度路由——长 prompt 走 Pro，短 prompt 走 Lite，省钱 50%+。

---

## 6. 验证清单

- [ ] Dify Settings → Model Provider 里 `hy3-a13b` 可用
- [ ] 4.1 单轮对话成功
- [ ] 4.2 合同风险点 Workflow 跑通
- [ ] 4.3 知识库问答跑通（可选但强烈推荐）
- [ ] 截图 / GIF 齐全

完成后，Dify 内的所有应用（Chatbot / Agent / Workflow / Knowledge Base）都能直接用 Hy3。

---

> 上一篇：[Cline × Hy3](./cline.md) · 下一篇：[回到索引](./index.md)
