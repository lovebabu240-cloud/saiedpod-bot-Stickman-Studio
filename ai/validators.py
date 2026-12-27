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
        if len(words) < 55:
            errors.append("script_too_short")
        if len(words) > 180:
            errors.append("script_too_long")

        sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]
        if len(sentences) < 3:
            errors.append("too_few_sentences")

        if not any(token in text.lower() for token in ("?", "!", "suddenly", "but", "then", "wrong", "fail")):
            errors.append("weak_hook_or_punchline")

        unique_ratio = len(set(word.lower() for word in words)) / max(1, len(words))
        if unique_ratio < 0.48:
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
