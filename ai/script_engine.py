"""Topic-aware script generation for Stickman Studio Shorts."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Any

from ai.validators import AIValidator


class ScriptGenerator:
    MIN_WORDS = 70
    MAX_WORDS = 100

    def __init__(self) -> None:
        self.validator = AIValidator()

    @staticmethod
    def _topic_phrase(topic: str) -> str:
        cleaned = re.sub(r"\s+", " ", (topic or "a homework excuse")).strip()
        return " ".join(cleaned.split()[:8]) or "a homework excuse"

    def _template(self, topic: str) -> dict[str, Any]:
        topic_phrase = self._topic_phrase(topic)
        script = (
            f"Wait—how did {topic_phrase} go wrong so fast? Stickman had one tiny plan and zero backup. "
            f"He arrived confident, lifted the notebook, and immediately dropped it in the wrong place. "
            f"Then the chair broke, the clock blinked, and his sandwich somehow became part of the argument. "
            f"He tried fixing everything at once and made three new problems. "
            f"At last he read the instructions, smiled, and solved it instantly. The real problem? "
            f"He had been fighting the wrong page the whole time."
        )
        words = re.findall(r"\b[\w'-]+\b", script)
        return {
            "topic": topic,
            "style": "shorts",
            "title": f"Stickman: {topic_phrase[:55]}",
            "script": script,
            "beats": [part.strip() for part in re.split(r"(?<=[.!?])\s+", script) if part.strip()],
            "word_count": len(words),
            "provider": "built_in_story_template",
            "status": "generated",
        }

    def _openai(self, topic: str, style: str) -> dict[str, Any]:
        api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
        if not api_key:
            raise RuntimeError("AI_PROVIDER=openai but OPENAI_API_KEY is missing.")
        model = (os.getenv("OPENAI_MODEL") or "gpt-6-luna").strip()
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": "Write a short family-friendly comedy story for a stickman animation channel."},
                {
                    "role": "user",
                    "content": (
                        f"Topic: {topic}\nStyle: {style}\n"
                        "Write 78-92 spoken words with a strong hook, two escalations, and a twist. "
                        "Return JSON with keys title and script only."
                    ),
                },
            ],
            "response_format": {"type": "json_object"},
            "max_completion_tokens": 700,
        }
        request = urllib.request.Request(
            "https://api.openai.com/v1/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                result = json.loads(response.read().decode("utf-8"))
            message = result["choices"][0]["message"]
            data = json.loads(message["content"])
            script = re.sub(r"\s+", " ", str(data["script"])).strip()
            title = re.sub(r"\s+", " ", str(data.get("title", ""))).strip()[:90] or f"Stickman: {topic[:50]}"
        except Exception as exc:
            fallback = self._template(topic)
            fallback["provider"] = f"openai:{model}:fallback"
            fallback["status"] = "generated_fallback"
            fallback["reason"] = str(exc)[:200]
            return fallback

        packet = {
            "topic": topic,
            "style": style,
            "title": title,
            "script": script,
            "beats": [part.strip() for part in re.split(r"(?<=[.!?])\s+", script) if part.strip()],
            "word_count": len(re.findall(r"\b[\w'-]+\b", script)),
            "provider": f"openai:{model}",
            "status": "generated",
        }
        if not self.validator.validate_script(packet["script"])["valid"]:
            return self._template(topic)
        return packet

    def generate_script(self, topic: str, style: str = "shorts") -> dict[str, Any]:
        provider = (os.getenv("AI_PROVIDER") or "template").strip().lower()
        if provider in {"openai", "openai_api"}:
            return self._openai(topic, style)
        return self._template(topic)
