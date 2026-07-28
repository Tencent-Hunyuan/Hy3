import json
import os
import sys

from openai import OpenAI


sys.stdout.reconfigure(encoding="utf-8")


BASE_URL = os.getenv("HY3_BASE_URL", "https://tokenhub.tencentmaas.com/v1")
MODEL = os.getenv("HY3_MODEL", "hy3")
API_KEY = os.getenv("HY3_API_KEY") or os.getenv("TOKENHUB_API_KEY")
MAX_TOOL_ROUNDS = 5


if not API_KEY:
    raise RuntimeError("Set HY3_API_KEY or TOKENHUB_API_KEY before running this example.")


client = OpenAI(api_key=API_KEY, base_url=BASE_URL)


def get_order_status(order_id: str) -> dict:
    orders = {
        "A1001": {"status": "shipped", "carrier": "SF Express", "eta": "tomorrow"},
        "A1002": {"status": "processing", "carrier": None, "eta": "in two days"},
    }
    return orders.get(order_id, {"status": "not_found"})


tools = [
    {
        "type": "function",
        "function": {
            "name": "get_order_status",
            "description": "Get the delivery status for an order id.",
            "parameters": {
                "type": "object",
                "properties": {
                    "order_id": {
                        "type": "string",
                        "description": "Order id, for example A1001.",
                    }
                },
                "required": ["order_id"],
                "additionalProperties": False,
            },
        },
    }
]

messages = [
    {"role": "system", "content": "You are a customer support assistant."},
    {"role": "user", "content": "Where are orders A1001 and A1002?"},
]

for round_number in range(1, MAX_TOOL_ROUNDS + 1):
    response = client.chat.completions.create(
        model=MODEL,
        messages=messages,
        tools=tools,
        tool_choice="auto",
        temperature=0.2,
        extra_body={"reasoning_effort": "high"},
    )

    assistant_message = response.choices[0].message
    print(f"\nround {round_number} finish_reason:", response.choices[0].finish_reason)
    print("usage:", response.usage)
    messages.append(assistant_message.model_dump(exclude_none=True))

    if not assistant_message.tool_calls:
        print("final answer:")
        print(assistant_message.content)
        break

    print("tool_calls:", assistant_message.tool_calls)
    for tool_call in assistant_message.tool_calls:
        if tool_call.function.name == "get_order_status":
            args = json.loads(tool_call.function.arguments)
            result = get_order_status(args["order_id"])
        else:
            result = {"error": f"Unknown tool: {tool_call.function.name}"}

        print(f"tool result for {tool_call.id}:", result)
        messages.append(
            {
                "role": "tool",
                "tool_call_id": tool_call.id,
                "content": json.dumps(result, ensure_ascii=False),
            }
        )
else:
    raise RuntimeError(f"Model did not finish after {MAX_TOOL_ROUNDS} tool rounds.")
