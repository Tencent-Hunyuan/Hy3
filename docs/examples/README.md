# Hy3 API Examples

6 个独立、可直接运行的示例，配合 [`../quickstart.md`](../quickstart.md) 使用。

## 统一配置（所有示例通用）

所有脚本读取以下环境变量，无需改代码即可在本地 / 云端切换：

```bash
export HY3_BASE_URL="http://127.0.0.1:8000/v1"   # 本地 vLLM/SGLang
export HY3_API_KEY="EMPTY"                        # 云端填你的密钥
export HY3_MODEL="hy3"
```

安装依赖：`pip install -r ../requirements.txt`

## 示例清单

| 文件 | 能力 | 关键参数 |
|---|---|---|
| [basic_chat.py](./basic_chat.py) | 单轮 / 多轮对话 | `messages` 历史维护 |
| [streaming.py](./streaming.py) | 流式 + 逐 chunk | `stream=True`，解析 `delta.content` |
| [latency_compare.py](./latency_compare.py) | 首 token 时延 / 总耗时 | 对比 `stream` 开关 |
| [tool_calling.py](./tool_calling.py) | 一次调用 + 多轮工具循环 | `tools` + `role:tool` 回传 |
| [reasoning_mode.py](./reasoning_mode.py) | 思考开 / 关对比 | `reasoning_effort: no_think/high` |
| [error_handling.py](./error_handling.py) | 超时 / 限流 / 网络错误重试 | 指数退避 + 抖动 |

每个示例均有同名 `.md` 文档，含**完整请求 + 响应解析 + 示例输出**。

## 运行

```bash
python basic_chat.py
python streaming.py
python latency_compare.py
python tool_calling.py       # 需服务端开启工具解析
python reasoning_mode.py
python error_handling.py
```

> 工具调用示例依赖服务端启动参数：`--tool-call-parser hy_v3 --reasoning-parser hy_v3 --enable-auto-tool-choice`（详见仓库 README Deployment 章节）。
