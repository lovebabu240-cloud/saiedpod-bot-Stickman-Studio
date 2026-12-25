"""Unified Stickman Studio content pipeline."""

from .character_manager import get_character_template


def build_short_pipeline(idea, script):
    return {
        "idea": idea,
        "script": script,
        "character": get_character_template(),
        "status": "ready_for_render",
    }
