"""AI output quality evaluation utilities."""

from __future__ import annotations

import re
from collections import Counter
from typing import Any


class QualityChecker:
    """Checks generated AI assets before production use."""

    def __init__(self, min_length: int = 180, max_length: int = 1800):
        self.min_length = min_length
        self.max_length = max_length

    def _word_stats(self, text: str) -> tuple[int, int, int, int]:
        words = re.findall(r"\b\w+\b", (text or "").lower())
        if not words:
            return 0, 0, 0, 0

        stop_words = {
            "a", "an", "and", "the", "to", "of", "in", "on", "for", "with", "at", "by",
            "is", "it", "he", "she", "they", "we", "you", "this", "that", "these", "those",
            "then", "but", "so", "as", "from", "into", "out", "up", "down", "his", "her",
            "their", "our", "your", "its", "be", "was", "were", "are", "am", "been",
        }
        content_words = [word for word in words if word not in stop_words]
        unique = len(set(words))
        content_unique = len(set(content_words)) if content_words else 0
        most_common = Counter(content_words or words).most_common(1)[0][1]
        return len(words), unique, content_unique, most_common

    def check_text(self, text: str) -> dict[str, Any]:
        text = (text or "").strip()
        issues: list[str] = []

        if len(text) < self.min_length:
            issues.append("content_too_short")
        if len(text) > self.max_length:
            issues.append("content_too_long")

        word_count, unique_words, content_unique, most_common = self._word_stats(text)
        if word_count < 35:
            issues.append("too_few_words")
        if word_count and unique_words / word_count < 0.45:
            issues.append("too_repetitive")
        # Theme-heavy stickman scripts can legitimately repeat filler words.
        # Only flag truly excessive repetition of content words.
        if content_unique and most_common >= 10:
            issues.append("overused_word")

        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "score": max(0, 100 - (len(issues) * 20)),
            "word_count": word_count,
            "unique_words": unique_words,
        }

    def check_script_packet(self, packet: dict[str, Any]) -> dict[str, Any]:
        issues: list[str] = []

        title = (packet.get("title") or "").strip()
        hook = (packet.get("hook") or "").strip()
        script = (packet.get("script") or "").strip()
        scenes = packet.get("scenes") or []
        estimated = packet.get("estimated_duration_seconds")

        if not title:
            issues.append("missing_title")
        if not hook:
            issues.append("missing_hook")
        if not script:
            issues.append("missing_script")
        if not isinstance(scenes, list) or len(scenes) < 4:
            issues.append("too_few_scenes")

        if isinstance(estimated, (int, float)):
            if estimated < 25:
                issues.append("duration_too_short")
            if estimated > 40:
                issues.append("duration_too_long")
        else:
            issues.append("missing_duration")

        for scene in scenes[:]:
            if not scene.get("title") or not scene.get("description"):
                issues.append("invalid_scene")
                break

            try:
                duration = int(scene.get("duration_seconds") or 0)
            except (TypeError, ValueError):
                duration = 0

            if duration < 2 or duration > 8:
                issues.append("bad_scene_duration")
                break

        return {
            "passed": len(issues) == 0,
            "issues": list(dict.fromkeys(issues)),
            "score": max(0, 100 - (len(set(issues)) * 15)),
        }

    def validate_scene(self, scene: dict[str, Any]) -> dict[str, Any]:
        required = ["title", "description"]
        missing = [key for key in required if not scene.get(key)]
        return {
            "passed": not missing,
            "missing": missing,
        }

    def check_render(self, render_result: dict[str, Any]) -> dict[str, Any]:
        issues: list[str] = []

        if int(render_result.get("width") or 0) != 1080:
            issues.append("bad_width")
        if int(render_result.get("height") or 0) != 1920:
            issues.append("bad_height")
        if int(render_result.get("fps") or 0) < 30:
            issues.append("bad_fps")
        if int(render_result.get("scene_count") or 0) < 4:
            issues.append("too_few_scenes")

        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "score": max(0, 100 - (len(issues) * 25)),
        }
