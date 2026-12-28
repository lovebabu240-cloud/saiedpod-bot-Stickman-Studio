"""Retention scoring helpers for Stickman Studio stories.

Provides lightweight pre-render checks for Shorts pacing.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class RetentionScore:
    score: int
    warnings: list[str]


def score_story(title: str, scenes: list[dict]) -> RetentionScore:
    """Score a planned story before expensive rendering."""
    warnings: list[str] = []
    score = 100

    if len(scenes) < 4:
        score -= 15
        warnings.append("Too few beats for a strong short-form arc")

    if not scenes or not str(scenes[0].get("action", "")).strip():
        score -= 20
        warnings.append("Opening scene lacks a visual hook")

    dialogue = " ".join(str(scene.get("dialogue", "")) for scene in scenes)
    if len(dialogue.split()) < 20:
        score -= 10
        warnings.append("Dialogue may feel empty")

    if not any(word in dialogue.lower() for word in ("but", "until", "then", "secret", "finally")):
        score -= 10
        warnings.append("Missing escalation or curiosity trigger")

    if not title.strip():
        score -= 5
        warnings.append("Missing concept title")

    return RetentionScore(max(score, 0), warnings)
