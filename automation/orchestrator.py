"""Production orchestration for Stickman Studio."""

from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ai.quality import QualityChecker
from ai.scene_planner import ScenePlanner
from ai.script_engine import ScriptGenerator
from ai.validators import AIValidator
from automation.voice import VoiceGenerator, VoiceProfile
from automation.video_renderer import VideoRenderer
from automation.youtube_uploader import YouTubeUploader


class ProductionOrchestrator:
    """End-to-end content pipeline: script, validation, narration, render, and upload."""

    def __init__(self, output_dir: str | Path = "artifacts") -> None:
        self.output_dir = Path(output_dir)
        self.script_generator = ScriptGenerator()
        self.scene_planner = ScenePlanner()
        self.voice_generator = VoiceGenerator()
        self.quality_checker = QualityChecker()
        self.validator = AIValidator()
        self.renderer = VideoRenderer(output_dir=self.output_dir / "videos")
        self.uploader = YouTubeUploader()

    def _build_title(self, topic: str) -> str:
        return f"Stickman Studio: {topic[:70].strip()}".strip()[:100]

    def _build_description(self, topic: str, script: str, scene_count: int) -> str:
        timestamp = datetime.now(timezone.utc).isoformat(timespec="seconds")
        return (
            f"Automated Stickman Studio video about {topic}.\n\n"
            f"Scenes: {scene_count}\n"
            f"Generated: {timestamp}\n\n"
            f"Script:\n{script[:1500]}\n\n"
            "#StickmanStudio #Animation #Shorts"
        )

    def _build_tags(self, topic: str) -> list[str]:
        base_tags = ["stickman studio", "animation", "youtube shorts"]
        topic_tags = [tag.strip().lower() for tag in topic.replace("/", " ").split() if tag.strip()]
        return list(dict.fromkeys(base_tags + topic_tags[:8]))

    def _build_caption_timeline(self, script: str, scenes: list[dict[str, Any]]) -> list[dict[str, Any]]:
        words = re.findall(r"\S+", script.strip())
        if not words:
            return []

        total_duration = 0.0
        for scene in scenes:
            try:
                total_duration += float(scene.get("duration_seconds") or 0)
            except (TypeError, ValueError):
                continue
        if total_duration <= 0:
            total_duration = max(8.0, len(words) / 2.5)

        per_word = total_duration / len(words)
        timeline: list[dict[str, Any]] = []
        current = 0.0
        for word in words:
            next_time = current + per_word
            timeline.append({
                "word": word,
                "start": round(current, 3),
                "end": round(next_time, 3),
            })
            current = next_time
        return timeline

    def run(self, topic: str | None = None, dry_run: bool = False) -> dict[str, Any]:
        topic = (topic or os.getenv("STICKMAN_TOPIC") or "daily stickman studio update").strip()
        if not topic:
            raise ValueError("A non-empty topic is required. Set STICKMAN_TOPIC or pass --topic.")

        if not dry_run:
            self.uploader.validate_credentials()

        script_packet = self.script_generator.generate_script(topic)
        packet_quality = self.quality_checker.check_script_packet(script_packet)
        if not packet_quality["passed"]:
            raise ValueError(f"Script packet failed quality checks: {packet_quality['issues']}")

        script_text = (script_packet.get("script") or "").strip()
        if not script_text:
            raise ValueError("Script generation returned empty content.")

        validation = self.validator.validate_script(script_text)
        if not validation["valid"]:
            raise ValueError(f"Script validation failed: {validation['errors']}")

        quality = self.quality_checker.check_text(script_text)
        if not quality["passed"]:
            raise ValueError(f"Quality check failed: {quality['issues']}")

        scenes = script_packet.get("scenes") or self.scene_planner.plan(script_text)
        if not scenes:
            scenes = [
                {
                    "index": 1,
                    "title": "Hook",
                    "description": script_text,
                    "duration_seconds": 5,
                    "characters": ["stickman"],
                    "actions": ["present the topic"],
                    "camera": "zoom in",
                }
            ]

        artifact_name = self.renderer.make_output_name(topic)
        voice_profile = VoiceProfile(name=os.getenv("VOICE_NAME", "stickman-neutral"))
        voice_path = self.output_dir / "audio" / f"{artifact_name}.wav"
        voice_packet = self.voice_generator.generate(script_text, voice_profile, output_path=voice_path)

        title = (script_packet.get("title") or self._build_title(topic)).strip()[:100]
        description = self._build_description(topic, script_text, len(scenes))
        tags = self._build_tags(topic)
        caption_timeline = self._build_caption_timeline(script_text, scenes)
        render_result = self.renderer.render(
            title=title,
            description=description,
            scenes=scenes,
            output_name=artifact_name,
            audio_path=voice_packet.get("audio_path"),
            captions=caption_timeline,
        )
        render_result["width"] = 1080
        render_result["height"] = 1920
        render_quality = self.quality_checker.check_render(render_result)
        if not render_quality["passed"]:
            raise ValueError(f"Render quality failed: {render_quality['issues']}")

        privacy_status = (os.getenv("YOUTUBE_PRIVACY_STATUS") or "private").strip().lower()
        if dry_run:
            upload_result = {
                "video_id": "",
                "status": "skipped",
                "title": title,
                "video_path": render_result["video_path"],
                "reason": "dry_run",
            }
        else:
            upload_result = self.uploader.upload(
                video_path=render_result["video_path"],
                title=title,
                description=description,
                tags=tags,
                privacy_status=privacy_status,
            )

        pipeline_status = "completed" if upload_result["status"] == "uploaded" else "rendered_upload_skipped"
        return {
            "status": pipeline_status,
            "topic": topic,
            "title": title,
            "description": description,
            "tags": tags,
            "script": script_text,
            "scenes": scenes,
            "captions": caption_timeline,
            "voice": voice_packet,
            "render": render_result,
            "upload": upload_result,
            "quality": quality,
            "packet_quality": packet_quality,
            "render_quality": render_quality,
            "validation": validation,
        }
