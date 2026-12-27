"""AI script generation engine foundation."""

from __future__ import annotations

import json
import math
import os
import re
from typing import Any

try:  # pragma: no cover - optional runtime dependency
    from openai import OpenAI
except Exception:  # pragma: no cover - fallback for local/offline runs
    OpenAI = None  # type: ignore[assignment]


class ScriptGenerator:
    """Generate short-form stickman scripts with an OpenAI primary path."""

    def _make_scene(self, topic: str, index: int, total: int) -> dict[str, Any]:
        topic = (topic or "Stickman Studio update").strip() or "Stickman Studio update"
        total = max(4, int(total or 4))
        beats = ["Hook", "Escalation", "Escalation", "Punchline"]
        beat = beats[min(index - 1, len(beats) - 1)]
        scene_labels = {
            1: "Hook",
            2: "Escalation",
            3: "Complication",
            4: "Punchline",
        }
        camera_moves = {
            1: "quick zoom in",
            2: "pan left to right",
            3: "reaction zoom",
            4: "snap zoom out",
        }
        actions = {
            1: ["react", "point at the problem"],
            2: ["panic", "gesture wildly"],
            3: ["pause", "look for a fix"],
            4: ["freeze", "look at camera"],
        }
        descriptions = {
            1: f"The stickman spots the first problem in {topic} and reacts fast.",
            2: f"Every quick fix makes the {topic} situation messier and more chaotic.",
            3: f"The plan nearly works, but one tiny mistake sends {topic} off track again.",
            4: f"The final move backfires and delivers the punchline for {topic}.",
        }
        return {
            "title": scene_labels.get(index, f"Beat {index}"),
            "description": descriptions.get(index, f"A fast-moving beat for {topic}."),
            "duration_seconds": 7 if index == 4 else 6,
            "characters": ["stickman"],
            "actions": actions.get(index, ["react"]),
            "camera": camera_moves.get(index, "quick cut"),
            "beat": beat.lower(),
        }

    def _fallback_packet(self, topic: str, style: str) -> dict[str, Any]:
        topic = (topic or "Stickman Studio update").strip() or "Stickman Studio update"
        hook = f"What happens when {topic} goes wrong before anyone can stop it?"
        scenes = [self._make_scene(topic, index, 4) for index in range(1, 5)]
        script = (
            f"{hook} The stickman tries to keep things under control, but each fix creates a bigger problem. "
            f"Scene 1 shows the first reaction, Scene 2 pushes the chaos higher, Scene 3 turns the plan upside down, "
            f"and Scene 4 lands the punchline when the last move backfires in front of everyone. "
            f"That keeps this {style} short, fast, funny, and easy to follow for {topic}."
        )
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

    def _compose_script(self, topic: str, hook: str, scenes: list[dict[str, Any]], style: str) -> str:
        topic = (topic or "Stickman Studio update").strip() or "Stickman Studio update"
        lead = hook.rstrip().rstrip(".")
        if not lead.endswith("?"):
            lead = f"{lead}?"

        parts = [lead]
        for index, scene in enumerate(scenes[:4], start=1):
            description = str(scene.get("description") or "").strip().rstrip(".")
            if not description:
                description = f"Scene {index} keeps the energy moving."
            connector = "Then" if index == 2 else "Next" if index == 3 else "Finally" if index == 4 else "First"
            parts.append(f"{connector}, {description.lower()}")

        parts.append(f"This {style} version keeps {topic} quick, clear, and funny, with a punchline that lands at the end.")
        return " ".join(parts)

    def _normalize_packet(self, topic: str, style: str, packet: dict[str, Any]) -> dict[str, Any]:
        topic = (topic or "Stickman Studio update").strip() or "Stickman Studio update"
        style = (style or "shorts").strip() or "shorts"
        normalized: dict[str, Any] = dict(packet or {})

        normalized.setdefault("topic", topic)
        normalized.setdefault("style", style)
        normalized.setdefault("provider", normalized.get("provider") or "openai")
        normalized.setdefault("status", normalized.get("status") or "generated")

        title = str(normalized.get("title") or topic[:56]).strip() or "Stickman Studio update"
        normalized["title"] = title[:100]

        hook = str(normalized.get("hook") or "").strip()
        if not hook:
            hook = f"What happens when {topic} goes wrong before anyone can stop it?"
        normalized["hook"] = hook

        scenes_raw = normalized.get("scenes") or []
        scenes: list[dict[str, Any]] = [dict(scene) for scene in scenes_raw if isinstance(scene, dict)]
        if not scenes:
            scenes = [self._make_scene(topic, index, 4) for index in range(1, 5)]
        while len(scenes) < 4:
            scenes.append(self._make_scene(topic, len(scenes) + 1, 4))

        for index, scene in enumerate(scenes, start=1):
            template = self._make_scene(topic, index, len(scenes))
            scene.setdefault("title", template["title"])
            scene.setdefault("description", template["description"])
            scene.setdefault("characters", template["characters"])
            scene.setdefault("actions", template["actions"])
            scene.setdefault("camera", template["camera"])
            scene.setdefault("beat", template["beat"])
            try:
                duration = int(scene.get("duration_seconds") or 0)
            except (TypeError, ValueError):
                duration = 0
            scene["duration_seconds"] = max(2, min(8, duration or template["duration_seconds"]))

        estimated = sum(int(scene.get("duration_seconds") or 0) for scene in scenes)
        if estimated < 25:
            target_per_scene = max(6, math.ceil(25 / len(scenes)))
            for scene in scenes:
                scene["duration_seconds"] = max(int(scene.get("duration_seconds") or 0), min(8, target_per_scene))
            estimated = sum(int(scene.get("duration_seconds") or 0) for scene in scenes)

        script = str(normalized.get("script") or "").strip()
        if len(re.findall(r"\b\w+\b", script)) < 55:
            script = self._compose_script(topic, hook, scenes, style)
        normalized["script"] = script
        normalized["scenes"] = scenes
        normalized["estimated_duration_seconds"] = int(estimated)
        return normalized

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
            return self._normalize_packet(topic, style, packet)
        except Exception as exc:  # pragma: no cover - external service fallback
            fallback = self._fallback_packet(topic, style)
            fallback["reason"] = "openai_generation_failed"
            fallback["error"] = str(exc)[:300]
            return self._normalize_packet(topic, style, fallback)
