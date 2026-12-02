"""Workspace MCP — sandboxed file tools under data/workspace."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from mcp_servers.workspace import handlers

mcp = FastMCP("gigbid-workspace")


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
async def list_files(subdir: str = "") -> dict:
    return await handlers.list_files(subdir)


@mcp.tool(annotations={"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False})
async def read_file(path: str) -> dict:
    return await handlers.read_file(path)


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": True, "idempotentHint": True, "openWorldHint": False})
async def write_file(path: str, content: str, dry_run: bool = False) -> dict:
    return await handlers.write_file(path, content, dry_run=dry_run)


@mcp.tool(annotations={"readOnlyHint": False, "destructiveHint": True, "idempotentHint": True, "openWorldHint": False})
async def save_json(path: str, data: dict, dry_run: bool = False) -> dict:
    return await handlers.save_json(path, data, dry_run=dry_run)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
