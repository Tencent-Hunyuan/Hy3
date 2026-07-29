# Hy3 API Examples

六个示例均可独立运行，并共享 `common.py` 中的环境配置、响应兼容解析和有限重试策略。

```bash
python -m pip install -r examples/api/requirements.txt

# 真实 TokenHub
export HY3_API_KEY='...'
export HY3_BASE_URL='https://tokenhub.tencentmaas.com/v1'
export HY3_MODEL='hy3'
python examples/api/01_basic_chat.py

# 无 Key 的离线回放
python examples/api/01_basic_chat.py --demo
```

| 编号 | 示例 | 重点 |
|---|---|---|
| 01 | [基础对话](01_basic_chat.md) | 单轮、多轮、结束原因和 token 用量 |
| 02 | [流式输出](02_streaming.md) | 空 delta、内容 chunk、usage 尾块 |
| 03 | [时延比较](03_latency_compare.md) | TTFT 与总耗时采用同一请求 |
| 04 | [工具调用](04_tool_calling.md) | 白名单、参数校验、有界多轮循环 |
| 05 | [思考模式](05_reasoning_mode.md) | `thinking` 与 `reasoning_effort` |
| 06 | [错误重试](06_error_handling_retry.md) | `Retry-After`、指数退避和总预算 |

## 验证

```bash
python -m pip install -r examples/api/requirements-dev.txt
ruff check examples/api
ruff format --check examples/api
python -m compileall -q examples/api
pytest -q examples/api/tests
```

离线回放只验证请求构造、响应解析和控制流，不等于真实模型调用。真实验证需要
`HY3_API_KEY`，并应在 PR 中记录脱敏后的运行日期、地域和模型 ID。

2026-07-29 的真实 TokenHub 脱敏结果见 [LIVE_VALIDATION.md](LIVE_VALIDATION.md)。
