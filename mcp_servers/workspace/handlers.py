from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from mcp_servers.common import audit

ROOT = Path(__file__).resolve().parents[2]
WORKSPACE = ROOT / "data" / "workspace"
WORKSPACE.mkdir(parents=True, exist_ok=True)


async def list_files(subdir: str = "") -> dict[str, Any]:
    base = (WORKSPACE / subdir).resolve()
    if not str(base).startswith(str(WORKSPACE.resolve())):
        return {"error": "path_escape_blocked"}
    if not base.exists():
        return {"files": []}
    files = []
    for p in base.rglob("*"):
        if p.is_file():
            files.append(str(p.relative_to(WORKSPACE)))
    return {"files": files[:200]}


async def read_file(path: str) -> dict[str, Any]:
    target = (WORKSPACE / path).resolve()
    if not str(target).startswith(str(WORKSPACE.resolve())):
        return {"error": "path_escape_blocked"}
    if not target.exists():
        return {"error": "not_found"}
    return {"path": path, "content": target.read_text(encoding="utf-8")[:20000]}


async def write_file(path: str, content: str, dry_run: bool = False) -> dict[str, Any]:
    target = (WORKSPACE / path).resolve()
    if not str(target).startswith(str(WORKSPACE.resolve())):
        return {"error": "path_escape_blocked"}
    if dry_run:
        return {"dry_run": True, "path": path, "bytes": len(content.encode("utf-8"))}
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return {"path": path, "bytes": len(content.encode("utf-8"))}


async def save_json(path: str, data: dict[str, Any], dry_run: bool = False) -> dict[str, Any]:
    return await write_file(path, json.dumps(data, indent=2), dry_run=dry_run)


async def dispatch(tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
    try:
        fn = {
            "list_files": list_files,
            "read_file": read_file,
            "write_file": write_file,
            "save_json": save_json,
        }.get(tool)
        result = await fn(**arguments) if fn else {"error": f"unknown tool {tool}"}
        audit("workspace", tool, arguments, result)
        return result
    except Exception as exc:  # noqa: BLE001
        audit("workspace", tool, arguments, error=str(exc))
        return {"error": str(exc)}
