"""Compare Hy3 with thinking disabled and enabled."""
import os
from openai import OpenAI

client = OpenAI(api_key=os.environ["HY3_API_KEY"], base_url="https://tokenhub.tencentmaas.com/v1")
question = "A number increases by 20% and then decreases by 20%. How does it compare with the original? Explain."
for mode in ("disabled", "enabled"):
    response = client.chat.completions.create(
        model="hy3", messages=[{"role": "user", "content": question}],
        extra_body={"thinking": {"type": mode}}, temperature=0.9,
    )
    message = response.choices[0].message
    print(f"[{mode}] answer:", message.content)
    reasoning = getattr(message, "reasoning_content", None)
    print(f"[{mode}] reasoning returned:", bool(reasoning))
    print(f"[{mode}] usage:", response.usage)

# Example output:
# [disabled] answer: It is 4% lower: 1.2 * 0.8 = 0.96.
# [disabled] reasoning returned: False
# [enabled] answer: It is 4% lower because the decrease applies after the increase.
# [enabled] reasoning returned: True
