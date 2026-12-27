"""Turn narration into short caption beats with stable word-index spans."""

from __future__ import annotations

import math
import re


class ScenePlanner:
    """Create a visual beat every few spoken words and retain exact word positions."""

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

        shot_count = max(1, math.ceil(len(words) / self.WORDS_PER_SHOT))
        base_size, remainder = divmod(len(words), shot_count)
        scenes: list[dict] = []
        offset = 0
        for index in range(shot_count):
            count = base_size + (1 if index < remainder else 0)
            chunk = words[offset : offset + count]
            caption = " ".join(chunk).strip()
            scene_number = index + 1
            punchline = scene_number == shot_count
            action = "facepalm" if punchline else self._action_for(caption, index)
            scenes.append(
                {
                    "index": scene_number,
                    "title": f"Shot {scene_number:02d}",
                    "description": caption,
                    "caption": caption,
                    "duration_seconds": 2,
                    "word_start": offset,
                    "word_end": offset + count,
                    "characters": ["main_stickman"],
                    "actions": [action],
                    "camera": "reaction_zoom" if action in {"shock", "facepalm", "celebrate"} else "follow",
                    "punchline": punchline,
                }
            )
            offset += count
        return scenes
