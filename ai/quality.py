"""Pre-upload script and render quality checks."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any


class QualityChecker:
    def __init__(self, min_length: int = 20):
        self.min_length = min_length

    def check_text(self, text: str) -> dict[str, Any]:
        text = (text or "").strip()
        words = re.findall(r"\b[\w'-]+\b", text)
        issues: list[str] = []
        if len(text) < self.min_length:
            issues.append("content_too_short")
        if not 85 <= len(words) <= 115:
            issues.append("script_outside_85_to_115_words")
        if "?" not in text[:110] and not re.search(r"\b(wait|look|imagine|watch|why|how)\b", text[:100], re.I):
            issues.append("weak_opening_hook")
        if not re.search(r"\b(real problem|twist|reveal|finally|payoff)\b", text, re.I):
            issues.append("missing_twist_or_payoff")
        if not re.search(r"\b(finished|done|solved|ending|ended|won|learned|realized)\b", text, re.I):
            issues.append("missing_clear_finish")
        return {"passed": not issues, "issues": issues, "word_count": len(words), "score": max(0, 100 - 20 * len(issues))}

    def check_render(self, render: dict[str, Any], voice: dict[str, Any] | None = None) -> dict[str, Any]:
        issues: list[str] = []
        video_path = Path(str(render.get("video_path") or ""))
        if not video_path.is_file() or video_path.stat().st_size == 0:
            issues.append("video_file_missing_or_empty")
        if int(render.get("width") or 0) != 1080 or int(render.get("height") or 0) != 1920:
            issues.append("render_not_full_hd_vertical")
        if int(render.get("fps") or 0) < 24:
            issues.append("frame_rate_too_low")
        if int(render.get("scene_count") or 0) < 12:
            issues.append("too_few_scenes")
        if int(render.get("unique_background_count") or 0) < 3:
            issues.append("backgrounds_not_varied")
        if not render.get("ending_scene_present"):
            issues.append("missing_ending_scene")
        if not render.get("ending_card_present"):
            issues.append("missing_ending_card")
        if not render.get("voice_present"):
            issues.append("voice_missing")
        if not render.get("word_level_captions"):
            issues.append("captions_not_synced")
        if render.get("scene_timing_mode") != "scene_beat_sync":
            issues.append("scene_timing_not_beat_sync")
        if render.get("audio") not in {"voice_music_sfx_mixed", "voice_only", "music_only_no_voice"}:
            issues.append("bad_audio_flag")
        return {"passed": not issues, "issues": issues}
