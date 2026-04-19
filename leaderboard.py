# leaderboard.py
# Handles reading and writing the leaderboard to a JSON file.

import json
import os
from settings import LEADERBOARD_FILE, TOP_N


def load_scores() -> list[dict]:
    """Load the leaderboard from disk.  Returns a list of dicts sorted by score desc."""
    if not os.path.exists(LEADERBOARD_FILE):
        return []
    try:
        with open(LEADERBOARD_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        # Validate structure
        if isinstance(data, list):
            return sorted(data, key=lambda e: e.get("score", 0), reverse=True)
    except (json.JSONDecodeError, OSError):
        pass
    return []


def save_score(nickname: str, score: int) -> list[dict]:
    """Add a new entry and persist the top-N scores.  Returns the updated list."""
    scores = load_scores()
    scores.append({"nickname": nickname.strip() or "Anonymous", "score": score})
    scores.sort(key=lambda e: e["score"], reverse=True)
    scores = scores[:TOP_N]          # keep only top N entries
    try:
        with open(LEADERBOARD_FILE, "w", encoding="utf-8") as f:
            json.dump(scores, f, indent=2, ensure_ascii=False)
    except OSError as exc:
        print(f"[Leaderboard] Could not save scores: {exc}")
    return scores


def get_personal_best(nickname: str) -> int:
    """Return the highest score for *nickname* (case-insensitive), or 0."""
    name_lower = nickname.strip().lower()
    best = 0
    for entry in load_scores():
        if entry.get("nickname", "").lower() == name_lower:
            best = max(best, entry.get("score", 0))
    return best
