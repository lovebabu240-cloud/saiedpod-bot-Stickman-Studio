"""Production orchestration for AI-written, word-synchronized Stickman Shorts."""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

from ai.quality import QualityChecker
from ai.scene_planner import ScenePlanner
from ai.script_engine import ScriptGenerator
from automation.video_renderer import VideoRenderer
from automation.voice import VoiceGenerator, VoiceProfile
from automation.youtube_uploader import YouTubeUploader


class ProductionOrchestrator:
    """End-to-end content pipeline with mandatory script and render quality gates."""

    def __init__(self, output_dir: str | Path = "artifacts") -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.script_generator = ScriptGenerator()
        self.quality_checker = QualityChecker()
        self.scene_planner = ScenePlanner()
        self.voice_generator = VoiceGenerator()
        self.renderer = VideoRenderer(output_dir=self.output_dir / "videos")
        self.uploader = YouTubeUploader()

    def _build_title(self, topic: str, script_title: str | None = None) -> str:
        topic = topic.strip().rstrip(".")
        base = script_title.strip() if script_title else f"Stickman: {topic[:60]}"
        return base[:95]

    def _build_description(self, topic: str, title: str, scene_count: int) -> str:
        cleaned_topic = topic.strip().rstrip(".")
        return (
            f"{title}\n\n"
            f"A fast stickman comedy Short about {cleaned_topic}.\n"
            f"A hook, rising chaos, and a clean payoff in a vertical YouTube Short.\n\n"
            "Subscribe for more daily stickman stories, captions, and animated chaos.\n\n"
            "#shorts #stickman #animation #comedy"
        )

    def _build_tags(self, topic: str) -> list[str]:
        base_tags = [
            "stickman animation",
            "youtube shorts",
            "shorts comedy",
            "animated story",
            "stickman comedy",
        ]
        topic_tags = [tag.strip().lower() for tag in topic.replace("/", " ").split() if tag.strip()]
        cleaned = [re.sub(r"[^a-z0-9]+", "", tag) for tag in topic_tags]
        cleaned = [tag for tag in cleaned if tag]
        return list(dict.fromkeys(base_tags + cleaned[:8]))

    @staticmethod
    def _has_youtube_secrets() -> bool:
        return all(
            (os.getenv(name) or "").strip()
            for name in ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN")
        )

    def _run_once(self, topic: str, dry_run: bool) -> dict[str, Any]:
        script_packet = self.script_generator.generate_script(topic, style="shorts")
        script_text = script_packet["script"]

        quality = self.quality_checker.check_text(script_text)
        if not quality["passed"]:
            raise ValueError(f"Script quality gate rejected the story: {quality['issues']}")

        scenes = self.scene_planner.plan(script_text)
        if len(scenes) < 12:
            raise ValueError(f"Scene planner produced only {len(scenes)} shots; at least 12 are required.")
        if not any(scene.get("is_final") for scene in scenes):
            raise ValueError("Scene planner did not produce a final ending scene.")

        artifact_name = self.renderer.make_output_name(topic)
        voice_profile = VoiceProfile(
            name=os.getenv("VOICE_NAME", "en-US-AriaNeural"),
            language=os.getenv("VOICE_LANGUAGE", "en"),
            speed_wpm=int(os.getenv("VOICE_SPEED_WPM", "155")),
        )
        voice_path = self.output_dir / "audio" / f"{artifact_name}.wav"
        voice_packet = self.voice_generator.generate(script_text, voice_profile, output_path=voice_path)

        if voice_packet.get("status") not in {"generated", "generated_fallback"}:
            raise RuntimeError(f"Narration generation failed: {voice_packet.get('reason', 'unknown')}")

        title = self._build_title(topic, str(script_packet.get("title") or ""))
        description = self._build_description(topic, title, len(scenes))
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
                "Pre-upload video quality gate rejected the render: " + ", ".join(render_quality["issues"])
            )

        privacy_status = (os.getenv("YOUTUBE_PRIVACY_STATUS") or "public").strip().lower()
        if privacy_status not in {"private", "unlisted", "public"}:
            privacy_status = "public"

        expected_channel_id = (os.getenv("YOUTUBE_CHANNEL_ID") or "").strip() or None
        if dry_run:
            upload_result = {"status": "skipped", "privacy_status": privacy_status, "reason": "dry_run"}
        elif self._has_youtube_secrets():
            upload_result = self.uploader.upload(
                video_path=render_result["video_path"],
                title=title,
                description=description,
                tags=tags,
                privacy_status=privacy_status,
                expected_channel_id=expected_channel_id,
            )
        else:
            upload_result = {
                "status": "skipped",
                "privacy_status": privacy_status,
                "reason": "missing_youtube_secrets",
            }

        validation = self.quality_checker.check_text(script_text)
        return {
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

        raise RuntimeError(f"Pipeline failed after 3 attempts. Last error: {last_error}. Attempts: {attempts}")
