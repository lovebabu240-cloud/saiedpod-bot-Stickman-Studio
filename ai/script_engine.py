"""AI script generation engine foundation."""

from __future__ import annotations

import json
import math
import os
import random
import re
from dataclasses import dataclass
from typing import Any

try:  # pragma: no cover - optional runtime dependency
    from openai import OpenAI
except Exception:  # pragma: no cover - fallback for local/offline runs
    OpenAI = None  # type: ignore[assignment]


@dataclass(frozen=True)
class BeatSpec:
    title: str
    camera: str
    actions: tuple[str, ...]
    duration_seconds: int
    beat: str


class ScriptGenerator:
    """Generate short-form stickman scripts.

    The default path is fully zero-cost: it can generate a strong structured
    short without any external API calls. If a compatible OpenAI key is present,
    the optional path still works, but the repository no longer depends on it.
    """

    def _topic_core(self, topic: str) -> str:
        cleaned = (topic or "Stickman Studio update").strip()
        cleaned = re.sub(r"\s+", " ", cleaned)
        return cleaned or "Stickman Studio update"

    def _topic_keywords(self, topic: str) -> list[str]:
        words = [w.lower() for w in re.findall(r"\b\w+\b", topic)]
        stop = {
            "the", "a", "an", "and", "or", "to", "of", "in", "on", "for", "with", "by", "at",
            "from", "into", "about", "update", "daily", "new", "best", "video", "short", "shorts",
        }
        return [w for w in words if len(w) > 2 and w not in stop]

    def _make_scene(self, topic: str, index: int, total: int) -> dict[str, Any]:
        topic = self._topic_core(topic)
        total = max(4, int(total or 4))
        keywords = self._topic_keywords(topic)
        keyword = keywords[(index - 1) % len(keywords)] if keywords else topic.split()[0].lower()

        beat_map = {
            1: BeatSpec("Hook", "fast zoom in", ("react", "point at the problem"), 6, "hook"),
            2: BeatSpec("Escalation", "pan left to right", ("panic", "gesture wildly"), 6, "escalation"),
            3: BeatSpec("Complication", "reaction zoom", ("pause", "look for a fix"), 7, "complication"),
            4: BeatSpec("Twist", "quick push in", ("freeze", "look at camera"), 7, "twist"),
            5: BeatSpec("Punchline", "snap zoom out", ("freeze", "shrug", "look at camera"), 7, "punchline"),
        }
        spec = beat_map.get(index, beat_map[5])

        energy_words = ["fast", "huge", "tiny", "chaotic", "awkward", "surprise", "sudden"]
        energy = energy_words[(index - 1) % len(energy_words)]
        descriptions = {
            1: f"The stickman spots a {energy} problem in {topic} and reacts before it gets worse.",
            2: f"A quick fix around {keyword} makes everything more chaotic in the next beat.",
            3: f"The plan almost works, but one small mistake turns {topic} into a bigger mess.",
            4: f"The stickman finds the twist too late and has to improvise on the spot.",
            5: f"The final move backfires, landing the punchline and resetting the whole scene.",
        }

        return {
            "title": spec.title,
            "description": descriptions.get(index, f"A fast-moving beat for {topic}.")
            + f" Visual focus: {keyword}.",
            "duration_seconds": spec.duration_seconds,
            "characters": ["stickman"],
            "actions": list(spec.actions),
            "camera": spec.camera,
            "beat": spec.beat,
            "mood": "comedic chaos" if index >= 2 else "urgent hook",
            "visual_focus": keyword,
        }

    def _fallback_packet(self, topic: str, style: str) -> dict[str, Any]:
        topic = self._topic_core(topic)
        keywords = self._topic_keywords(topic)
        lead_keyword = keywords[0] if keywords else topic.split()[0].lower()
        hook = f"What happens when {topic} goes wrong before anyone can stop it?"
        scenes = [self._make_scene(topic, index, 5) for index in range(1, 6)]
        script = (
            f"{hook} First, the stickman notices the problem around {lead_keyword}. "
            f"Then every quick fix makes the situation louder, messier, and more chaotic. "
            f"Next, the plan nearly works, but one tiny mistake flips everything upside down. "
            f"After that, the stickman freezes for a beat, stares at the camera, and tries one last desperate move. "
            f"Finally, the punchline lands when the last move backfires and turns the whole thing into a joke. "
            f"That keeps this {style} short, sharp, visual, and easy to follow for {topic}."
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
        topic = self._topic_core(topic)
        lead = hook.rstrip().rstrip(".")
        if not lead.endswith("?"):
            lead = f"{lead}?"

        connectors = ["First", "Then", "Next", "After that", "Finally"]
        parts = [lead]
        for index, scene in enumerate(scenes[:5], start=1):
            description = str(scene.get("description") or "").strip().rstrip(".")
            if not description:
                description = f"Scene {index} keeps the energy moving."
            connector = connectors[min(index - 1, len(connectors) - 1)]
            parts.append(f"{connector}, {description.lower()}")

        closing = f"This {style} version keeps {topic} quick, clear, and funny, with a punchline that lands at the end."
        parts.append(closing)
        return " ".join(parts)

    def _normalize_packet(self, topic: str, style: str, packet: dict[str, Any]) -> dict[str, Any]:
        topic = self._topic_core(topic)
        style = (style or "shorts").strip() or "shorts"
        normalized: dict[str, Any] = dict(packet or {})

        normalized.setdefault("topic", topic)
        normalized.setdefault("style", style)
        normalized.setdefault("provider", normalized.get("provider") or "template")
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
            scenes = [self._make_scene(topic, index, 5) for index in range(1, 6)]
        while len(scenes) < 5:
            scenes.append(self._make_scene(topic, len(scenes) + 1, 5))

        for index, scene in enumerate(scenes, start=1):
            template = self._make_scene(topic, index, len(scenes))
            scene.setdefault("title", template["title"])
            scene.setdefault("description", template["description"])
            scene.setdefault("characters", template["characters"])
            scene.setdefault("actions", template["actions"])
            scene.setdefault("camera", template["camera"])
            scene.setdefault("beat", template["beat"])
            scene.setdefault("mood", template["mood"])
            scene.setdefault("visual_focus", template["visual_focus"])
            try:
                duration = int(scene.get("duration_seconds") or 0)
            except (TypeError, ValueError):
                duration = 0
            scene["duration_seconds"] = max(4, min(8, duration or template["duration_seconds"]))

        estimated = sum(int(scene.get("duration_seconds") or 0) for scene in scenes)
        if estimated < 28:
            target_per_scene = max(5, math.ceil(28 / len(scenes)))
            for scene in scenes:
                scene["duration_seconds"] = max(int(scene.get("duration_seconds") or 0), min(8, target_per_scene))
            estimated = sum(int(scene.get("duration_seconds") or 0) for scene in scenes)
        if estimated > 40:
            for scene in scenes:
                scene["duration_seconds"] = max(4, min(7, int(scene.get("duration_seconds") or 0)))
            estimated = sum(int(scene.get("duration_seconds") or 0) for scene in scenes)

        script = str(normalized.get("script") or "").strip()
        if len(re.findall(r"\b\w+\b", script)) < 70:
            script = self._compose_script(topic, hook, scenes, style)
        normalized["script"] = script
        normalized["scenes"] = scenes
        normalized["estimated_duration_seconds"] = int(estimated)
        return normalized

    def generate_script(self, topic: str, style: str = "shorts") -> dict[str, Any]:
        topic = self._topic_core(topic)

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
                    "minItems": 4,
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "description": {"type": "string"},
                            "duration_seconds": {"type": "integer", "minimum": 4, "maximum": 8},
                            "characters": {"type": "array", "items": {"type": "string"}},
                            "actions": {"type": "array", "items": {"type": "string"}},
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
            "Requirements: hook in the first 2 seconds, total runtime 28-40 seconds, "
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
