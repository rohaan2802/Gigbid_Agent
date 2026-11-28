from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any


class MemoryStore:
    """Simple JSON-backed episodic + preference memory."""

    def __init__(self, path: Path | None = None):
        self.path = path or Path(__file__).resolve().parents[2] / "data" / "memory.json"
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self.data: dict[str, Any] = {"episodes": [], "preferences": {}, "promoted": []}
        self.load()

    def load(self) -> None:
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding="utf-8"))

    def save(self) -> None:
        with self._lock:
            self.path.write_text(json.dumps(self.data, indent=2), encoding="utf-8")

    def add_episode(self, episode: dict[str, Any]) -> None:
        with self._lock:
            self.data.setdefault("episodes", []).append(episode)
            # keep last 200
            self.data["episodes"] = self.data["episodes"][-200:]
            self.save()

    def set_preference(self, key: str, value: Any) -> None:
        with self._lock:
            self.data.setdefault("preferences", {})[key] = value
            self.save()

    def get_preference(self, key: str, default: Any = None) -> Any:
        return self.data.get("preferences", {}).get(key, default)

    def add_promoted(self, item: dict[str, Any]) -> None:
        with self._lock:
            self.data.setdefault("promoted", []).append(item)
            self.save()

    def recent_wins(self, n: int = 5) -> list[dict[str, Any]]:
        eps = [e for e in self.data.get("episodes", []) if e.get("outcome") == "won"]
        return eps[-n:]


_MEMORY: MemoryStore | None = None


def get_memory() -> MemoryStore:
    global _MEMORY
    if _MEMORY is None:
        _MEMORY = MemoryStore()
    return _MEMORY
