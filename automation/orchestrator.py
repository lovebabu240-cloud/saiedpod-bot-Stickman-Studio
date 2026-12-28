"""Production orchestration for Stickman Studio."""

from __future__ import annotations

import math
import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ai.quality import QualityChecker
from ai.scene_planner import ScenePlanner
from ai.script_engine import ScriptGenerator
from ai.validators import AIValidator
from automation.audio_design import AudioDesigner
from automation.voice import VoiceGenerator, VoiceProfile
from automation.video_renderer import VideoRenderer
from automation.youtube_uploader import YouTubeUploader


class ProductionOrchestrator:
    """End-to-end content pipeline: script, validation, narration, render, and upload."""

    def __init__(self, output_dir: str | Path = 'artifacts') -> None:
        self.output_dir = Path(output_dir)
        self.script_generator = ScriptGenerator()
        self.scene_planner = ScenePlanner()
        self.voice_generator = VoiceGenerator()
        self.audio_designer = AudioDesigner(output_dir=self.output_dir / 'audio')
        self.quality_checker = QualityChecker()
        self.validator = AIValidator()
        self.renderer = VideoRenderer(output_dir=self.output_dir / 'videos')
        self.uploader = YouTubeUploader()

    def _build_title(self, topic: str, concept: str | None = None) -> str:
        base = (concept or topic or 'Stickman Studio').strip()
        return f'Stickman Studio: {base[:70]}'.strip()[:100]

    def _build_description(
        self,
        topic: str,
        script: str,
        scene_count: int,
        concept: str | None = None,
        angle: str | None = None,
    ) -> str:
        timestamp = datetime.now(timezone.utc).isoformat(timespec='seconds')
        return (
            f'Automated Stickman Studio video about {topic}.\n\n'
            f'Concept: {concept or topic}\n'
            f'Angle: {angle or "shorts"}\n'
            f'Scenes: {scene_count}\n'
            f'Generated: {timestamp}\n\n'
            f'Script:\n{script[:1500]}\n\n'
            '#StickmanStudio #Animation #Shorts'
        )

    def _build_tags(self, topic: str) -> list[str]:
        base_tags = ['stickman studio', 'animation', 'youtube shorts']
        topic_tags = [tag.strip().lower() for tag in topic.replace('/', ' ').split() if tag.strip()]
        return list(dict.fromkeys(base_tags + topic_tags[:8]))

    def _title_candidates(
        self,
        topic: str,
        script: str,
        scenes: list[dict[str, Any]],
        concept: str | None = None,
    ) -> list[str]:
        topic = topic.strip()
        first_scene = str((scenes[0] or {}).get('title') or 'Hook') if scenes else 'Hook'
        punch_scene = str((scenes[-1] or {}).get('title') or 'Punchline') if scenes else 'Punchline'
        lead_word = re.findall(r'\b\w+\b', script or topic)
        lead = lead_word[0].title() if lead_word else 'Stickman'
        concept_text = (concept or topic).strip()

        candidates = [
            f'{concept_text[:48]}',
            f'{lead} Goes Wrong Fast',
            f'{topic[:42].strip() or "Stickman Chaos"} - {first_scene}',
            f'{lead}: One Button, Total Chaos',
            f'{concept_text[:36]} | {punch_scene}',
            f'{lead} vs. The Worst Idea Ever',
        ]
        return [candidate.strip()[:100] for candidate in candidates if candidate.strip()]

    def _score_title(self, title: str, topic: str, script: str) -> int:
        score = 50
        lowered = title.lower()
        topic_terms = [term.lower() for term in re.findall(r'\b\w+\b', topic)[:6]]
        script_terms = [term.lower() for term in re.findall(r'\b\w+\b', script)[:12]]

        if 35 <= len(title) <= 65:
            score += 20
        elif len(title) < 25:
            score -= 10
        elif len(title) > 80:
            score -= 12

        if any(term in lowered for term in topic_terms):
            score += 15
        if any(term in lowered for term in script_terms[:5]):
            score += 8
        if any(marker in lowered for marker in ('wrong', 'chaos', 'fails', 'fail', 'worst', 'unexpected', 'bad idea')):
            score += 10
        if any(marker in lowered for marker in ('how', 'guide', 'tutorial', 'step')):
            score -= 8

        if title.count(':') or title.count('-') or title.count('|'):
            score += 4
        if title.endswith('!'):
            score += 2

        return max(0, min(score, 100))

    def _select_title(
        self,
        topic: str,
        script: str,
        scenes: list[dict[str, Any]],
        concept: str | None = None,
    ) -> tuple[str, dict[str, Any]]:
        candidates = self._title_candidates(topic, script, scenes, concept=concept)
        concept_title = (concept or '').strip()
        scored = []
        for candidate in candidates:
            score = self._score_title(candidate, topic, script)
            if concept_title and candidate == concept_title:
                score = min(100, score + 35)
            scored.append({'title': candidate, 'score': score})
        # The specific concept title is authoritative; never replace it with
        # a longer, mechanically assembled topic/scene candidate.
        scored.sort(
            key=lambda item: (
                item['title'] == concept_title if concept_title else False,
                item['score'],
                -len(item['title']),
            ),
            reverse=True,
        )
        best = scored[0] if scored else {'title': self._build_title(topic, concept), 'score': 0}
        return best['title'][:100], {'best': best, 'candidates': scored}

    def _estimate_word_duration(self, words: list[str], scene_duration: float) -> list[float]:
        if not words:
            return []
        weights: list[float] = []
        for word in words:
            weight = 1.0
            if re.search(r'[.!?]$', word):
                weight += 0.8
            elif re.search(r'[,;:]$', word):
                weight += 0.35
            if len(word) > 8:
                weight += 0.15
            weights.append(weight)

        total_weight = sum(weights) or float(len(words))
        return [scene_duration * (weight / total_weight) for weight in weights]

    def _build_caption_timeline(self, script: str, scenes: list[dict[str, Any]]) -> list[dict[str, Any]]:
        words = re.findall(r'\S+', (script or '').strip())
        if not words:
            return []

        scene_list = scenes or [{'duration_seconds': max(8.0, len(words) / 2.5)}]
        durations: list[float] = []
        for scene in scene_list:
            try:
                durations.append(max(1.0, float(scene.get('duration_seconds') or 0)))
            except (TypeError, ValueError):
                durations.append(1.0)

        total_duration = sum(durations) or max(8.0, len(words) / 2.5)
        remaining_words = len(words)
        remaining_duration = total_duration
        cursor = 0
        timeline: list[dict[str, Any]] = []

        for scene_index, duration in enumerate(durations, start=1):
            if cursor >= len(words):
                break
            if scene_index == len(durations):
                scene_words = words[cursor:]
                scene_duration = remaining_duration
            else:
                ratio = duration / remaining_duration if remaining_duration > 0 else 0
                scene_word_count = max(1, round(remaining_words * ratio))
                scene_word_count = min(scene_word_count, len(words) - cursor)
                scene_words = words[cursor : cursor + scene_word_count]
                scene_duration = duration

            cursor += len(scene_words)
            remaining_words = len(words) - cursor
            remaining_duration = max(0.0, remaining_duration - scene_duration)

            timings = self._estimate_word_duration(scene_words, scene_duration)
            current = timeline[-1]['end'] if timeline else 0.0
            for word, word_duration in zip(scene_words, timings):
                start = current
                end = current + max(0.08, word_duration)
                timeline.append({'word': word, 'start': round(start, 3), 'end': round(end, 3), 'scene': scene_index})
                current = end

        if timeline:
            total = timeline[-1]['end']
            if total > 0 and total_duration > 0:
                scale = total_duration / total
                for item in timeline:
                    item['start'] = round(item['start'] * scale, 3)
                    item['end'] = round(item['end'] * scale, 3)
        return timeline

    def _scene_quality(self, scenes: list[dict[str, Any]]) -> dict[str, Any]:
        issues: list[str] = []
        scene_packet_check = self.validator.validate_scene_packet(scenes)
        if not scene_packet_check['valid']:
            issues.extend(scene_packet_check['errors'])

        for scene in scenes or []:
            try:
                duration = float(scene.get('duration_seconds') or 0)
            except (TypeError, ValueError):
                duration = 0.0
            if duration < 2 or duration > 8:
                issues.append('scene_duration_out_of_range')
            if not scene.get('camera'):
                issues.append('missing_camera')
            if not scene.get('actions'):
                issues.append('missing_actions')
        return {'passed': not issues, 'issues': list(dict.fromkeys(issues)), 'score': max(0, 100 - len(set(issues)) * 12)}

    def _voice_profile_for_angle(self, angle: str | None) -> VoiceProfile:
        angle = (angle or '').lower()
        if any(term in angle for term in ('chaos', 'bad', 'worst', 'versus')):
            return VoiceProfile(name=os.getenv('VOICE_NAME', 'stickman-energetic'), variant='energetic')
        if any(term in angle for term in ('fast', 'joke', 'short')):
            return VoiceProfile(name=os.getenv('VOICE_NAME', 'stickman-fast'), variant='energetic')
        return VoiceProfile(name=os.getenv('VOICE_NAME', 'stickman-narrative'), variant='dramatic')

    def _normalize_bundle(self, topic: str, script_packet: dict[str, Any], *, source: str) -> dict[str, Any]:
        script_packet = dict(script_packet or {})
        topic = (topic or os.getenv('STICKMAN_TOPIC') or 'daily stickman studio update').strip()

        script_text = (script_packet.get('script') or '').strip()
        if not script_text:
            raise ValueError('Script generation returned empty content.')

        validation = self.validator.validate_script(script_text)
        if not validation.get('valid'):
            raise ValueError(f"Script story-quality validation failed: {validation.get('errors', [])}")

        quality = self.quality_checker.check_text(script_text)
        if not quality.get('passed'):
            raise ValueError(f"Script text quality failed: {quality.get('issues', [])}")

        scenes = script_packet.get('scenes') or self.scene_planner.plan(script_text)
        if not scenes:
            scenes = self.scene_planner.plan(script_text)

        scene_quality = self._scene_quality(scenes)
        if not scene_quality['passed']:
            scenes = self.scene_planner.plan(script_text or topic)
            scene_quality = self._scene_quality(scenes)
        if not scene_quality['passed']:
            raise ValueError(f'Scene quality failed: {scene_quality["issues"]}')

        title, title_meta = self._select_title(topic, script_text, scenes, concept=str(script_packet.get('concept') or ''))
        packet_quality = self.quality_checker.check_script_packet(script_packet)

        return {
            'script_packet': script_packet,
            'script_text': script_text,
            'packet_quality': packet_quality,
            'validation': validation,
            'quality': quality,
            'scenes': scenes,
            'scene_quality': scene_quality,
            'title': title,
            'title_meta': title_meta,
            'source': source,
        }

    def _fallback_script_packet(self, topic: str) -> dict[str, Any]:
        topic = (topic or os.getenv('STICKMAN_TOPIC') or 'daily stickman studio update').strip()
        base_packet = self.script_generator.generate_script(topic)
        if not isinstance(base_packet, dict):
            base_packet = {}

        script_text = (base_packet.get('script') or '').strip()
        if not script_text:
            script_text = (
                f'{topic} starts with a problem. '
                f'The stickman tries a fix. '
                f'The fix turns into chaos. '
                f'Then the punchline lands.'
            )

        scenes = base_packet.get('scenes')
        if not isinstance(scenes, list) or len(scenes) < 3:
            scenes = self.scene_planner.plan(script_text)

        packet = dict(base_packet)
        packet.update(
            {
                'topic': topic,
                'style': packet.get('style') or 'shorts',
                'title': packet.get('title') or self._build_title(topic, packet.get('concept')),
                'concept': packet.get('concept') or topic,
                'angle': packet.get('angle') or 'shorts',
                'hook': packet.get('hook') or script_text.split('.')[0].strip()[:120],
                'script': script_text,
                'scenes': scenes,
                'estimated_duration_seconds': packet.get('estimated_duration_seconds') or sum(
                    int(scene.get('duration_seconds') or 0) for scene in scenes if isinstance(scene, dict)
                ),
                'provider': packet.get('provider') or 'template',
                'status': 'generated_fallback',
            }
        )
        return packet

    def _script_attempt(self, topic: str) -> dict[str, Any]:
        script_packet = self.script_generator.generate_script(topic)
        if not isinstance(script_packet, dict):
            raise ValueError('Script generator returned invalid data.')
        if not script_packet.get('script'):
            raise ValueError('Script generator returned empty content.')
        return self._normalize_bundle(topic, script_packet, source='primary')

    def run(self, topic: str | None = None, dry_run: bool = False) -> dict[str, Any]:
        topic = (topic or os.getenv('STICKMAN_TOPIC') or 'daily stickman studio update').strip()
        if not topic:
            raise ValueError('A non-empty topic is required. Set STICKMAN_TOPIC or pass --topic.')

        if not dry_run:
            self.uploader.validate_credentials()

        attempts: list[dict[str, Any]] = []
        script_bundle: dict[str, Any] | None = None
        last_error: Exception | None = None

        for attempt in range(1, 4):
            try:
                script_bundle = self._script_attempt(topic)
                script_bundle['attempt'] = attempt
                attempts.append({'attempt': attempt, 'status': 'ok'})
                break
            except Exception as exc:  # pragma: no cover - external generation fallback
                last_error = exc
                attempts.append({'attempt': attempt, 'error': str(exc)})

        if script_bundle is None:
            fallback_packet = self._fallback_script_packet(topic)
            try:
                script_bundle = self._normalize_bundle(topic, fallback_packet, source='fallback')
            except Exception as exc:
                raise ValueError(f'Script generation failed after 3 attempts: {last_error}') from exc
            script_bundle['attempt'] = 0
            attempts.append({'attempt': 0, 'status': 'fallback'})
        else:
            script_bundle['attempt'] = script_bundle.get('attempt', 1)

        script_packet = script_bundle['script_packet']
        script_text = script_bundle['script_text']
        packet_quality = script_bundle['packet_quality']
        validation = script_bundle['validation']
        quality = script_bundle['quality']
        scenes = script_bundle['scenes']
        scene_quality = script_bundle['scene_quality']
        title = script_bundle['title']
        title_meta = script_bundle['title_meta']
        concept = str(script_packet.get('concept') or topic)
        angle = str(script_packet.get('angle') or 'shorts')

        artifact_name = self.renderer.make_output_name(topic)
        voice_profile = self._voice_profile_for_angle(angle)
        voice_path = self.output_dir / 'audio' / f'{artifact_name}.wav'
        voice_packet = self.voice_generator.generate(script_text, voice_profile, output_path=voice_path)

        if voice_packet.get('status') != 'generated':
            raise ValueError(f"Voice generation failed: {voice_packet.get('reason', 'unknown_error')}")

        scene_duration = sum(
            max(0.0, float(scene.get('duration_seconds') or 0))
            for scene in scenes
        )
        speech_duration = float(voice_packet.get('duration_seconds') or 0.0)

        # Fit scene holds to the actual Kokoro/eSpeak WAV duration. Preserve
        # every scene's 4–8 second bounds and keep a small ending hold.
        if speech_duration > 0:
            target_duration = max(25, min(40, math.ceil(speech_duration + 0.05)))
            delta = int(target_duration - round(scene_duration))
            while delta != 0:
                changed = False
                for scene in reversed(scenes):
                    current = int(scene.get('duration_seconds') or 0)
                    if delta > 0 and current < 8:
                        scene['duration_seconds'] = current + 1
                        delta -= 1
                        changed = True
                    elif delta < 0 and current > 4:
                        scene['duration_seconds'] = current - 1
                        delta += 1
                        changed = True
                    if delta == 0:
                        break
                if not changed:
                    raise ValueError('Unable to fit scene durations to synthesized speech without breaking scene limits.')
            scene_duration = sum(int(scene.get('duration_seconds') or 0) for scene in scenes)
            script_packet['scenes'] = scenes
            script_packet['estimated_duration_seconds'] = int(scene_duration)
            packet_quality = self.quality_checker.check_script_packet(script_packet)
            if not packet_quality.get('passed'):
                raise ValueError(f"Adjusted script packet quality failed: {packet_quality.get('issues', [])}")

        voice_timing = {
            'speech_duration_seconds': round(speech_duration, 3),
            'video_duration_seconds': round(scene_duration, 3),
            'music_tail_seconds': round(max(0.0, scene_duration - speech_duration), 3),
            'policy': 'scene_holds_fit_to_actual_wav',
        }

        audio_design = self.audio_designer.mix(
            voice_path=voice_packet.get('audio_path'),
            scenes=scenes,
            duration_seconds=scene_duration,
            output_name=artifact_name,
        )

        description = self._build_description(topic, script_text, len(scenes), concept=concept, angle=angle)
        tags = self._build_tags(topic)
        caption_timeline = self._build_caption_timeline(script_text, scenes)

        render_result = self.renderer.render(
            title=title,
            description=description,
            scenes=scenes,
            output_name=artifact_name,
            audio_path=audio_design.get('audio_path') or voice_packet.get('audio_path'),
            captions=caption_timeline,
        )
        render_result['width'] = 1080
        render_result['height'] = 1920

        render_quality = self.quality_checker.check_render(render_result)
        if not render_quality['passed']:
            raise ValueError(f"Render quality failed: {render_quality['issues']}")

        privacy_status = (os.getenv('YOUTUBE_PRIVACY_STATUS') or 'private').strip().lower()
        if dry_run:
            upload_result = {
                'video_id': '',
                'status': 'skipped',
                'title': title,
                'video_path': render_result['video_path'],
                'reason': 'dry_run',
            }
        else:
            upload_result = self.uploader.upload(
                video_path=render_result['video_path'],
                title=title,
                description=description,
                tags=tags,
                privacy_status=privacy_status,
            )

        pipeline_status = 'completed' if upload_result['status'] == 'uploaded' else 'rendered_upload_skipped'
        return {
            'status': pipeline_status,
            'topic': topic,
            'concept': concept,
            'angle': angle,
            'story_arc': script_packet.get('story_arc') or [],
            'logline': script_packet.get('logline') or '',
            'title': title,
            'title_meta': title_meta,
            'description': description,
            'tags': tags,
            'script': script_text,
            'scenes': scenes,
            'captions': caption_timeline,
            'voice': voice_packet,
            'voice_timing': voice_timing,
            'audio_design': audio_design,
            'render': render_result,
            'upload': upload_result,
            'quality': quality,
            'packet_quality': packet_quality,
            'scene_quality': scene_quality,
            'render_quality': render_quality,
            'validation': validation,
            'attempts': attempts,
        }
