# Hy3 API Examples

面向开发者的 Hy3 API 示例集合。每个示例均包含：

- **Markdown 文档**（`README.md`）：完整的请求/响应说明 + 示例输出
- **Python 脚本**（`.py`）：可直接运行的独立脚本
- **Jupyter Notebook**（`.ipynb`）：适合交互式学习和实验

---

## 示例列表

| # | 示例 | 说明 | 关键能力 |
|:---|:---|:---|:---|
| 01 | [basic-chat](01-basic-chat/) | 单轮 & 多轮对话 | 基础请求/响应解析、多轮消息管理 |
| 02 | [streaming](02-streaming/) | 流式请求 & 逐 chunk 解析 | SSE 事件流、delta 拼接、finish_reason 判断 |
| 03 | [non-streaming-vs-streaming](03-non-streaming-vs-streaming/) | 首 token 时延 & 总耗时对比 | 延迟测量、TTFT、TPS 计算 |
| 04 | [tool-calling](04-tool-calling/) | 单次调用 & 多轮工具循环 | Function Calling、工具结果回传、自动循环 |
| 05 | [reasoning-mode](05-reasoning-mode/) | 思考模式开/关对比 | reasoning_effort 参数、reasoning_content 解析 |
| 06 | [error-handling](06-error-handling/) | 超时 / 限流 / 网络错误的重试与退避 | 指数退避、状态码分类、健壮客户端封装 |

---

## 环境准备

```bash
pip install openai
```

需要有效的 Hy3 API Key。参见项目根目录 [quickstart.md](../quickstart.md) 了解如何获取。

---

## 运行方式

运行前请设置环境变量或在代码中替换 `YOUR_API_KEY`：

**方式一：环境变量**

```bash
export HY3_API_KEY="your-api-key-here"
```

**方式二：直接运行 Python 脚本**

```bash
cd examples/01-basic-chat
python basic_chat.py
```

**方式三：Jupyter Notebook**

```bash
cd examples/01-basic-chat
jupyter notebook basic_chat.ipynb
```

---

## 约定

- **Base URL**：`https://tokenhub.tencentmaas.com/v1`
- **API Key**：需自行替换为有效的 Key
- **模型名**：`hy3`
- 所有示例均为独立脚本，可直接复制使用
