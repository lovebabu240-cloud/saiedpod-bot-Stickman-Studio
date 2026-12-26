"""Production orchestration for Stickman Studio."""

from __future__ import annotations

import os
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from typing import Any, Dict

from ai.quality import QualityChecker
from ai.scene_planner import ScenePlanner
from ai.script_engine import ScriptGenerator
from ai.validators import AIValidator
from ai.voice import VoiceGenerator, VoiceProfile
from automation.video_renderer import VideoRenderer
from automation.youtube_uploader import YouTubeUploader


class ProductionOrchestrator:
    """End-to-end content pipeline for Stickman Studio."""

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
        return f"Stickman Studio: {topic[:70].strip()}".strip()

    def _build_description(self, topic: str, script: str, scene_count: int) -> str:
        timestamp = datetime.utcnow().isoformat(timespec="seconds") + "Z"
        return (
            f"Automated Stickman Studio upload about {topic}.\n\n"
            f"Scenes: {scene_count}\n"
            f"Generated: {timestamp}\n\n"
            f"Script preview:\n{script[:1000]}"
        )

    def _build_tags(self, topic: str) -> list[str]:
        base_tags = ["stickman studio", "automation", "youtube shorts"]
        topic_tags = [tag.strip().lower() for tag in topic.replace("/", " ").split() if tag.strip()]
        return list(dict.fromkeys(base_tags + topic_tags[:8]))

    def run(self, topic: str | None = None) -> Dict[str, Any]:
        topic = (topic or os.getenv("STICKMAN_TOPIC") or "daily stickman studio update").strip()

        script_packet = self.script_generator.generate_script(topic)
        script_text = script_packet.get("script") or f"Today we cover {topic}."

        validation = self.validator.validate_script(script_text)
        if not validation["valid"]:
            raise ValueError(f"Script validation failed: {validation['errors']}")

        quality = self.quality_checker.check_text(script_text)
        if not quality["passed"]:
            raise ValueError(f"Quality check failed: {quality['issues']}")

        scenes = self.scene_planner.plan(script_text)
        if not scenes:
            scenes = [
                {
                    "index": 1,
                    "description": script_text,
                    "duration_seconds": 5,
                    "characters": [],
                    "actions": [],
                }
            ]

        voice_profile = VoiceProfile(name=os.getenv("VOICE_NAME", "stickman-neutral"))
        voice_packet = self.voice_generator.generate(script_text, voice_profile)

        title = self._build_title(topic)
        description = self._build_description(topic, script_text, len(scenes))
        tags = self._build_tags(topic)

        render_result = self.renderer.render(
            title=title,
            description=description,
            scenes=scenes,
            output_name=self.renderer.make_output_name(topic),
        )

        upload_result = self.uploader.upload(
            video_path=render_result["video_path"],
            title=title,
            description=description,
            tags=tags,
            privacy_status=os.getenv("YOUTUBE_PRIVACY_STATUS", "private"),
        )

        return {
            "status": "completed",
            "topic": topic,
            "title": title,
            "description": description,
            "tags": tags,
            "script": script_text,
            "scenes": scenes,
            "voice": voice_packet,
            "render": render_result,
            "upload": upload_result,
            "quality": quality,
            "validation": validation,
        }
