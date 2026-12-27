"""Validation helpers for AI production pipeline."""

from __future__ import annotations

import re
from typing import Any


class AIValidator:
    def validate_script(self, script: str) -> dict[str, Any]:
        errors: list[str] = []
        text = (script or "").strip()

        if not text:
            errors.append("empty_script")
            return {"valid": False, "errors": errors}

        words = re.findall(r"\b\w+\b", text)
        # Short-form Stickman scripts are intentionally compact.
        if len(words) < 20:
            errors.append("script_too_short")
        if len(words) > 180:
            errors.append("script_too_long")

        sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]
        if len(sentences) < 3:
            errors.append("too_few_sentences")

        if not any(token in text.lower() for token in ("?", "!", "suddenly", "but", "then", "wrong", "fail")):
            errors.append("weak_hook_or_punchline")

        stop_words = {
            "a", "an", "and", "the", "to", "of", "in", "on", "for", "with", "at", "by",
            "is", "it", "he", "she", "they", "we", "you", "this", "that", "these", "those",
            "then", "but", "so", "as", "from", "into", "out", "up", "down", "his", "her",
            "their", "our", "your", "its", "be", "was", "were", "are", "am", "been",
        }
        content_words = [word.lower() for word in words if word.lower() not in stop_words]
        unique_ratio = len(set(content_words)) / max(1, len(content_words))
        if content_words and unique_ratio < 0.4:
            errors.append("repetitive_script")

        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "word_count": len(words),
            "sentence_count": len(sentences),
        }

    def validate_provider_response(self, response: dict[str, Any]):
        required = ["status", "provider"]
        missing = [key for key in required if key not in response]

        return {
            "valid": not missing,
            "missing": missing,
        }

    def validate_scene_packet(self, scenes: list[dict[str, Any]]) -> dict[str, Any]:
        errors: list[str] = []
        if not isinstance(scenes, list) or len(scenes) < 3:
            errors.append("too_few_scenes")
            return {"valid": False, "errors": errors}

        for scene in scenes:
            if not scene.get("description"):
                errors.append("missing_scene_description")
                break
            if not scene.get("title"):
                errors.append("missing_scene_title")
                break
            if not scene.get("camera"):
                errors.append("missing_scene_camera")
                break
            if not scene.get("actions"):
                errors.append("missing_scene_actions")
                break

        return {
            "valid": len(errors) == 0,
            "errors": errors,
        }
