"""Remember published stories so the channel never posts the same one twice."""

from __future__ import annotations

import json
import os
import re
from datetime import datetime, timezone
from pathlib import Path


def normalise(title: str) -> str:
    return " ".join(re.findall(r"[a-z0-9]+", (title or "").lower()))


def history_path() -> Path:
    return Path(os.getenv("STICKMAN_HISTORY", "data/history.json"))


def load() -> list[dict]:
    path = history_path()
    if not path.exists():
        return []
    # A corrupt file must stop the run: guessing "empty" would repost old videos.
    return json.loads(path.read_text(encoding="utf-8"))


def used_titles() -> set[str]:
    return {normalise(item.get("title", "")) for item in load()}


def record(title: str, video_id: str) -> None:
    entries = load()
    entries.append({
        "title": title,
        "video_id": video_id,
        "date": datetime.now(timezone.utc).date().isoformat(),
    })
    path = history_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(entries, indent=2) + "\n", encoding="utf-8")
