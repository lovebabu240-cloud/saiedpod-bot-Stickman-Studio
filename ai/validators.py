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

        words = re.findall(r"\b[\w'-]+\b", text)
        sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]
        opening = " ".join(words[:12]).lower()

        if not 70 <= len(words) <= 100:
            errors.append("script_outside_70_to_100_words")
        if len(sentences) < 4:
            errors.append("too_few_sentences")
        if "?" not in text[:100] and not re.search(r"\b(wait|look|imagine)\b", opening, re.I):
            errors.append("weak_opening_hook")
        if not re.search(r"\b(real problem|the twist)\??", text, re.I):
            errors.append("missing_twist_or_payoff")

        unique_ratio = len({word.lower() for word in words}) / max(1, len(words))
        if unique_ratio < 0.5:
            errors.append("repetitive_script")

        return {
            "valid": not errors,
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
