"""A small MCP host without an LLM; useful for checking the server contract."""

from __future__ import annotations

import asyncio
import secrets
import tempfile
from pathlib import Path

from mcp import Client

from .host import create_after_approval, execute_model_proposal
from .server import build_server


async def demonstrate() -> None:
    with tempfile.TemporaryDirectory() as directory:
        secret = secrets.token_bytes(32)
        server = build_server(Path(directory), approval_secret=secret)
        async with Client(server) as client:
            tools = await client.list_tools()
            print("Tools:", [tool.name for tool in tools.tools])
            search = await execute_model_proposal(
                client, "search_course", {"query": "When is the fictional project demonstrated?"}
            )
            print("Search result:", search)
            pending = await create_after_approval(
                client, secret=secret, request_id="demo-001", student_alias="Student Example",
                topic="Project evaluation", approved_by_user=False,
            )
            print("Without approval:", pending)
            print("Database created:", (Path(directory) / "consultations.sqlite").exists())


def main() -> None:
    asyncio.run(demonstrate())


if __name__ == "__main__":
    main()
