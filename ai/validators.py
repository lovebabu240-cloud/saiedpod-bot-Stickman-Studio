"""Validation helpers for AI production pipeline."""

from __future__ import annotations

import re
from typing import Any


_GENERIC_STORY_PATTERNS = (
    r"\bone fast joke\b",
    r"\bhuge .{0,30} problem appears out of nowhere\b",
    r"\bquick fix looks clever\b",
    r"\bone tiny mistake breaks everything\b",
    r"\bthe twist hits hard\b",
    r"\bworst possible way\b",
    r"\bthe final freeze.frame\b",
    r"\bfeel like a joke with a twist\b",
)

_ACTION_VERBS = {
    "scan", "scans", "mark", "marks", "order", "orders", "vacuum", "vacuums",
    "leave", "leaves", "hide", "hides", "label", "labels", "suck", "sucks",
    "flash", "flashes", "swivel", "swivels", "drop", "drops", "print", "prints",
    "yell", "yells", "think", "thinks", "spit", "spits", "eject", "ejects",
    "wrap", "wraps", "yank", "yanks", "produce", "produces", "turn", "turns",
    "ring", "rings", "lock", "locks", "vibrate", "vibrates", "announce", "announces",
    "shout", "shouts", "take", "takes", "look", "looks", "light", "lights",
    "store", "stores", "plug", "plugs", "control", "controls", "spin", "spins",
    "slow", "slows", "return", "returns", "brake", "brakes", "slam", "slams",
    "fly", "flies", "gain", "gains", "roll", "rolls", "project", "projects",
    "pull", "pulls", "connect", "connects", "fill", "fills", "move", "moves",
    "show", "shows", "press", "presses", "write", "writes", "flash", "flashes",
    "hit", "hits", "appear", "appears", "make", "makes", "build", "builds",
    "hire", "hires", "activate", "activates",
    "rub", "rubs", "wipe", "wipes", "disappear", "disappears", "vanish", "vanishes",
    "wear", "wears", "reach", "reaches", "walk", "walks", "dispense", "dispenses",
    "tag", "tags", "lift", "lifts", "land", "lands", "storm", "storms", "fire", "fires",
    "climb", "climbs", "erase", "erases", "stomp", "stomps", "stare", "stares",
}


class AIValidator:
    """Reject weak scripts before narration and rendering."""

    def validate_script(self, script: str) -> dict[str, Any]:
        errors: list[str] = []
        text = (script or "").strip()
        if not text:
            return {"valid": False, "errors": ["empty_script"], "word_count": 0, "sentence_count": 0}

        words = re.findall(r"\b[\w']+\b", text)
        word_count = len(words)
        sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]

        if word_count < 60:
            errors.append("script_too_short")
        if word_count > 110:
            errors.append("script_too_long")
        if not 7 <= len(sentences) <= 12:
            errors.append("shorts_sentence_count_out_of_range")

        first_sentence = sentences[0] if sentences else ""
        hook_words = re.findall(r"\b[\w']+\b", first_sentence)
        if len(hook_words) > 16:
            errors.append("hook_too_slow")
        if not any(word.lower().strip(".,!?;:") in _ACTION_VERBS for word in hook_words):
            errors.append("hook_has_no_visual_action")

        dialogue = re.findall(r'[“"]([^”"]+)[”"]', text)
        if len(dialogue) < 2:
            errors.append("not_enough_spoken_dialogue")

        lower = text.lower()
        if any(re.search(pattern, lower) for pattern in _GENERIC_STORY_PATTERNS):
            errors.append("generic_story_filler")
        if re.search(r"(?im)^\s*(?:first|then|next|after that|finally)\s*[,.:]", text):
            errors.append("list_like_story_transitions")

        action_count = sum(
            1 for word in words
            if word.lower().strip(".,!?;:") in _ACTION_VERBS
        )
        if action_count < 4:
            errors.append("too_few_concrete_actions")

        normalized_words = [word.lower() for word in words]
        unique_ratio = len(set(normalized_words)) / max(1, len(normalized_words))
        if unique_ratio < 0.48:
            errors.append("repetitive_script")
        if len(set(sentence.lower() for sentence in sentences)) != len(sentences):
            errors.append("repeated_sentence")

        final_sentence = sentences[-1].lower() if sentences else ""
        if any(re.search(pattern, final_sentence) for pattern in _GENERIC_STORY_PATTERNS):
            errors.append("generic_ending")

        return {
            "valid": len(errors) == 0,
            "errors": list(dict.fromkeys(errors)),
            "word_count": word_count,
            "sentence_count": len(sentences),
            "dialogue_count": len(dialogue),
            "concrete_action_count": action_count,
            "unique_word_ratio": round(unique_ratio, 3),
            "hook_word_count": len(hook_words),
        }

    def validate_provider_response(self, response: dict[str, Any]):
        required = ["status", "provider"]
        missing = [key for key in required if key not in response]
        return {"valid": not missing, "missing": missing}

    def validate_scene_packet(self, scenes: list[dict[str, Any]]) -> dict[str, Any]:
        errors: list[str] = []
        if not isinstance(scenes, list) or len(scenes) < 3:
            return {"valid": False, "errors": ["too_few_scenes"]}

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
            if not (scene.get("narration") or scene.get("description")):
                errors.append("missing_scene_narration")
                break

        return {"valid": len(errors) == 0, "errors": errors}
