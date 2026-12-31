"""Turn a script into short visual beats."""

from __future__ import annotations

import re


class ScenePlanner:
    WORDS_PER_SHOT = 5

    def plan(self, script: str) -> list[dict]:
        words = re.findall(r"\S+", (script or "").strip())
        if not words:
            return []

        scenes: list[dict] = []
        for start in range(0, len(words), self.WORDS_PER_SHOT):
            chunk = words[start : start + self.WORDS_PER_SHOT]
            idx = len(scenes) + 1
            scenes.append(
                {
                    "index": idx,
                    "title": f"Shot {idx:02d}",
                    "caption": " ".join(chunk),
                    "description": " ".join(chunk),
                    "word_start": start,
                    "word_end": start + len(chunk),
                    "duration_seconds": 2,
                    "characters": ["stickman"],
                    "actions": ["think" if idx % 3 else "react"],
                }
            )
        return scenes
