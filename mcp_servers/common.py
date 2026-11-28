from __future__ import annotations

import json
import threading
import time
import uuid
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
AUDIT_PATH = ROOT / "data" / "mcp_audit.jsonl"
_lock = threading.Lock()


def audit(server: str, tool: str, arguments: dict[str, Any], result: dict[str, Any] | None = None, error: str | None = None) -> None:
    AUDIT_PATH.parent.mkdir(parents=True, exist_ok=True)
    entry = {
        "ts": time.time(),
        "server": server,
        "tool": tool,
        "arguments": arguments,
        "result_keys": list((result or {}).keys()),
        "error": error,
        "id": uuid.uuid4().hex[:10],
    }
    with _lock:
        with AUDIT_PATH.open("a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")


IDEMPOTENCY: dict[str, dict[str, Any]] = {}
