"""Turn a script into short visual beats."""

from __future__ import annotations

import re
from typing import Iterable


class ScenePlanner:
    MIN_SCENES = 12
    TARGET_SCENES = 14
    MAX_SCENES = 16

    @staticmethod
    def _sentences(script: str) -> list[str]:
        parts = [part.strip() for part in re.split(r"(?<=[.!?])\s+", (script or "").strip()) if part.strip()]
        return parts or [script.strip()] if script and script.strip() else []

    @staticmethod
    def _keywords(text: str) -> set[str]:
        return {word.lower() for word in re.findall(r"[a-zA-Z']+", text or "")}

    def _background_for(self, text: str, index: int, total: int) -> str:
        words = self._keywords(text)
        if index == total:
            return "deadline"
        if {"teacher", "class", "school", "homework", "board", "desk"} & words:
            return "classroom"
        if {"hall", "hallway", "corridor", "door"} & words:
            return "hallway"
        if {"home", "kitchen", "bedroom", "room", "house"} & words:
            return "home"
        if {"office", "meeting", "principal"} & words:
            return "office"
        if {"outside", "street", "bus", "park"} & words:
            return "street"
        if {"clock", "deadline", "time", "late"} & words:
            return "deadline"
        if index <= 2:
            return "classroom"
        if index <= max(4, total // 2):
            return "home" if index % 2 else "classroom"
        return "hallway" if index % 2 else "office"

    def _emotion_for(self, text: str, index: int, total: int) -> str:
        words = self._keywords(text)
        if index == 1:
            return "nervous"
        if index == total:
            return "relieved" if {"finished", "solved", "realized", "won"} & words else "embarrassed"
        if {"panic", "worst", "trouble", "wrong", "caught"} & words:
            return "panic"
        if {"think", "realized", "understand", "finally"} & words:
            return "realize"
        if {"laugh", "funny", "smile"} & words:
            return "smile"
        if {"wait", "hold", "stop"} & words:
            return "startled"
        return "talking"

    def _pose_for(self, text: str, index: int, total: int) -> str:
        words = self._keywords(text)
        if index == total:
            return "react"
        if {"run", "rush", "panic", "fix", "stop", "hurry"} & words:
            return "run"
        if {"think", "realized", "check", "look", "notice"} & words:
            return "think"
        if {"ask", "question", "why", "how", "say"} & words:
            return "talk"
        if index == 1:
            return "talk"
        return "react" if index % 2 == 0 else "think"

    def _camera_for(self, text: str, index: int, total: int) -> str:
        words = self._keywords(text)
        if index == 1:
            return "closeup_hook"
        if index == total:
            return "pullback_ending"
        if {"panic", "caught", "wrong", "boom"} & words:
            return "shake"
        if {"realized", "finally", "twist", "reveal"} & words:
            return "zoom_reveal"
        if {"run", "rush", "hurry"} & words:
            return "tracking"
        return "gentle_pan"

    def _beat_role(self, index: int, total: int, text: str) -> str:
        if index == 1:
            return "hook"
        if index == total:
            return "ending"
        if index <= max(3, total // 3):
            return "setup"
        if index <= max(6, (total * 2) // 3):
            return "escalation"
        if {"finally", "twist", "reveal", "realized"} & self._keywords(text):
            return "twist"
        return "payoff"

    def _split_sentence(self, sentence: str, desired_parts: int) -> list[str]:
        words = re.findall(r"\S+", sentence)
        if not words:
            return []
        desired_parts = max(1, min(desired_parts, len(words)))
        base = len(words) // desired_parts
        extra = len(words) % desired_parts
        chunks: list[str] = []
        start = 0
        for part_index in range(desired_parts):
            size = base + (1 if part_index < extra else 0)
            if size <= 0:
                size = 1
            chunk = words[start : start + size]
            start += size
            if chunk:
                chunks.append(" ".join(chunk))
        if start < len(words) and chunks:
            chunks[-1] = f"{chunks[-1]} {' '.join(words[start:])}".strip()
        return chunks

    def _build_beats(self, sentences: Iterable[str]) -> list[str]:
        beats: list[str] = []
        sentence_list = list(sentences)
        if not sentence_list:
            return beats

        for sentence in sentence_list:
            words = re.findall(r"\S+", sentence)
            if len(words) <= 8:
                beats.append(sentence.strip())
            elif len(words) <= 16:
                beats.extend(self._split_sentence(sentence, 2))
            else:
                beats.extend(self._split_sentence(sentence, 3))

        while len(beats) < self.MIN_SCENES and beats:
            longest_index = max(range(len(beats)), key=lambda idx: len(re.findall(r"\S+", beats[idx])))
            beat = beats.pop(longest_index)
            words = re.findall(r"\S+", beat)
            midpoint = max(1, len(words) // 2)
            left = " ".join(words[:midpoint]).strip()
            right = " ".join(words[midpoint:]).strip()
            if left:
                beats.insert(longest_index, left)
            if right:
                beats.insert(longest_index + (1 if left else 0), right)
            if len(words) <= 2:
                beats.insert(longest_index, beat)
                break

        if len(beats) > self.MAX_SCENES:
            merged: list[str] = []
            cursor = 0
            target = self.TARGET_SCENES
            remaining = len(beats)
            while cursor < len(beats):
                take = max(1, round(remaining / target))
                merged.append(" ".join(beats[cursor : cursor + take]).strip())
                cursor += take
                remaining = len(beats) - cursor
                target = max(1, target - 1)
            beats = [beat for beat in merged if beat]

        return beats

    def plan(self, script: str) -> list[dict]:
        script = (script or "").strip()
        if not script:
            return []

        sentences = self._sentences(script)
        beats = self._build_beats(sentences)
        if not beats:
            return []

        total = len(beats)
        word_offsets: list[int] = []
        cursor = 0
        for beat in beats:
            word_offsets.append(cursor)
            cursor += len(re.findall(r"\b[\w'-]+\b", beat))

        scenes: list[dict] = []
        for idx, beat in enumerate(beats, start=1):
            words = re.findall(r"\b[\w'-]+\b", beat)
            duration = max(2, min(4, round(len(words) / 3) or 2))
            if idx == total:
                duration = max(duration, 4)

            background = self._background_for(beat, idx, total)
            scene_type = self._beat_role(idx, total, beat)
            caption = beat if len(beat) <= 110 else f"{beat[:107].rstrip()}..."
            pose = self._pose_for(beat, idx, total)
            camera = self._camera_for(beat, idx, total)
            scenes.append(
                {
                    "index": idx,
                    "title": f"Shot {idx:02d}",
                    "caption": caption,
                    "subtitle": caption,
                    "description": beat,
                    "line": beat,
                    "word_start": word_offsets[idx - 1],
                    "word_end": word_offsets[idx - 1] + len(words),
                    "duration_seconds": duration,
                    "characters": ["stickman", "teacher" if "teacher" in self._keywords(beat) else "supporting"],
                    "actions": [pose],
                    "visual_action": pose,
                    "emotion": self._emotion_for(beat, idx, total),
                    "background": background,
                    "camera": camera,
                    "camera_motion": camera,
                    "transition": "cut" if idx < total else "hold",
                    "scene_type": scene_type,
                    "is_final": idx == total,
                    "caption_style": "hook" if idx == 1 else ("ending" if idx == total else "standard"),
                }
            )

        return scenes
