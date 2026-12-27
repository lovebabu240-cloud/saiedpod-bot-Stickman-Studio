"""AI script generation engine foundation."""

from __future__ import annotations

import json
import os
import re
from typing import Any

try:  # pragma: no cover - optional runtime dependency
    from openai import OpenAI
except Exception:  # pragma: no cover - fallback for local/offline runs
    OpenAI = None  # type: ignore[assignment]


class ScriptGenerator:
    """Generate short-form stickman scripts with an OpenAI primary path."""

    def _fallback_packet(self, topic: str, style: str) -> dict[str, Any]:
        topic = (topic or "Stickman Studio update").strip() or "Stickman Studio update"
        hook = f"You will not believe what happens when {topic} goes wrong."
        script = (
            f"{hook} A stickman tries to keep things under control, but every tiny choice makes the plan worse. "
            f"The chaos builds, the reaction gets bigger, and the final joke lands right when everyone expects a win. "
            f"This version keeps the energy fast, the scenes sharp, and the ending memorable for {style}."
        )
        scenes = [
            {
                "title": "Hook",
                "description": hook,
                "duration_seconds": 4,
                "characters": ["stickman"],
                "actions": ["react", "point at the problem"],
                "camera": "quick zoom in",
            },
            {
                "title": "Escalation",
                "description": "The situation gets more chaotic with each decision.",
                "duration_seconds": 5,
                "characters": ["stickman"],
                "actions": ["panic", "gesture wildly"],
                "camera": "pan left to right",
            },
            {
                "title": "Punchline",
                "description": "The final move backfires and creates the punchline.",
                "duration_seconds": 5,
                "characters": ["stickman"],
                "actions": ["freeze", "look at camera"],
                "camera": "reaction zoom",
            },
        ]
        return {
            "topic": topic,
            "style": style,
            "title": f"{topic[:56].strip()}",
            "hook": hook,
            "script": script,
            "scenes": scenes,
            "estimated_duration_seconds": sum(scene["duration_seconds"] for scene in scenes),
            "provider": "template",
            "status": "generated_fallback",
        }

    def generate_script(self, topic: str, style: str = "shorts") -> dict[str, Any]:
        topic = (topic or "Stickman Studio update").strip() or "Stickman Studio update"

        api_key = os.getenv("OPENAI_API_KEY", "").strip()
        if not api_key or OpenAI is None:
            return self._fallback_packet(topic, style)

        model = os.getenv("OPENAI_MODEL", "gpt-4.1-mini").strip() or "gpt-4.1-mini"
        schema = {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "hook": {"type": "string"},
                "script": {"type": "string"},
                "estimated_duration_seconds": {"type": "integer"},
                "scenes": {
                    "type": "array",
                    "minItems": 3,
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "description": {"type": "string"},
                            "duration_seconds": {"type": "integer", "minimum": 2, "maximum": 8},
                            "characters": {
                                "type": "array",
                                "items": {"type": "string"}
                            },
                            "actions": {
                                "type": "array",
                                "items": {"type": "string"}
                            },
                            "camera": {"type": "string"},
                        },
                        "required": ["title", "description", "duration_seconds", "characters", "actions", "camera"],
                        "additionalProperties": False,
                    },
                },
            },
            "required": ["title", "hook", "script", "estimated_duration_seconds", "scenes"],
            "additionalProperties": False,
        }

        prompt = (
            "Write a family-friendly stickman YouTube Short. "
            f"Topic: {topic}. Style: {style}. "
            "Requirements: hook in the first 2 seconds, total runtime 25-40 seconds, "
            "clear escalation, quick scene changes, and a memorable punchline ending. "
            "Return only JSON that matches the schema."
        )

        try:
            client = OpenAI(api_key=api_key)
            response = client.responses.create(
                model=model,
                input=prompt,
                text={
                    "format": {
                        "type": "json_schema",
                        "name": "stickman_short_script",
                        "schema": schema,
                        "strict": True,
                    }
                },
            )
            packet = json.loads(response.output_text)
            packet.setdefault("topic", topic)
            packet.setdefault("style", style)
            packet.setdefault("provider", "openai")
            packet.setdefault("status", "generated")
            if not packet.get("estimated_duration_seconds"):
                packet["estimated_duration_seconds"] = sum(
                    int(scene.get("duration_seconds") or 0) for scene in packet.get("scenes", [])
                )
            return packet
        except Exception as exc:  # pragma: no cover - external service fallback
            fallback = self._fallback_packet(topic, style)
            fallback["reason"] = "openai_generation_failed"
            fallback["error"] = str(exc)[:300]
            return fallback
