'''Free concept-first stickman script engine.'''

from __future__ import annotations

import math
import random
import re
from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class ConceptSpec:
    title: str
    hook: str
    angle: str
    opening: str
    ending: str


class ScriptGenerator:
    '''Generate short-form stickman scripts without paid APIs.'''

    def _topic_core(self, topic: str) -> str:
        cleaned = re.sub(r'\s+', ' ', (topic or 'stickman studio update')).strip()
        return cleaned or 'stickman studio update'

    def _keywords(self, topic: str) -> list[str]:
        stop = {
            'the', 'a', 'an', 'and', 'or', 'to', 'of', 'in', 'on', 'for', 'with', 'by', 'at', 'from', 'into',
            'about', 'update', 'daily', 'new', 'best', 'video', 'short', 'shorts', 'how', 'why', 'what', 'is',
            'are', 'this', 'that', 'these', 'those', 'my', 'your', 'our', 'their', 'too', 'very', 'more',
        }
        words = [w.lower() for w in re.findall(r'\b\w+\b', topic)]
        return [w for w in words if len(w) > 2 and w not in stop]

    def _concepts(self, topic: str) -> list[ConceptSpec]:
        topic = self._topic_core(topic)
        kws = self._keywords(topic)
        first = kws[0] if kws else topic.split()[0].lower()
        second = kws[1] if len(kws) > 1 else first

        return [
            ConceptSpec(
                title=f'{topic[:34].title()} Goes Wrong Fast',
                hook=f'What happens when {topic} goes wrong in 5 seconds?',
                angle='chaos-first',
                opening=f'The stickman spots the problem around {first} and reacts too late.',
                ending='The last fix backfires and becomes the punchline.',
            ),
            ConceptSpec(
                title=f'One Bad Idea About {topic[:24].title()}',
                hook=f'One bad idea is all it takes to ruin {topic}.',
                angle='bad-idea',
                opening=f'A tiny mistake around {second} turns the whole scene into a mess.',
                ending='The stickman freezes, looks at the camera, and loses the argument.',
            ),
            ConceptSpec(
                title=f'{topic[:30].title()} vs Total Chaos',
                hook=f'Can anyone survive this version of {topic}?',
                angle='versus-chaos',
                opening='Every quick fix makes the problem louder, messier, and harder to control.',
                ending='The final move lands, then immediately makes everything worse.',
            ),
            ConceptSpec(
                title=f'The Worst {first.title()} Fix Ever',
                hook=f'Nobody should try fixing {topic} like this.',
                angle='worst-fix',
                opening=f'The stickman builds a fix around {first}, but it starts to collapse instantly.',
                ending='The punchline lands when the fix breaks at the exact wrong moment.',
            ),
            ConceptSpec(
                title=f'{topic[:28].title()} in 30 Seconds',
                hook=f'Can {topic} be explained with one fast joke?',
                angle='fast-joke',
                opening='The story races forward, then snaps into a twist just before the end.',
                ending='The final freeze-frame makes the whole thing feel like a joke with a twist.',
            ),
        ]

    def _score_concept(self, concept: ConceptSpec, topic: str) -> int:
        score = 50
        lower = concept.title.lower() + ' ' + concept.hook.lower() + ' ' + concept.opening.lower() + ' ' + concept.ending.lower()
        topic_words = self._keywords(topic)[:4]

        if 28 <= len(concept.title) <= 60:
            score += 18
        if any(word in lower for word in topic_words):
            score += 12
        if any(marker in lower for marker in ('wrong', 'chaos', 'worst', 'bad idea', 'backfires', 'twist')):
            score += 12
        if '?' in concept.hook:
            score += 6
        if len(concept.hook) <= 55:
            score += 6
        return max(0, min(score, 100))

    def _pick_concept(self, topic: str) -> tuple[ConceptSpec, list[dict[str, Any]]]:
        scored = [
            {'title': concept.title, 'hook': concept.hook, 'angle': concept.angle, 'score': self._score_concept(concept, topic), 'concept': concept}
            for concept in self._concepts(topic)
        ]
        scored.sort(key=lambda item: (item['score'], -len(item['title'])), reverse=True)
        return scored[0]['concept'], [
            {'title': item['title'], 'hook': item['hook'], 'angle': item['angle'], 'score': item['score']}
            for item in scored
        ]

    def _scene(self, topic: str, concept: ConceptSpec, index: int, total: int) -> dict[str, Any]:
        topic = self._topic_core(topic)
        kws = self._keywords(topic)
        keyword = kws[(index - 1) % len(kws)] if kws else topic.split()[0].lower()
        camera_map = ['fast zoom in', 'pan and push', 'reaction zoom', 'snap push in', 'snap zoom out']
        beat_map = ['hook', 'escalation', 'complication', 'twist', 'punchline']
        title_map = ['Hook', 'Escalation', 'Complication', 'Twist', 'Punchline']

        opening_lines = {
            1: f'A huge {keyword} problem appears out of nowhere. The stickman freezes.',
            2: 'The quick fix looks clever, but every move makes the mess worse.',
            3: 'The plan nearly works. One tiny mistake breaks everything.',
            4: 'The twist hits hard. The stickman improvises, but it is too late.',
            5: 'The final move backfires. The punchline lands in the worst possible way.',
        }
        action_map = {
            1: ['point at the problem', 'lean forward'],
            2: ['panic', 'gesture wildly', 'step back'],
            3: ['pause', 'look for a fix', 'nod quickly'],
            4: ['freeze', 'look at camera', 'prepare a bad idea'],
            5: ['shrug', 'look at camera', 'hold the final pose'],
        }
        mood_map = {
            1: 'urgent hook',
            2: 'comic escalation',
            3: 'near miss',
            4: 'twist reveal',
            5: 'punchline payoff',
        }

        return {
            'title': title_map[index - 1] if 1 <= index <= 5 else f'Beat {index}',
            'description': opening_lines[index] + f' Visual focus: {keyword}.',
            'duration_seconds': [5, 6, 7, 7, 6][index - 1] if 1 <= index <= 5 else 6,
            'characters': ['stickman'],
            'actions': action_map[index],
            'camera': camera_map[index - 1],
            'beat': beat_map[index - 1],
            'mood': mood_map[index],
            'visual_focus': keyword,
            'caption': concept.hook if index == 1 else opening_lines[index],
            'sfx': ['whoosh', 'tap', 'stutter', 'record-scratch', 'impact'][index - 1],
            'transition': ['smash cut', 'quick pan', 'reaction hold', 'snap zoom', 'freeze-frame'][index - 1],
        }

    def _build_script(self, topic: str, concept: ConceptSpec, scenes: list[dict[str, Any]]) -> str:
        parts = [concept.hook]
        connectors = ['First', 'Then', 'Next', 'After that', 'Finally']
        for idx, scene in enumerate(scenes, start=1):
            desc = str(scene.get('description') or '').strip()
            # Visual-focus metadata belongs in the artwork, not the narration.
            desc = desc.split('Visual focus:', 1)[0].strip().rstrip('.')
            if desc:
                parts.append(f'{connectors[idx - 1]}, {desc.lower()}')
        parts.append(concept.ending)
        return ' '.join(parts)

    def _normalize_packet(self, topic: str, packet: dict[str, Any]) -> dict[str, Any]:
        topic = self._topic_core(topic)
        normalized = dict(packet or {})
        concept, ranked = self._pick_concept(topic)
        normalized.setdefault('topic', topic)
        normalized.setdefault('provider', 'template')
        normalized.setdefault('status', 'generated_fallback')
        normalized.setdefault('concept', concept.title)
        normalized.setdefault('angle', concept.angle)
        normalized.setdefault('hook', concept.hook)
        normalized.setdefault('title', concept.title[:100])

        scenes = [dict(scene) for scene in normalized.get('scenes') or [] if isinstance(scene, dict)]
        if len(scenes) < 5:
            scenes = [self._scene(topic, concept, i, 5) for i in range(1, 6)]
        else:
            scenes = scenes[:5]

        for index, scene in enumerate(scenes, start=1):
            template = self._scene(topic, concept, index, 5)
            scene.setdefault('title', template['title'])
            scene.setdefault('description', template['description'])
            scene.setdefault('duration_seconds', template['duration_seconds'])
            scene.setdefault('characters', template['characters'])
            scene.setdefault('actions', template['actions'])
            scene.setdefault('camera', template['camera'])
            scene.setdefault('beat', template['beat'])
            scene.setdefault('mood', template['mood'])
            scene.setdefault('visual_focus', template['visual_focus'])
            scene.setdefault('caption', template['caption'])
            scene.setdefault('sfx', template['sfx'])
            scene.setdefault('transition', template['transition'])
            try:
                duration = int(scene.get('duration_seconds') or 0)
            except (TypeError, ValueError):
                duration = 0
            scene['duration_seconds'] = max(4, min(8, duration or template['duration_seconds']))

        estimated = sum(int(scene.get('duration_seconds') or 0) for scene in scenes)
        if estimated < 28:
            bump = math.ceil((28 - estimated) / max(1, len(scenes)))
            for scene in scenes:
                scene['duration_seconds'] = min(8, int(scene['duration_seconds']) + bump)
            estimated = sum(int(scene.get('duration_seconds') or 0) for scene in scenes)
        if estimated > 40:
            for scene in scenes:
                scene['duration_seconds'] = max(4, int(scene['duration_seconds']) - 1)
            estimated = sum(int(scene.get('duration_seconds') or 0) for scene in scenes)

        script = str(normalized.get('script') or '').strip()
        if len(re.findall(r'\b\w+\b', script)) < 55:
            script = self._build_script(topic, concept, scenes)

        normalized['scenes'] = scenes
        normalized['script'] = script
        normalized['estimated_duration_seconds'] = int(estimated)
        normalized['ranked_concepts'] = ranked
        return normalized

    def _fallback_packet(self, topic: str) -> dict[str, Any]:
        concept, ranked = self._pick_concept(topic)
        scenes = [self._scene(topic, concept, i, 5) for i in range(1, 6)]
        script = self._build_script(topic, concept, scenes)
        return {
            'topic': topic,
            'style': 'shorts',
            'title': concept.title,
            'concept': concept.title,
            'angle': concept.angle,
            'hook': concept.hook,
            'script': script,
            'scenes': scenes,
            'estimated_duration_seconds': sum(scene['duration_seconds'] for scene in scenes),
            'provider': 'template',
            'status': 'generated_fallback',
            'ranked_concepts': ranked,
        }

    def generate_script(self, topic: str, style: str = 'shorts') -> dict[str, Any]:
        topic = self._topic_core(topic)
        packet = self._fallback_packet(topic)
        packet['style'] = style or 'shorts'
        return self._normalize_packet(topic, packet)
