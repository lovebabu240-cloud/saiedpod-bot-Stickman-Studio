"""Scene planning engine for AI video production."""

from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from typing import Dict, List


_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+")


@dataclass
class Scene:
    index: int
    title: str
    description: str
    duration_seconds: int = 5
    characters: List[str] | None = None
    actions: List[str] | None = None
    camera: str = "quick cut"
    beat: str = "story"


class ScenePlanner:
    """Break a script into richer animation-ready scenes."""

    def _sentences(self, script: str) -> list[str]:
        text = " ".join((script or "").split()).strip()
        if not text:
            return []
        parts = [part.strip() for part in _SENTENCE_SPLIT.split(text) if part.strip()]
        return parts or [text]

    def _scene_title(self, index: int, total: int) -> str:
        if index == 1:
            return "Hook"
        if index == total:
            return "Punchline"
        if index == total - 1 and total >= 3:
            return "Escalation"
        return f"Beat {index}"

    def _scene_camera(self, index: int, total: int) -> str:
        if index == 1:
            return "fast zoom in"
        if index == total:
            return "reaction zoom"
        if index % 2 == 0:
            return "pan and push"
        return "quick cut"

    def _scene_actions(self, sentence: str, index: int, total: int) -> list[str]:
        actions = ["animate gesture", "keep motion visible"]
        lowered = sentence.lower()
        if index == 1:
            actions = ["introduce setup", "point at the problem"]
        elif index == total:
            actions = ["freeze for punchline", "look at camera"]
        elif "panic" in lowered or "wrong" in lowered or "fail" in lowered:
            actions = ["panic", "gesture wildly"]
        elif "run" in lowered or "move" in lowered or "go" in lowered:
            actions = ["move across frame", "swing arms"]
        return actions

    def plan(self, script: str) -> List[Dict]:
        parts = self._sentences(script)
        if not parts:
            return [
                asdict(
                    Scene(
                        index=1,
                        title="Hook",
                        description=(script or "").strip() or "Stickman setup",
                        duration_seconds=4,
                        characters=["stickman"],
                        actions=["introduce setup"],
                        camera="fast zoom in",
                        beat="hook",
                    )
                )
            ]

        scenes: list[Dict] = []
        total = len(parts)
        for index, part in enumerate(parts, start=1):
            word_count = max(1, len(part.split()))
            duration_seconds = max(3, min(8, round(word_count / 3.0)))
            title = self._scene_title(index, total)
            scenes.append(
                asdict(
                    Scene(
                        index=index,
                        title=title,
                        description=part,
                        duration_seconds=duration_seconds,
                        characters=["stickman"],
                        actions=self._scene_actions(part, index, total),
                        camera=self._scene_camera(index, total),
                        beat=("hook" if index == 1 else "punchline" if index == total else "escalation"),
                    )
                )
            )
        return scenes
