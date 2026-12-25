"""Scene generation foundation for Stickman Studio.

Converts story beats into structured animation scenes.
"""

from dataclasses import dataclass, field


@dataclass
class Scene:
    title: str
    duration: int
    actions: list[str] = field(default_factory=list)


def build_scenes(story: dict) -> list[Scene]:
    scenes = []
    for beat in story.get("beats", []):
        scenes.append(Scene(title=beat, duration=5, actions=[]))
    return scenes
