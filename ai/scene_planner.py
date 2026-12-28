'''Scene planning engine for AI video production.'''

from __future__ import annotations

import re
from dataclasses import asdict, dataclass
from typing import Dict, List


_SENTENCE_SPLIT = re.compile(r'(?<=[.!?])\s+')


@dataclass
class Scene:
    index: int
    title: str
    description: str
    duration_seconds: int = 5
    characters: List[str] | None = None
    actions: List[str] | None = None
    camera: str = 'quick cut'
    beat: str = 'story'
    mood: str = 'neutral'
    caption: str = ''
    sfx: str = ''
    transition: str = 'cut'
    visual_focus: str = ''


class ScenePlanner:
    '''Break a script into richer animation-ready scenes.'''

    def _sentences(self, script: str) -> list[str]:
        text = ' '.join((script or '').split()).strip()
        if not text:
            return []
        parts = [part.strip() for part in _SENTENCE_SPLIT.split(text) if part.strip()]
        return parts or [text]

    def _scene_title(self, index: int, total: int) -> str:
        if index == 1:
            return 'Hook'
        if index == total:
            return 'Punchline'
        if index == total - 1 and total >= 4:
            return 'Twist'
        if index == total - 2 and total >= 4:
            return 'Escalation'
        return f'Beat {index}'

    def _scene_camera(self, index: int, total: int) -> str:
        options = ['quick cut', 'pan and push', 'reaction zoom', 'snap push in', 'handheld push']
        if index == 1:
            return 'fast zoom in'
        if index == total:
            return 'snap zoom out'
        return options[(index - 1) % len(options)]

    def _scene_actions(self, sentence: str, index: int, total: int) -> list[str]:
        lowered = sentence.lower()
        if index == 1:
            return ['introduce setup', 'point at the problem', 'lean forward']
        if index == total:
            return ['freeze for punchline', 'look at camera', 'shrug']
        if index == total - 1:
            return ['hesitate', 'turn back', 'prepare a bad idea']
        if any(token in lowered for token in ('panic', 'wrong', 'fail', 'chaos', 'mess', 'broken')):
            return ['panic', 'gesture wildly', 'step back']
        if any(token in lowered for token in ('run', 'move', 'go', 'rush', 'jump')):
            return ['move across frame', 'swing arms', 'quick stop']
        if any(token in lowered for token in ('fix', 'plan', 'try', 'build')):
            return ['test the idea', 'gesture toward the fix', 'nod quickly']
        return ['animate gesture', 'keep motion visible']

    def _scene_caption(self, sentence: str, index: int, total: int) -> str:
        sentence = sentence.strip()
        if index == 1:
            return sentence[:72]
        if index == total:
            return 'The punchline lands.'
        if len(sentence) > 72:
            return sentence[:69].rstrip() + '...'
        return sentence

    def _scene_sfx(self, index: int, total: int) -> str:
        if index == 1:
            return 'whoosh'
        if index == total:
            return 'impact'
        if index == total - 1:
            return 'record-scratch'
        if index == 2:
            return 'tap'
        return 'stutter'

    def plan(self, script: str) -> List[Dict]:
        parts = self._sentences(script)
        if not parts:
            return [
                asdict(
                    Scene(
                        index=1,
                        title='Hook',
                        description=(script or '').strip() or 'Stickman setup',
                        duration_seconds=5,
                        characters=['stickman'],
                        actions=['introduce setup', 'point at the problem'],
                        camera='fast zoom in',
                        beat='hook',
                        mood='urgent hook',
                        caption='Stickman setup',
                        sfx='whoosh',
                        transition='smash cut',
                        visual_focus='problem',
                    )
                )
            ]

        scenes: list[Dict] = []
        total = max(5, len(parts))
        while len(parts) < total:
            parts.append(parts[-1])

        for index, part in enumerate(parts[:5], start=1):
            word_count = max(1, len(part.split()))
            duration_seconds = max(4, min(8, round(word_count / 3.0) + (1 if index in (2, 3) else 0)))
            title = self._scene_title(index, 5)
            actions = self._scene_actions(part, index, 5)
            camera = self._scene_camera(index, 5)
            beat = 'hook' if index == 1 else 'punchline' if index == 5 else 'escalation' if index == 2 else 'complication' if index == 3 else 'twist'
            mood = 'urgent hook' if index == 1 else 'comic chaos' if index < 5 else 'punchline payoff'
            scenes.append(
                asdict(
                    Scene(
                        index=index,
                        title=title,
                        description=part,
                        duration_seconds=duration_seconds,
                        characters=['stickman'],
                        actions=actions,
                        camera=camera,
                        beat=beat,
                        mood=mood,
                        caption=self._scene_caption(part, index, 5),
                        sfx=self._scene_sfx(index, 5),
                        transition='smash cut' if index < 5 else 'freeze-frame',
                        visual_focus='hook' if index == 1 else 'twist' if index == 4 else 'punchline' if index == 5 else 'problem',
                    )
                )
            )
        return scenes
