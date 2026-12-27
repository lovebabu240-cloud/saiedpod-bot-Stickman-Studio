"""Turn narration into short, caption-sized animated shots."""

from __future__ import annotations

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
        words = re.findall(r"\\S+", (script or "").strip())
        if not words:
            return []

        scenes: list[dict] = []
        chunks = [
            words[start : start + self.WORDS_PER_SHOT]
            for start in range(0, len(words), self.WORDS_PER_SHOT)
        ]
        for index, chunk in enumerate(chunks, start=1):
            caption = " ".join(chunk).strip()
            action = self._action_for(caption, index - 1)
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
                    "punchline": index == len(chunks),
                }
            )
        return scenes
