# Example 5 · Reasoning Mode（思考过程开 / 关对比）

**目标**：对比 `reasoning_effort: "no_think"` 与 `"high"`，看 Hy3 的深度推理过程如何显现。

## 完整请求（Python）

```python
import os
from openai import OpenAI

client = OpenAI(
    base_url=os.getenv("HY3_BASE_URL", "http://127.0.0.1:8000/v1"),
    api_key=os.getenv("HY3_API_KEY", "EMPTY"),
)
MODEL = os.getenv("HY3_MODEL", "hy3")
QUESTION = "一个水池，甲管 6 小时注满，乙管 4 小时放空，两管齐开几小时注满？"

for mode in ("no_think", "high"):
    r = client.chat.completions.create(
        model=MODEL,
        messages=[{"role": "user", "content": QUESTION}],
        temperature=0.9,
        extra_body={"chat_template_kwargs": {"reasoning_effort": mode}},
    )
    m = r.choices[0].message
    if mode == "high" and getattr(m, "reasoning_content", None):
        print(f"[{mode}] 思考过程:\n{m.reasoning_content}\n")
    print(f"[{mode}] 回答: {m.content}\n")
```

## 响应解析

- **`no_think`（默认）**：直接回答，`message.content` 为最终回复。
- **`high`**：模型进行更深度的推理。**注意：在 TokenHub 托管端点上，思考过程不会以独立的 `reasoning_content` 字段回传**，而是体现在 `message.content` 的详尽程度上（`high` 通常会给出更完整的推导步骤与论证）。

```jsonc
// high 模式（TokenHub 不回传 reasoning_content，思考内容已融入 content）
{
  "choices": [{
    "message": {
      "role": "assistant",
      "content": "本题属于典型的进水与放水工程问题……（完整推导步骤）",
      "reasoning_content": null   // TokenHub 托管端点不返回该字段
    },
    "finish_reason": "stop"
  }]
}
```

> 注意：自建 vLLM/SGLang 部署（带 `--reasoning-parser hy_v3`）可能通过 `message.reasoning_content` 返回思考过程；TokenHub 托管端点当前仅返回最终 `content`。本示例脚本对两种情况都做了兼容（`getattr(m, "reasoning_content", None)`）。

## 示例输出

```text
[no_think] 回答: 本题属于典型的"进水管与出水管"工程问题，将水池总容量看作单位"1"，通过分别计算进水与放水的效率，求出两管齐开时的净注水效率，进而利用"时间 = 总工作量 ÷ 净效率"求解。

### 效率计算
设水池总容量为 $1$。甲管为注水管，注满需 $6$ 小时，其注水效率为：$v_{甲} = \frac{1}{6}$；乙管为放水管，放空需 $4$ 小时，其放水效率为：$v_{乙} = \frac{1}{4}$。

### 净效率求解
两管齐开时，甲注水、乙放水，实际净注水效率为两者效率之差：$v_{净} = \frac{1}{6} - \frac{1}{4} = -\frac{1}{12}$，结果为负，说明水池不仅无法注满，反而会逐渐变空。

### 结论推导
由于净效率为负，水池**永远无法注满**。

[high] 回答: 本题属于典型的"进水与放水"工程问题……（同样的完整推导，$v_{净} = -\frac{1}{12} < 0$，结论：两管齐开永远无法注满水池，实际水位会不断下降）
```

> 说明：本例在 TokenHub 托管端点运行，`high` 与 `no_think` 的回答都为完整推导，`reasoning_content` 字段为 `null`（思考已融入 `content`）。两者差异主要体现在回答的详尽与严谨程度，`high` 更适合复杂推理任务。

> 要点：复杂数学 / 代码 / 逻辑题用 `high`；追求速度、简单问答用 `no_think`。
