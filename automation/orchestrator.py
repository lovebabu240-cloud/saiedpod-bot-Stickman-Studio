"""Production orchestration for AI-written, word-synchronized Stickman Shorts."""

from __future__ import annotations

import os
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
    """End-to-end content pipeline with mandatory script and render quality gates."""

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
            f"Animated Stickman Studio Short about {topic}.\n\n"
            f"Scenes: {scene_count}\n"
            f"Generated: {timestamp}\n\n"
            f"Story:\n{script[:1500]}\n\n"
            "#StickmanStudio #Animation #Shorts"
        )

    def _build_tags(self, topic: str) -> list[str]:
        base_tags = ["stickman studio", "animation", "youtube shorts", "stickman comedy"]
        topic_tags = [tag.strip().lower() for tag in topic.replace("/", " ").split() if tag.strip()]
        return list(dict.fromkeys(base_tags + topic_tags[:8]))

    def _run_once(self, topic: str, dry_run: bool) -> dict[str, Any]:
        if not dry_run:
            self.uploader.validate_credentials()

        script_packet = self.script_generator.generate_script(topic)
        script_text = (script_packet.get("script") or "").strip()
        if not script_text:
            raise ValueError("Script generation returned empty content.")

        validation = self.validator.validate_script(script_text)
        if not validation["valid"]:
            raise ValueError(f"Script validation failed: {validation['errors']}")

        quality = self.quality_checker.check_text(script_text)
        if not quality["passed"]:
            raise ValueError(f"Script quality gate rejected the story: {quality['issues']}")

        scenes = self.scene_planner.plan(script_text)
        if len(scenes) < 12:
            raise ValueError(f"Scene planner produced only {len(scenes)} shots; at least 12 are required.")

        artifact_name = self.renderer.make_output_name(topic)
        voice_profile = VoiceProfile(
            name=os.getenv("VOICE_NAME", "en-US-AriaNeural"),
            language=os.getenv("VOICE_LANGUAGE", "en"),
            speed_wpm=int(os.getenv("VOICE_SPEED_WPM", "155")),
        )
        voice_path = self.output_dir / "audio" / f"{artifact_name}.wav"
        voice_packet = self.voice_generator.generate(script_text, voice_profile, output_path=voice_path)

        if voice_packet.get("status") != "generated" or voice_packet.get("provider") != "edge_tts_neural":
            raise RuntimeError(
                f"Narration generation failed or fell back to a non-neural voice: {voice_packet.get('reason', 'unknown')}"
            )

        title = str(script_packet.get("title") or self._build_title(topic))[:100]
        description = self._build_description(topic, script_text, len(scenes))
        tags = self._build_tags(topic)
        render_result = self.renderer.render(
            title=title,
            description=description,
            scenes=scenes,
            output_name=artifact_name,
            audio_path=voice_packet.get("audio_path"),
            word_timestamps=voice_packet.get("word_timestamps") or [],
        )

        render_quality = self.quality_checker.check_render(render_result, voice_packet)
        if not render_quality["passed"]:
            raise RuntimeError(
                "Pre-upload video quality gate rejected the render: "
                + ", ".join(render_quality["issues"])
            )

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
            "script_provider": script_packet.get("provider", "unknown"),
            "scenes": scenes,
            "voice": {
                **{key: value for key, value in voice_packet.items() if key != "word_timestamps"},
                "word_timestamps": voice_packet.get("word_timestamps", []),
            },
            "render": render_result,
            "render_quality": render_quality,
            "upload": upload_result,
            "quality": quality,
            "validation": validation,
        }

    def run(self, topic: str | None = None, dry_run: bool = False) -> dict[str, Any]:
        topic = (topic or os.getenv("STICKMAN_TOPIC") or "a student making a terrible homework excuse").strip()
        if not topic:
            raise ValueError("A non-empty topic is required. Set STICKMAN_TOPIC or pass --topic.")

        attempts: list[dict[str, Any]] = []
        last_error: Exception | None = None
        for attempt in range(1, 4):
            try:
                result = self._run_once(topic, dry_run=dry_run)
                result["attempts"] = attempts + [{"attempt": attempt, "status": "passed"}]
                return result
            except Exception as exc:  # pragma: no cover - external services can fail intermittently
                last_error = exc
                attempts.append({"attempt": attempt, "error": str(exc)})

        raise RuntimeError(
            f"Pipeline failed after 3 attempts. Last error: {last_error}. Attempts: {attempts}"
        )
