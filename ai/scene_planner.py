"""Turn narration into short, caption-sized animated shots."""

from __future__ import annotations

import math
import re


class ScenePlanner:
    """Create a visual beat about every two seconds, preserving spoken word order."""

    WORDS_PER_SHOT = 5
    ACTIONS = ("walk", "think", "run", "point", "shock", "facepalm", "celebrate")

    @staticmethod
    def _action_for(text: str, index: int) -> str:
        value = text.lower()
        rules = (
            (("problem", "wrong", "disaster", "mistake"), "shock"),
            (("blame", "chair", "clock", "sandwich"), "facepalm"),
            (("answer", "notice", "instructions", "read"), "think"),
            (("success", "worked", "instant", "finally"), "celebrate"),
            (("rushed", "fix", "run", "quick"), "run"),
            (("plan", "confident", "easy"), "walk"),
        )
        for words, action in rules:
            if any(word in value for word in words):
                return action
        return ScenePlanner.ACTIONS[index % len(ScenePlanner.ACTIONS)]

    def plan(self, script: str) -> list[dict]:
        words = re.findall(r"\S+", (script or "").strip())
        if not words:
            return []

        # Balance the remainder across shots; avoid a final one-word caption
        # lingering for the same duration as a full narration beat.
        shot_count = max(1, math.ceil(len(words) / self.WORDS_PER_SHOT))
        base_size, remainder = divmod(len(words), shot_count)
        chunks: list[list[str]] = []
        offset = 0
        for shot_index in range(shot_count):
            count = base_size + (1 if shot_index < remainder else 0)
            chunks.append(words[offset : offset + count])
            offset += count

        scenes: list[dict] = []
        for index, chunk in enumerate(chunks, start=1):
            caption = " ".join(chunk).strip()
            punchline = index == len(chunks)
            action = "facepalm" if punchline else self._action_for(caption, index - 1)
            scenes.append(
                {
                    "index": index,
                    "title": f"Shot {index:02d}",
                    "description": caption,
                    "caption": caption,
                    "duration_seconds": 2,
                    "characters": ["main_stickman"],
                    "actions": [action],
                    "camera": "reaction_zoom" if action in {"shock", "facepalm", "celebrate"} else "follow",
                    "punchline": punchline,
                }
            )
        return scenes
