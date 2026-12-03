"""Host-side policy. MCP discovery does not authorize tool execution."""

from __future__ import annotations

from typing import Any

from mcp import Client

from .service import approval_token


async def execute_model_proposal(
    client: Client, tool_name: str, arguments: dict[str, Any]
) -> dict[str, Any]:
    """Allow the model to request only the read-only course search."""
    if tool_name != "search_course":
        return {"status": "blocked", "reason": "The model may use read-only tools only."}
    if set(arguments) != {"query"} or not isinstance(arguments["query"], str):
        return {"status": "invalid", "reason": "search_course requires one string query."}
    result = await client.call_tool("search_course", arguments)
    return result.structured_content or {"status": "empty"}


async def create_after_approval(
    client: Client,
    *,
    secret: bytes,
    request_id: str,
    student_alias: str,
    topic: str,
    approved_by_user: bool,
) -> dict[str, Any]:
    """Mint a token only after a trusted host event, never from model text."""
    if not approved_by_user:
        return {"status": "approval_required", "reason": "No host-side approval was recorded."}
    result = await client.call_tool(
        "create_consultation_request",
        {"request_id": request_id, "student_alias": student_alias, "topic": topic,
         "approval_token": approval_token(secret, request_id, student_alias, topic)},
    )
    return result.structured_content or {"status": "empty"}
