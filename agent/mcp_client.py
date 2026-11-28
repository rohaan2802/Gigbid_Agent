"""Thin MCP client helper — connects to local portfolio/marketplace/workspace servers."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def server_commands() -> dict[str, dict[str, Any]]:
    py = os.getenv("PYTHON", "python")
    return {
        "portfolio": {
            "command": py,
            "args": ["-m", "mcp_servers.portfolio.server"],
            "cwd": str(ROOT),
        },
        "marketplace": {
            "command": py,
            "args": ["-m", "mcp_servers.marketplace.server"],
            "cwd": str(ROOT),
        },
        "workspace": {
            "command": py,
            "args": ["-m", "mcp_servers.workspace.server"],
            "cwd": str(ROOT),
        },
    }


async def call_tool_http_fallback(server: str, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """
    When MCP stdio isn't wired (API process), call in-process tool handlers.
    Keeps demos working without a separate MCP supervisor.
    """
    if server == "portfolio":
        from mcp_servers.portfolio import handlers as portfolio

        return await portfolio.dispatch(tool, arguments)
    if server == "marketplace":
        from mcp_servers.marketplace import handlers as marketplace

        return await marketplace.dispatch(tool, arguments)
    if server == "workspace":
        from mcp_servers.workspace import handlers as workspace

        return await workspace.dispatch(tool, arguments)
    raise ValueError(f"Unknown MCP server: {server}")


def describe_servers() -> str:
    return json.dumps(server_commands(), indent=2)
