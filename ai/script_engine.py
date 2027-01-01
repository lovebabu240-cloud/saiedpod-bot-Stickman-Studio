"""Topic-aware script generation for Stickman Studio Shorts."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Any

from ai.validators import AIValidator


class ScriptGenerator:
    MIN_WORDS = 85
    MAX_WORDS = 115

    def __init__(self) -> None:
        self.validator = AIValidator()

    @staticmethod
    def _topic_phrase(topic: str) -> str:
        cleaned = re.sub(r"\s+", " ", (topic or "a homework excuse")).strip()
        return " ".join(cleaned.split()[:8]) or "a homework excuse"

    @staticmethod
    def _normalize_script(script: str) -> str:
        script = re.sub(r"\s+", " ", (script or "")).strip()
        script = script.replace(" .", ".").replace(" ,", ",").replace(" !", "!").replace(" ?", "?")
        return script

    def _template(self, topic: str) -> dict[str, Any]:
        topic_phrase = self._topic_phrase(topic)
        script = (
            f"Wait—how did {topic_phrase} fall apart this fast? "
            f"Stickman marched in with a fake smile, a crumpled notebook, and zero backup plan. "
            f"The teacher asked one simple question, and his excuse instantly panicked. "
            f"He blamed the desk, then the chair, then the clock, but every answer made things worse. "
            f"Finally he checked the page, froze, and realized the homework was actually finished. "
            f"He had been arguing with the wrong worksheet the whole time. "
            f"Stickman sighed, flipped it over, and the whole class stared. "
            f"The real problem was not the assignment. "
            f"It was his terrible reading."
        )
        script = self._normalize_script(script)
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
                {
                    "role": "system",
                    "content": (
                        "Write a short family-friendly comedy story for a stickman animation channel. "
                        "The story must be easy to animate scene-by-scene, must end cleanly, and must create a strong retention hook."
                    ),
                },
                {
                    "role": "user",
                    "content": (
                        f"Topic: {topic}\nStyle: {style}\n"
                        "Write 92-110 spoken words with: a strong hook in the first line, "
                        "a clear visual beat every sentence, two escalation beats, one surprise, and a complete ending. "
                        "Make each sentence easy to animate. Use natural dialogue. Do not end mid-sentence. "
                        "Avoid filler and avoid meta references to automation. Return JSON with keys title and script only."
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
            script = self._normalize_script(str(data["script"]))
            title = self._normalize_script(str(data.get("title", "")))[:90] or f"Stickman: {topic[:50]}"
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
