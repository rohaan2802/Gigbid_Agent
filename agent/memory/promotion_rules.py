"""Promote durable preferences from repeated outcomes."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from agent.memory.store import MemoryStore


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def maybe_promote(store: MemoryStore, episode: dict[str, Any]) -> dict[str, Any] | None:
    """
    If we skip the same risk flag 3+ times, promote a durable preference.
    If we win with a skill cluster 2+ times, boost that skill preference.

    Skip uses *different jobs* that share the same risk_flag — not the same job thrice.
    """
    if "created_at" not in episode:
        episode = {**episode, "created_at": _utcnow()}
    store.add_episode(episode)
    episodes = store.data.get("episodes", [])

    flag = episode.get("risk_flag")
    if flag and episode.get("decision") == "skip":
        count = sum(
            1
            for e in episodes
            if e.get("risk_flag") == flag and e.get("decision") == "skip"
        )
        if count >= 3:
            pref_id = f"avoid-{flag}"
            existing = [
                p
                for p in store.data.get("promoted", [])
                if p.get("id") == pref_id or (p.get("type") == "avoid_risk_flag" and p.get("flag") == flag)
            ]
            pref = {
                "id": pref_id,
                "kind": "preference",
                "type": "avoid_risk_flag",
                "flag": flag,
                "count": count,
                "content": f"Avoid jobs flagged '{flag}' (skipped {count}×)",
                "created_at": _utcnow(),
                "source": "promotion_rule",
            }
            if existing:
                # refresh count on existing promoted row
                with store._lock:
                    for p in store.data.get("promoted", []):
                        if p.get("id") == pref_id or (
                            p.get("type") == "avoid_risk_flag" and p.get("flag") == flag
                        ):
                            p.update(pref)
                    store.save()
            else:
                store.add_promoted(pref)
            store.set_preference(f"avoid:{flag}", True)
            return pref

    skills = episode.get("matched_skills") or []
    if episode.get("outcome") == "won" and skills:
        key = "skill:" + ",".join(sorted(skills)[:3])
        wins = sum(
            1
            for e in episodes
            if e.get("outcome") == "won"
            and set(skills[:3]) <= set(e.get("matched_skills") or [])
        )
        if wins >= 2:
            pref_id = f"prefer-{'-'.join(sorted(skills)[:3])}"
            pref = {
                "id": pref_id,
                "kind": "preference",
                "type": "prefer_skills",
                "skills": skills[:5],
                "wins": wins,
                "content": f"Prefer skills {', '.join(skills[:5])} (won {wins}×)",
                "created_at": _utcnow(),
                "source": "promotion_rule",
            }
            existing = [p for p in store.data.get("promoted", []) if p.get("id") == pref_id]
            if existing:
                with store._lock:
                    for p in store.data.get("promoted", []):
                        if p.get("id") == pref_id:
                            p.update(pref)
                    store.save()
            else:
                store.add_promoted(pref)
            store.set_preference(key, True)
            return pref

    return None
