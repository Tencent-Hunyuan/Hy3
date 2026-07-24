from __future__ import annotations

from typing import Annotated

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from hy3_message_assistant_mcp.core import (
    Reasoning,
    draft_replies_with_hy3 as draft_replies_core,
    extract_action_items_with_hy3 as extract_action_items_core,
    generate_inbox_digest_with_hy3 as generate_inbox_digest_core,
    triage_messages_with_hy3 as triage_messages_core,
)
from hy3_message_assistant_mcp.loaders import load_messages as load_messages_core


mcp = FastMCP("hy3-message-assistant")
server = mcp


@mcp.tool(
    description=(
        "Read local .eml, .json, .jsonl, .txt, or .md files and normalize them into a JSON message list. "
        "Use this first before the Hy3 analysis tools."
    )
)
def load_messages(
    source_path: Annotated[str, Field(description="File or directory containing local email or message data.")],
    recursive: Annotated[bool, Field(description="Whether to scan subdirectories.")] = False,
    max_messages: Annotated[int, Field(description="Maximum messages to load.", ge=1, le=500)] = 50,
    max_body_chars: Annotated[
        int,
        Field(description="Maximum body characters retained per message.", ge=200, le=100_000),
    ] = 12_000,
) -> str:
    return load_messages_core(
        source_path=source_path,
        recursive=recursive,
        max_messages=max_messages,
        max_body_chars=max_body_chars,
    )


@mcp.tool(
    description=(
        "Ask Hy3 to classify messages by category and priority, decide whether a reply is needed, "
        "and identify explicit deadlines."
    )
)
def triage_messages_with_hy3(
    messages_json: Annotated[str, Field(description="JSON returned by load_messages, or a JSON message list.")],
    user_context: Annotated[
        str,
        Field(description="Optional role, project, or preference context used to judge priority."),
    ] = "",
    categories: Annotated[
        str,
        Field(description="Comma-separated categories Hy3 may assign."),
    ] = "action_required, waiting, notification, newsletter, suspicious",
    reasoning: Annotated[
        Reasoning,
        Field(description="Hy3 reasoning effort: no_think, low, or high."),
    ] = "high",
) -> str:
    return triage_messages_core(
        messages_json=messages_json,
        user_context=user_context,
        categories=categories,
        reasoning=reasoning,
    )


@mcp.tool(
    description=(
        "Ask Hy3 to extract concrete tasks, owners, deadlines, waiting states, and unresolved questions "
        "from loaded messages."
    )
)
def extract_action_items_with_hy3(
    messages_json: Annotated[str, Field(description="JSON returned by load_messages, or a JSON message list.")],
    triage_json: Annotated[
        str,
        Field(description="Optional JSON returned by triage_messages_with_hy3."),
    ] = "",
    default_owner: Annotated[
        str,
        Field(description="Owner label used when the inbox owner is explicitly responsible."),
    ] = "me",
    reasoning: Annotated[
        Reasoning,
        Field(description="Hy3 reasoning effort: no_think, low, or high."),
    ] = "high",
) -> str:
    return extract_action_items_core(
        messages_json=messages_json,
        triage_json=triage_json,
        default_owner=default_owner,
        reasoning=reasoning,
    )


@mcp.tool(
    description=(
        "Ask Hy3 to create safe reply drafts for messages that need responses. "
        "The tool never sends messages and highlights details requiring user confirmation."
    )
)
def draft_replies_with_hy3(
    messages_json: Annotated[str, Field(description="JSON returned by load_messages, or a JSON message list.")],
    triage_json: Annotated[
        str,
        Field(description="Optional JSON returned by triage_messages_with_hy3."),
    ] = "",
    tone: Annotated[str, Field(description="Desired reply tone.")] = "professional and concise",
    language: Annotated[
        str,
        Field(description="Reply language, such as Chinese, English, or match each message."),
    ] = "match each message",
    reply_constraints: Annotated[
        str,
        Field(description="Facts, promises, wording, or topics that replies must include or avoid."),
    ] = "",
    reasoning: Annotated[
        Reasoning,
        Field(description="Hy3 reasoning effort: no_think, low, or high."),
    ] = "low",
) -> str:
    return draft_replies_core(
        messages_json=messages_json,
        triage_json=triage_json,
        tone=tone,
        language=language,
        reply_constraints=reply_constraints,
        reasoning=reasoning,
    )


@mcp.tool(
    description=(
        "Ask Hy3 to turn messages, triage results, and action items into a concise Markdown inbox digest."
    )
)
def generate_inbox_digest_with_hy3(
    messages_json: Annotated[str, Field(description="JSON returned by load_messages, or a JSON message list.")],
    triage_json: Annotated[
        str,
        Field(description="Optional JSON returned by triage_messages_with_hy3."),
    ] = "",
    action_items_json: Annotated[
        str,
        Field(description="Optional JSON returned by extract_action_items_with_hy3."),
    ] = "",
    audience: Annotated[str, Field(description="Intended reader of the digest.")] = "inbox owner",
    reasoning: Annotated[
        Reasoning,
        Field(description="Hy3 reasoning effort: no_think, low, or high."),
    ] = "low",
) -> str:
    return generate_inbox_digest_core(
        messages_json=messages_json,
        triage_json=triage_json,
        action_items_json=action_items_json,
        audience=audience,
        reasoning=reasoning,
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
