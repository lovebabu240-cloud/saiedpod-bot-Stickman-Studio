"""Scene planning engine for AI video production."""

from dataclasses import dataclass, asdict
from typing import List, Dict


@dataclass
class Scene:
    index: int
    description: str
    duration_seconds: int = 5
    characters: List[str] | None = None
    actions: List[str] | None = None


class ScenePlanner:
    def plan(self, script: str) -> List[Dict]:
        parts = [p.strip() for p in script.split(".") if p.strip()]
        scenes = []
        for index, part in enumerate(parts, start=1):
            scenes.append(asdict(Scene(index=index, description=part, characters=[], actions=[])))
        return scenes
