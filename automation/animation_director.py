"""Animation pacing helpers for Stickman Studio.

Provides deterministic rules for improving Shorts pacing before rendering.
"""

from __future__ import annotations

from typing import Any


class AnimationDirector:
    """Adds pacing and camera guidance to planned scenes."""

    def enhance(self, scenes: list[dict[str, Any]]) -> list[dict[str, Any]]:
        enhanced = []
        total = len(scenes or [])

        for index, scene in enumerate(scenes or [], start=1):
            item = dict(scene)
            item.setdefault("camera", "medium_push_in")
            item.setdefault("motion", [])

            if index == 1:
                item["camera"] = "fast_hook_zoom"
                item["pacing"] = "high"
            elif index == total:
                item["camera"] = "reaction_closeup"
                item["pacing"] = "payoff"
            else:
                item["pacing"] = "rising"

            enhanced.append(item)

        return enhanced
