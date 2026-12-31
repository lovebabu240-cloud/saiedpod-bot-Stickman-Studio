"""Narration generation with Edge TTS when available and a local fallback."""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from wave import open as wave_open
from typing import Any

import imageio_ffmpeg

try:
    import edge_tts  # type: ignore
except Exception:  # pragma: no cover - optional dependency
    edge_tts = None


@dataclass
class VoiceProfile:
    name: str = "en-US-AriaNeural"
    language: str = "en"
    speed_wpm: int = 155


class VoiceGenerator:
    @staticmethod
    def _tokens(text: str) -> list[str]:
        return re.findall(r"\S+", text or "")

    @staticmethod
    def _wav_duration(path: Path) -> float:
        try:
            with wave_open(str(path), "rb") as wav_file:
                frame_count = wav_file.getnframes()
                frame_rate = wav_file.getframerate() or 1
                return frame_count / float(frame_rate)
        except Exception:
            return 0.0

    def _synth_timestamps(self, text: str, output_path: Path) -> list[dict[str, Any]]:
        words = self._tokens(text)
        duration = self._wav_duration(output_path)
        if duration <= 0:
            duration = max(2.0, len(words) / 2.5)
        per_word = duration / max(1, len(words))
        current = 0.0
        result = []
        for word in words:
            result.append({"word": word, "start": round(current, 3), "end": round(current + per_word, 3)})
            current += per_word
        return result

    def _edge_tts(self, text: str, profile: VoiceProfile, output_path: Path) -> tuple[bool, list[dict[str, Any]]]:
        if edge_tts is None:
            return False, []
        mp3_path = output_path.with_suffix(".mp3")
        boundaries: list[dict[str, Any]] = []
        try:
            communicator = edge_tts.Communicate(text, profile.name, rate="-10%")
            with mp3_path.open("wb") as audio_file:
                for chunk in communicator.stream_sync():
                    if chunk.get("type") == "audio":
                        audio_file.write(chunk["data"])
                    elif chunk.get("type") == "WordBoundary":
                        boundaries.append(
                            {
                                "word": str(chunk.get("text") or "").strip(),
                                "start": float(chunk.get("offset", 0)) / 10_000_000.0,
                                "end": (float(chunk.get("offset", 0)) + float(chunk.get("duration", 0))) / 10_000_000.0,
                            }
                        )
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
            subprocess.run(
                [ffmpeg, "-y", "-i", str(mp3_path), "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", str(output_path)],
                check=True,
                capture_output=True,
                text=True,
                timeout=120,
            )
            return output_path.is_file() and output_path.stat().st_size > 0, boundaries
        except Exception:
            return False, []
        finally:
            if mp3_path.exists():
                mp3_path.unlink()

    def _espeak(self, text: str, profile: VoiceProfile, output_path: Path) -> bool:
        executable = shutil.which("espeak-ng") or shutil.which("espeak")
        if not executable:
            return False
        try:
            subprocess.run(
                [executable, "-v", "en-us+f3", "-s", str(profile.speed_wpm), "-w", str(output_path), text],
                check=True,
                capture_output=True,
                text=True,
                timeout=120,
            )
            return output_path.is_file() and output_path.stat().st_size > 0
        except Exception:
            return False

    def generate(self, text: str, profile: VoiceProfile, output_path: str | Path | None = None) -> dict[str, Any]:
        result = {
            "text": text,
            "voice": profile.name,
            "provider": "none",
            "status": "unavailable",
            "word_count": len(self._tokens(text)),
            "word_timestamps": [],
            "word_alignment_complete": False,
        }
        if not text.strip() or output_path is None:
            result["reason"] = "missing_text_or_output_path"
            return result

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        generated, timestamps = self._edge_tts(text, profile, path)
        if generated:
            result.update(
                {
                    "provider": "edge_tts_neural",
                    "status": "generated",
                    "audio_path": str(path),
                    "word_timestamps": timestamps or self._synth_timestamps(text, path),
                    "word_alignment_complete": bool(timestamps),
                }
            )
            return result

        if self._espeak(text, profile, path):
            result.update(
                {
                    "provider": "espeak_ng_fallback",
                    "status": "generated_fallback",
                    "audio_path": str(path),
                    "word_timestamps": self._synth_timestamps(text, path),
                    "word_alignment_complete": False,
                    "reason": "neural_voice_unavailable",
                }
            )
            return result

        result["reason"] = "no_tts_provider_available"
        return result
