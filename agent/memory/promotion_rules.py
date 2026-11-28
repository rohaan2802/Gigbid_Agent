"""Promote durable preferences from repeated outcomes."""

from __future__ import annotations

from typing import Any

from agent.memory.store import MemoryStore


def maybe_promote(store: MemoryStore, episode: dict[str, Any]) -> dict[str, Any] | None:
    """
    If we skip the same risk flag 3+ times, promote a durable preference.
    If we win with a skill cluster 2+ times, boost that skill preference.
    """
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
            pref = {"type": "avoid_risk_flag", "flag": flag, "count": count}
            store.add_promoted(pref)
            store.set_preference(f"avoid:{flag}", True)
            return pref

    skills = episode.get("matched_skills") or []
    if episode.get("outcome") == "won" and skills:
        key = "skill:" + ",".join(sorted(skills)[:3])
        wins = sum(1 for e in episodes if e.get("outcome") == "won" and set(skills[:3]) <= set(e.get("matched_skills") or []))
        if wins >= 2:
            pref = {"type": "prefer_skills", "skills": skills[:5], "wins": wins}
            store.add_promoted(pref)
            store.set_preference(key, True)
            return pref

    return None
