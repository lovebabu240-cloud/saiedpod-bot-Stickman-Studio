"""Offline narration using eSpeak/eSpeak NG when installed."""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import imageio_ffmpeg


@dataclass
class VoiceProfile:
    name: str
    language: str = "en"
    speed_wpm: int = 155
    pitch: int = 48
    amplitude: int = 115
    variant: str = "neutral"


class VoiceGenerator:
    """Create WAV narration without requiring a paid TTS API.

    This keeps the stack zero cost while improving the spoken flow with:
    - sentence-aware pauses
    - light punctuation cleanup
    - configurable voice speed/pitch
    - post-processing normalization
    """

    def _sanitize_text(self, text: str) -> str:
        cleaned = (text or "").strip()
        if not cleaned:
            return ""

        cleaned = re.sub(r"\s+", " ", cleaned)
        cleaned = cleaned.replace("…", "...")
        cleaned = re.sub(r"\s+([,;:.!?])", r"\1", cleaned)
        cleaned = re.sub(r"([.!?])([A-Za-z])", r"\1 \2", cleaned)
        cleaned = re.sub(r"\b([A-Za-z])\1{2,}\b", r"\1\1", cleaned)
        return cleaned

    def _inject_pauses(self, text: str) -> str:
        if not text:
            return text

        # eSpeak understands commas and short breaks much better than raw long paragraphs.
        text = re.sub(r"([.!?])\s+", r"\1 <break time='300ms'/> ", text)
        text = re.sub(r"([,;:])\s+", r"\1 <break time='150ms'/> ", text)
        return text

    def _normalize_audio(self, path: Path) -> bool:
        ffmpeg = shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()
        if not ffmpeg:
            return False

        normalized = path.with_suffix(".normalized.wav")
        command = [
            ffmpeg,
            "-y",
            "-i",
            str(path),
            "-af",
            "highpass=f=80,lowpass=f=12000,loudnorm=I=-16:TP=-1.5:LRA=11",
            "-ar",
            "48000",
            "-ac",
            "1",
            str(normalized),
        ]
        try:
            subprocess.run(command, check=True, capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            if normalized.exists():
                normalized.unlink(missing_ok=True)
            return False

        if normalized.is_file() and normalized.stat().st_size > 0:
            path.unlink(missing_ok=True)
            normalized.replace(path)
            return True
        return False

    def generate(
        self,
        text: str,
        profile: VoiceProfile,
        output_path: str | Path | None = None,
    ) -> dict:
        result = {"text": text, "voice": profile.name, "status": "unavailable"}
        if not text.strip() or output_path is None:
            result["reason"] = "missing_text_or_output_path"
            return result

        executable = shutil.which("espeak-ng") or shutil.which("espeak")
        if not executable:
            result["reason"] = "espeak_not_installed"
            return result

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        processed_text = self._sanitize_text(text)
        processed_text = self._inject_pauses(processed_text)

        cmd = [
            executable,
            "-v",
            profile.language,
            "-s",
            str(max(110, min(profile.speed_wpm, 190))),
            "-p",
            str(max(0, min(profile.pitch, 99))),
            "-a",
            str(max(0, min(profile.amplitude, 200))),
            "-w",
            str(path),
            processed_text,
        ]

        try:
            subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=120)
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            result["reason"] = "speech_synthesis_failed"
            result["error"] = str(exc)[:300]
            return result

        if not path.is_file() or path.stat().st_size == 0:
            result["reason"] = "speech_file_not_created"
            return result

        normalized = self._normalize_audio(path)
        result.update({"status": "generated", "audio_path": str(path), "normalized": normalized})
        return result
