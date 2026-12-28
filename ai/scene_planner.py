"""Scene planning engine for AI video production."""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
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
        if index == total - 1 and total >= 4:
            return "Twist"
        if index == total - 2 and total >= 4:
            return "Escalation"
        return f"Beat {index}"

    def _scene_camera(self, index: int, total: int) -> str:
        if index == 1:
            return "fast zoom in"
        if index == total:
            return "reaction zoom"
        if index == total - 1:
            return "snap push in"
        if index % 3 == 0:
            return "handheld push"
        if index % 2 == 0:
            return "pan and push"
        return "quick cut"

    def _scene_actions(self, sentence: str, index: int, total: int) -> list[str]:
        lowered = sentence.lower()
        if index == 1:
            return ["introduce setup", "point at the problem", "lean forward"]
        if index == total:
            return ["freeze for punchline", "look at camera", "shrug"]
        if index == total - 1:
            return ["hesitate", "turn back", "prepare a bad idea"]
        if any(token in lowered for token in ("panic", "wrong", "fail", "chaos", "mess", "broken")):
            return ["panic", "gesture wildly", "step back"]
        if any(token in lowered for token in ("run", "move", "go", "rush", "jump")):
            return ["move across frame", "swing arms", "quick stop"]
        if any(token in lowered for token in ("fix", "plan", "try", "build")):
            return ["test the idea", "gesture toward the fix", "nod quickly"]
        return ["animate gesture", "keep motion visible"]

    def plan(self, script: str) -> List[Dict]:
        parts = self._sentences(script)
        if not parts:
            return [
                asdict(
                    Scene(
                        index=1,
                        title="Hook",
                        description=(script or "").strip() or "Stickman setup",
                        duration_seconds=5,
                        characters=["stickman"],
                        actions=["introduce setup", "point at the problem"],
                        camera="fast zoom in",
                        beat="hook",
                    )
                )
            ]

        scenes: list[Dict] = []
        total = len(parts)
        for index, part in enumerate(parts, start=1):
            word_count = max(1, len(part.split()))
            duration_seconds = max(4, min(8, round(word_count / 3.0)))
            title = self._scene_title(index, total)
            actions = self._scene_actions(part, index, total)
            camera = self._scene_camera(index, total)
            scenes.append(
                asdict(
                    Scene(
                        index=index,
                        title=title,
                        description=part,
                        duration_seconds=duration_seconds,
                        characters=["stickman"],
                        actions=actions,
                        camera=camera,
                        beat=("hook" if index == 1 else "punchline" if index == total else "escalation"),
                    )
                )
            )
        return scenes
