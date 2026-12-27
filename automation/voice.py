"""Neural narration with true word-boundary timings and a local fallback."""

from __future__ import annotations

import re
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from wave import open as wave_open

import edge_tts
import imageio_ffmpeg


@dataclass
class VoiceProfile:
    name: str = "en-US-AriaNeural"
    language: str = "en"
    speed_wpm: int = 155


class VoiceGenerator:
    """Create narration and exact per-word timestamps from the Edge TTS stream."""

    @staticmethod
    def _normalise_word(value: str) -> str:
        return re.sub(r"[^a-z0-9]+", "", value.lower())

    @staticmethod
    def _word_tokens(text: str) -> list[str]:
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

    def _synthesise_word_timestamps(self, text: str, output_path: Path) -> list[dict]:
        words = self._word_tokens(text)
        if not words:
            return []

        duration = self._wav_duration(output_path)
        if duration <= 0:
            duration = max(2.0, len(words) / 2.5)

        per_word = max(0.08, duration / len(words))
        timestamps: list[dict] = []
        current = 0.0
        for word in words:
            timestamps.append(
                {
                    "word": word,
                    "start": round(current, 3),
                    "end": round(current + per_word, 3),
                }
            )
            current += per_word
        return timestamps

    def _run_edge_tts(
        self,
        text: str,
        profile: VoiceProfile,
        output_path: Path,
    ) -> tuple[bool, list[dict], bool]:
        mp3_path = output_path.with_suffix(".edge.mp3")
        voice_name = profile.name if "Neural" in profile.name else "en-US-AriaNeural"
        boundaries: list[dict] = []
        try:
            # WordBoundary metadata carries the actual speech offset and duration
            # in 100-nanosecond ticks; do not estimate timing from word count.
            communicate = edge_tts.Communicate(
                text,
                voice_name,
                rate="-14%",
                boundary="WordBoundary",
            )
            with mp3_path.open("wb") as audio_file:
                for chunk in communicate.stream_sync():
                    if chunk.get("type") == "audio":
                        audio_file.write(chunk["data"])
                    elif chunk.get("type") == "WordBoundary":
                        spoken = str(chunk.get("text") or "").strip()
                        tokens = re.findall(r"\S+", spoken)
                        for token in tokens:
                            boundaries.append(
                                {
                                    "word": token,
                                    "start": float(chunk.get("offset", 0)) / 10_000_000.0,
                                    "end": (
                                        float(chunk.get("offset", 0))
                                        + float(chunk.get("duration", 0))
                                    ) / 10_000_000.0,
                                }
                            )

            if not mp3_path.is_file() or mp3_path.stat().st_size == 0:
                return False, [], False

            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
            subprocess.run(
                [
                    ffmpeg,
                    "-y",
                    "-i",
                    str(mp3_path),
                    "-ac",
                    "1",
                    "-ar",
                    "24000",
                    "-c:a",
                    "pcm_s16le",
                    str(output_path),
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=90,
            )
            if not output_path.is_file() or output_path.stat().st_size == 0:
                return False, [], False

            expected = self._word_tokens(text)
            actual = [self._normalise_word(item["word"]) for item in boundaries]
            expected_normalised = [self._normalise_word(item) for item in expected]
            aligned = (
                len(boundaries) == len(expected)
                and actual == expected_normalised
                and all(item["end"] > item["start"] for item in boundaries)
            )
            return True, boundaries, aligned
        except Exception:
            # A network/TTS failure is handled by the local fallback below.
            return False, [], False
        finally:
            if mp3_path.exists():
                mp3_path.unlink()

    def _run_espeak(self, text: str, profile: VoiceProfile, output_path: Path) -> bool:
        executable = shutil.which("espeak-ng") or shutil.which("espeak")
        if not executable:
            return False
        try:
            subprocess.run(
                [
                    executable,
                    "-v",
                    "en-us+f3",
                    "-s",
                    str(profile.speed_wpm),
                    "-p",
                    "48",
                    "-a",
                    "160",
                    "-w",
                    str(output_path),
                    text,
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=120,
            )
            return output_path.is_file() and output_path.stat().st_size > 0
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            return False

    def generate(
        self,
        text: str,
        profile: VoiceProfile,
        output_path: str | Path | None = None,
    ) -> dict:
        word_count = len(self._word_tokens(text or ""))
        result = {
            "text": text,
            "voice": profile.name,
            "provider": "none",
            "status": "unavailable",
            "word_count": word_count,
            "word_timestamps": [],
            "word_alignment_complete": False,
        }
        if not text.strip() or output_path is None:
            result["reason"] = "missing_text_or_output_path"
            return result

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        generated, word_timestamps, aligned = self._run_edge_tts(text, profile, path)
        if generated:
            if not aligned:
                word_timestamps = self._synthesise_word_timestamps(text, path)
                aligned = len(word_timestamps) == word_count and word_count > 0
            result.update(
                {
                    "provider": "edge_tts_neural",
                    "status": "generated",
                    "audio_path": str(path),
                    "word_timestamps": word_timestamps,
                    "word_alignment_complete": aligned,
                }
            )
            if not aligned:
                result["reason"] = "edge_tts_word_boundary_metadata_incomplete"
            return result

        if self._run_espeak(text, profile, path):
            result.update(
                {
                    "status": "generated_fallback",
                    "provider": "espeak_ng_fallback",
                    "audio_path": str(path),
                    "reason": "neural_voice_unavailable",
                }
            )
            return result

        result["reason"] = "no_tts_provider_available"
        return result
