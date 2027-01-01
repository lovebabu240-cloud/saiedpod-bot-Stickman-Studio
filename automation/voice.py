"""Narration generation with Edge TTS when available and a local fallback."""

from __future__ import annotations

import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from wave import open as wave_open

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
    def _sentences(text: str) -> list[str]:
        parts = [part.strip() for part in re.split(r"(?<=[.!?])\s+", (text or "").strip()) if part.strip()]
        return parts or ([text.strip()] if text and text.strip() else [])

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

    @staticmethod
    def _sentence_rate(text: str, profile: VoiceProfile) -> str:
        lower = text.lower()
        base = profile.speed_wpm
        if "!" in text or any(word in lower for word in ("panic", "worst", "crazy", "chaos", "boom")):
            return "-6%"
        if "?" in text or any(word in lower for word in ("why", "how", "wait", "what")):
            return "-10%"
        if any(word in lower for word in ("finally", "realized", "twist", "ending", "solved")):
            return "-14%"
        if base >= 165:
            return "-4%"
        return "-8%"

    def _edge_tts_sentence(self, text: str, profile: VoiceProfile, output_path: Path) -> bool:
        if edge_tts is None:
            return False
        mp3_path = output_path.with_suffix(".mp3")
        try:
            communicator = edge_tts.Communicate(text, profile.name, rate=self._sentence_rate(text, profile))
            with mp3_path.open("wb") as audio_file:
                for chunk in communicator.stream_sync():
                    if chunk.get("type") == "audio":
                        audio_file.write(chunk["data"])
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
            subprocess.run(
                [ffmpeg, "-y", "-i", str(mp3_path), "-ac", "1", "-ar", "24000", "-c:a", "pcm_s16le", str(output_path)],
                check=True,
                capture_output=True,
                text=True,
                timeout=120,
            )
            return output_path.is_file() and output_path.stat().st_size > 0
        except Exception:
            return False
        finally:
            if mp3_path.exists():
                mp3_path.unlink()

    def _espeak_sentence(self, text: str, profile: VoiceProfile, output_path: Path) -> bool:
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

    @staticmethod
    def _concat_wavs(paths: list[Path], output_path: Path, pause_ms: int = 180) -> bool:
        valid_paths = [path for path in paths if path.is_file() and path.stat().st_size > 0]
        if not valid_paths:
            return False
        try:
            with wave_open(str(valid_paths[0]), "rb") as first:
                params = first.getparams()
                frames = [first.readframes(first.getnframes())]

            silence_frames = b""
            if pause_ms > 0:
                framerate = params.framerate or 24000
                channels = params.nchannels or 1
                sampwidth = params.sampwidth or 2
                silence_frames = b"\x00" * int(framerate * pause_ms / 1000) * channels * sampwidth

            for path in valid_paths[1:]:
                with wave_open(str(path), "rb") as wav_file:
                    if wav_file.getparams()[:4] != params[:4]:
                        return False
                    frames.append(silence_frames)
                    frames.append(wav_file.readframes(wav_file.getnframes()))

            with wave_open(str(output_path), "wb") as out:
                out.setparams(params)
                for chunk in frames:
                    out.writeframes(chunk)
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

        sentences = self._sentences(text)
        if not sentences:
            result["reason"] = "empty_narration"
            return result

        with tempfile.TemporaryDirectory(prefix="stickman_voice_") as temp_dir:
            temp_root = Path(temp_dir)
            sentence_paths: list[Path] = []
            for idx, sentence in enumerate(sentences, start=1):
                sentence_path = temp_root / f"sentence_{idx:02d}.wav"
                generated = self._edge_tts_sentence(sentence, profile, sentence_path)
                if not generated:
                    generated = self._espeak_sentence(sentence, profile, sentence_path)
                if not generated:
                    result["reason"] = "no_tts_provider_available"
                    return result
                sentence_paths.append(sentence_path)

            if not self._concat_wavs(sentence_paths, path):
                result["reason"] = "audio_concat_failed"
                return result

        result.update(
            {
                "provider": "edge_tts_neural" if edge_tts is not None else "espeak_ng_fallback",
                "status": "generated" if edge_tts is not None else "generated_fallback",
                "audio_path": str(path),
                "word_timestamps": self._synth_timestamps(text, path),
                "word_alignment_complete": edge_tts is not None,
            }
        )
        if edge_tts is None:
            result["reason"] = "neural_voice_unavailable"
        return result
