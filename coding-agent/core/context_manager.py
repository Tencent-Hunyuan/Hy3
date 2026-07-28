"""上下文 token 预算管理：估算消息体积，超过阈值时做「摘要式压缩」。

设计目标（对齐 Claude Code auto-compact 思路）
-------------------------------------------
早期实现只在超预算时把早期对话整段丢弃成一个占位符 "[早期对话已折叠]"，
这是「按时间折叠」——若第 3 轮读了一个关键文件、第 20 轮才用到，折叠后
Agent 直接失忆。这正是「当前请求被裁坏 / 关键信息丢失」的根因。

改进策略（summarize_if_needed）：
1. 超预算时，先把过长的「工具结果」截断（预算主要消耗源），避免被一次
   大文件读取挤掉后面高价值的对话。
2. 守住「当前请求」：从最后一个 user 消息开始到末尾，全部原样保留，绝不
   折叠——保证模型始终看得到用户当下在问什么。
3. 中间可折叠部分不整段消失，而是压成「每轮角色 + 关键片段」的摘要，使
   模型仍知道早期发生了什么（读过哪些文件、做过哪些操作），只是丢了细节。

tokenizer 优先使用 tiktoken（cl100k_base），缺失时回退到 len(text)//4 的
启发式估算——若环境装了 tiktoken，预算即为真实分词，而非假定价。
"""
from __future__ import annotations

from typing import Optional

_KEEP_TAIL = 6
_MAX_TOOL_TOKENS = 1500  # 单个工具结果超过此上限即截断


def estimate_tokens(text: str) -> int:
    if not text:
        return 0
    try:  # 优先精确分词
        import tiktoken

        enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))
    except Exception:
        return max(1, len(text) // 4)


class ContextManager:
    def __init__(
        self, max_tokens: int = 60000, reserve: int = 8000, max_tool_tokens: int = _MAX_TOOL_TOKENS
    ) -> None:
        self.max_tokens = max_tokens
        self.reserve = reserve
        self.max_tool_tokens = max_tool_tokens

    def budget(self) -> int:
        return max(0, self.max_tokens - self.reserve)

    def over_budget(self, used: int) -> bool:
        return used > self.budget()

    def estimate_tokens_of(self, messages: list[dict]) -> int:
        return sum(estimate_tokens(m.get("content") or "") for m in messages)

    # ---- 内部压缩步骤 ----
    def _truncate_long_tool_results(self, messages: list[dict]) -> list[dict]:
        out = []
        for m in messages:
            if m.get("role") == "tool":
                content = m.get("content") or ""
                t = estimate_tokens(content)
                if t > self.max_tool_tokens:
                    snippet = content[: self.max_tool_tokens * 4]
                    truncated = t - self.max_tool_tokens
                    m = dict(m)
                    m["content"] = (
                        snippet
                        + f"\n... [工具结果过长，已截断约 {truncated} tokens]"
                    )
            out.append(m)
        return out

    @staticmethod
    def _summarize_folded(foldable: list[dict]) -> str:
        """把可折叠的多轮对话压成摘要：保留每轮角色与关键片段。"""
        lines = [
            f"[早期对话已折叠，约 {sum(estimate_tokens(m.get('content') or '') for m in foldable)} tokens，"
            "以下为各轮摘要，细节已丢失]"
        ]
        for m in foldable:
            role = m.get("role", "?")
            content = (m.get("content") or "").replace("\n", " ")
            lines.append(f"- {role}: {content[:160]}")
        return "\n".join(lines)

    def summarize_if_needed(
        self, messages: list[dict], used_tokens: Optional[int] = None
    ) -> tuple[list[dict], int]:
        used = self.estimate_tokens_of(messages) if used_tokens is None else used_tokens
        if not self.over_budget(used):
            return messages, used

        # 1) 先截断过长工具结果（预算主要消耗源），再判一次仍是否超限
        messages = self._truncate_long_tool_results(messages)

        sys_msg = messages[0] if (messages and messages[0].get("role") == "system") else None
        body = messages[1:] if sys_msg is not None else list(messages)

        # 2) 守住「当前请求」：从最后一个 user 消息起全部保留，绝不折叠
        split = len(body)
        for i in range(len(body) - 1, -1, -1):
            if body[i].get("role") == "user":
                split = i
                break
        keep_tail = body[split:]
        foldable = body[:split]

        if not foldable:
            # 仅剩 system + 当前请求就已超限（极端情况）：仅截断，不再折叠
            used2 = self.estimate_tokens_of(messages)
            return messages, used2

        # 3) 中间部分压成摘要（保留每轮角色与片段），而非整段消失
        summary = self._summarize_folded(foldable)
        folded = ([sys_msg] if sys_msg else []) + [
            {"role": "system", "content": summary}
        ] + keep_tail
        return folded, self.estimate_tokens_of(folded)
