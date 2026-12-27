"""Pre-upload script and rendered-video quality gates."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any


class QualityChecker:
    """Reject weak scripts and Shorts without real word-level audio alignment."""

    def __init__(self, min_length: int = 20):
        self.min_length = min_length

    def check_text(self, text: str) -> dict[str, Any]:
        text = (text or "").strip()
        issues: list[str] = []
        words = re.findall(r"\b[\w'-]+\b", text)

        if len(text) < self.min_length:
            issues.append("content_too_short")
        if not 70 <= len(words) <= 100:
            issues.append("script_outside_70_to_100_words")
        opening = " ".join(words[:12])
        if "?" not in text[:100] and not re.search(r"\b(look|wait|imagine)\b", opening, re.I):
            issues.append("weak_opening_hook")
        if not re.search(r"\b(real problem|the twist)\??", text, re.I):
            issues.append("missing_twist_or_payoff")

        return {
            "passed": not issues,
            "issues": issues,
            "word_count": len(words),
            "score": max(0, 100 - (len(issues) * 25)),
        }

    def check_render(self, render: dict[str, Any], voice: dict[str, Any] | None = None) -> dict[str, Any]:
        issues: list[str] = []
        width = int(render.get("width") or 0)
        height = int(render.get("height") or 0)
        fps = float(render.get("fps") or 0)
        duration = float(render.get("duration_seconds") or 0)
        scene_count = int(render.get("scene_count") or 0)
        static_ratio = float(render.get("static_ratio", 1.0))
        video_path = Path(str(render.get("video_path") or ""))

        if (width, height) != (1080, 1920):
            issues.append("render_not_full_hd_vertical")
        if fps < 30:
            issues.append("frame_rate_below_30_fps")
        if not 25 <= duration <= 40:
            issues.append("duration_outside_25_to_40_seconds")
        if scene_count < 12 or (scene_count and duration / scene_count > 2.2):
            issues.append("insufficient_scene_changes")
        if static_ratio > 0.40:
            issues.append("too_many_static_frames")
        if not video_path.is_file() or video_path.stat().st_size == 0:
            issues.append("video_file_missing_or_empty")
        if not render.get("voice_present"):
            issues.append("narration_audio_missing")
        if render.get("audio") != "voice_music_sfx_mixed":
            issues.append("voice_music_sfx_mix_missing")

        voice = voice or {}
        if voice.get("status") != "generated" or voice.get("provider") != "edge_tts_neural":
            issues.append("neural_voice_not_available")
        expected_words = int(voice.get("word_count") or 0)
        aligned_words = len(voice.get("word_timestamps") or [])
        if not voice.get("word_alignment_complete"):
            issues.append("word_level_caption_alignment_missing")
        if expected_words <= 0 or aligned_words != expected_words:
            issues.append("word_boundary_count_mismatch")
        if int(render.get("word_boundary_count") or 0) != aligned_words:
            issues.append("render_word_boundary_count_mismatch")
        if not render.get("word_level_captions"):
            issues.append("word_level_caption_rendering_missing")
        if render.get("scene_timing_mode") != "word_boundaries":
            issues.append("scene_changes_not_aligned_to_spoken_words")

        return {
            "passed": not issues,
            "issues": issues,
            "metrics": {
                "width": width,
                "height": height,
                "fps": fps,
                "duration_seconds": duration,
                "scene_count": scene_count,
                "static_ratio": static_ratio,
                "voice_present": bool(render.get("voice_present")),
                "word_boundary_count": aligned_words,
                "word_alignment_complete": bool(voice.get("word_alignment_complete")),
            },
        }

    def validate_scene(self, scene: dict) -> dict[str, Any]:
        required = ["title", "description"]
        missing = [key for key in required if not scene.get(key)]
        return {"passed": not missing, "missing": missing}