, '', desc, flags=re.IGNORECASE).strip().rstrip('.')
            parts.append(f'{connectors[idx - 1]}, {desc.lower()}')
        parts.append(concept.ending)
        return ' '.join(parts)

    def _normalize_packet(self, topic: str, packet: dict[str, Any]) -> dict[str, Any]:
        topic = self._topic_core(topic)
        normalized = dict(packet or {})
        concept, ranked = self._pick_concept(topic)
        normalized.setdefault('topic', topic)
        normalized.setdefault('provider', 'template')
        normalized.setdefault('status', 'generated_fallback')
        normalized.setdefault('concept', concept.title)
        normalized.setdefault('angle', concept.angle)
        normalized.setdefault('hook', concept.hook)
        normalized.setdefault('title', concept.title[:100])

        scenes = [dict(scene) for scene in normalized.get('scenes') or [] if isinstance(scene, dict)]
        if len(scenes) < 5:
            scenes = [self._scene(topic, concept, i, 5) for i in range(1, 6)]
        else:
            scenes = scenes[:5]

        for index, scene in enumerate(scenes, start=1):
            template = self._scene(topic, concept, index, 5)
            scene.setdefault('title', template['title'])
            scene.setdefault('description', template['description'])
            scene.setdefault('duration_seconds', template['duration_seconds'])
            scene.setdefault('characters', template['characters'])
            scene.setdefault('actions', template['actions'])
            scene.setdefault('camera', template['camera'])
            scene.setdefault('beat', template['beat'])
            scene.setdefault('mood', template['mood'])
            scene.setdefault('visual_focus', template['visual_focus'])
            scene.setdefault('caption', template['caption'])
            scene.setdefault('sfx', template['sfx'])
            scene.setdefault('transition', template['transition'])
            try:
                duration = int(scene.get('duration_seconds') or 0)
            except (TypeError, ValueError):
                duration = 0
            scene['duration_seconds'] = max(4, min(8, duration or template['duration_seconds']))

        estimated = sum(int(scene.get('duration_seconds') or 0) for scene in scenes)
        if estimated < 28:
            bump = math.ceil((28 - estimated) / max(1, len(scenes)))
            for scene in scenes:
                scene['duration_seconds'] = min(8, int(scene['duration_seconds']) + bump)
            estimated = sum(int(scene.get('duration_seconds') or 0) for scene in scenes)
        if estimated > 40:
            for scene in scenes:
                scene['duration_seconds'] = max(4, int(scene['duration_seconds']) - 1)
            estimated = sum(int(scene.get('duration_seconds') or 0) for scene in scenes)

        script = str(normalized.get('script') or '').strip()
        if len(re.findall(r'\b\w+\b', script)) < 55:
            script = self._build_script(topic, concept, scenes)

        normalized['scenes'] = scenes
        normalized['script'] = script
        normalized['estimated_duration_seconds'] = int(estimated)
        normalized['ranked_concepts'] = ranked
        return normalized

    def _fallback_packet(self, topic: str) -> dict[str, Any]:
        concept, ranked = self._pick_concept(topic)
        scenes = [self._scene(topic, concept, i, 5) for i in range(1, 6)]
        script = self._build_script(topic, concept, scenes)
        return {
            'topic': topic,
            'style': 'shorts',
            'title': concept.title,
            'concept': concept.title,
            'angle': concept.angle,
            'hook': concept.hook,
            'script': script,
            'scenes': scenes,
            'estimated_duration_seconds': sum(scene['duration_seconds'] for scene in scenes),
            'provider': 'template',
            'status': 'generated_fallback',
            'ranked_concepts': ranked,
        }

    def generate_script(self, topic: str, style: str = 'shorts') -> dict[str, Any]:
        topic = self._topic_core(topic)
        packet = self._fallback_packet(topic)
        packet['style'] = style or 'shorts'
        return self._normalize_packet(topic, packet)
