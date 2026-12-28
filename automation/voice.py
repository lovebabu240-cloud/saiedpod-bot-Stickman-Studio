'''Offline narration with Kokoro ONNX and eSpeak NG fallback.'''

from __future__ import annotations

import hashlib
import logging
import os
import re
import shutil
import subprocess
import urllib.request
import wave
from dataclasses import dataclass
from pathlib import Path

import imageio_ffmpeg

log = logging.getLogger("stickman_studio.voice")


# Official Kokoro-ONNX model-files-v1.1 release assets. The INT8 graph is
# substantially smaller than FP32 while retaining a good quality/size balance.
_KOKORO_MODEL_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/"
    "model-files-v1.1/kokoro-v1.0.int8.onnx"
)
_KOKORO_MODEL_SHA256 = "ae315a79b623f244700e4afb9246c46a26066782e049ba174bf3ba433970ee9c"
_KOKORO_VOICES_URL = (
    "https://github.com/thewh1teagle/kokoro-onnx/releases/download/"
    "model-files-v1.1/voices-v1.0.bin"
)
_KOKORO_VOICES_SHA256 = "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"


@dataclass
class VoiceProfile:
    name: str
    language: str = "en"
    speed_wpm: int = 158
    pitch: int = 52
    amplitude: int = 120
    gap_ms: int = 3
    variant: str = "narrative"


class VoiceGenerator:
    """Generate narration locally; prefer Kokoro and retain eSpeak as fallback."""

    def __init__(self) -> None:
        self._kokoro = None

    def _sanitize_text(self, text: str) -> str:
        cleaned = re.sub(r"\s+", " ", (text or "").strip())
        if not cleaned:
            return ""
        cleaned = cleaned.replace("…", "...")
        cleaned = cleaned.replace("—", ", ")
        cleaned = cleaned.replace("–", ", ")
        cleaned = re.sub(r"\s+([,;:.!?])", r"\1", cleaned)
        cleaned = re.sub(r"([.!?])([A-Za-z])", r"\1 \2", cleaned)
        cleaned = re.sub(r"\b([A-Za-z])\1{2,}\b", r"\1\1", cleaned)
        cleaned = re.sub(r"\.{4,}", "...", cleaned)
        return cleaned

    def _inject_pauses(self, text: str) -> str:
        if not text:
            return text
        text = re.sub(r'([.!?])\s+', r'\1 <break time="300ms"/> ', text)
        text = re.sub(r'([,;:])\s+', r'\1 <break time="130ms"/> ', text)
        return re.sub(r"\s{2,}", " ", text)

    def _apply_variant(self, profile: VoiceProfile) -> VoiceProfile:
        if profile.variant == "energetic":
            return VoiceProfile(profile.name, profile.language, 180, 56, 126, 2, "energetic")
        if profile.variant == "calm":
            return VoiceProfile(profile.name, profile.language, 148, 46, 112, 5, "calm")
        if profile.variant == "dramatic":
            return VoiceProfile(profile.name, profile.language, 154, 54, 124, 4, "dramatic")
        return profile

    def _cache_dir(self) -> Path:
        configured = os.getenv("KOKORO_CACHE_DIR")
        if configured:
            return Path(configured).expanduser()
        return Path.home() / ".cache" / "stickman-studio" / "kokoro"

    def _download_verified(self, url: str, destination: Path, expected_sha256: str) -> Path:
        """Download one model file atomically and verify its pinned SHA-256."""
        if destination.is_file():
            digest = hashlib.sha256(destination.read_bytes()).hexdigest()
            if digest == expected_sha256:
                return destination
            destination.unlink(missing_ok=True)

        destination.parent.mkdir(parents=True, exist_ok=True)
        partial = destination.with_suffix(destination.suffix + ".part")
        digest = hashlib.sha256()
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "StickmanStudio/1.0"},
        )
        try:
            with urllib.request.urlopen(request, timeout=90) as response, partial.open("wb") as handle:
                while True:
                    chunk = response.read(1024 * 1024)
                    if not chunk:
                        break
                    handle.write(chunk)
                    digest.update(chunk)

            actual = digest.hexdigest()
            if actual != expected_sha256:
                raise RuntimeError(
                    f"SHA-256 mismatch for {destination.name}: expected {expected_sha256}, got {actual}"
                )
            partial.replace(destination)
        except Exception:
            partial.unlink(missing_ok=True)
            raise
        return destination

    def _load_kokoro(self):
        """Load the quantized local Kokoro model once per VoiceGenerator."""
        if self._kokoro is not None:
            return self._kokoro

        from kokoro_onnx import Kokoro

        cache_dir = self._cache_dir()
        model_path = self._download_verified(
            _KOKORO_MODEL_URL,
            cache_dir / "kokoro-v1.0.int8.onnx",
            _KOKORO_MODEL_SHA256,
        )
        voices_path = self._download_verified(
            _KOKORO_VOICES_URL,
            cache_dir / "voices-v1.0.bin",
            _KOKORO_VOICES_SHA256,
        )
        self._kokoro = Kokoro(str(model_path), str(voices_path))
        return self._kokoro

    def _kokoro_speed(self, profile: VoiceProfile) -> float:
        default = 1.08 if profile.variant == "energetic" else 1.0
        try:
            speed = float(os.getenv("KOKORO_SPEED", str(default)))
        except ValueError:
            speed = default
        return max(0.80, min(speed, 1.20))

    def _write_float_wav(self, path: Path, samples, sample_rate: int) -> None:
        """Write Kokoro float samples as standard mono PCM16 WAV without extra packages."""
        import numpy as np

        audio = np.asarray(samples, dtype=np.float32).reshape(-1)
        if audio.size == 0 or not np.isfinite(audio).all():
            raise RuntimeError("Kokoro returned empty or invalid audio samples.")
        peak = float(np.max(np.abs(audio)))
        if peak > 1.0:
            audio = audio / peak
        pcm = (np.clip(audio, -1.0, 1.0) * 32767.0).astype("<i2")

        path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(path), "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(int(sample_rate))
            wav_file.writeframes(pcm.tobytes())

    def _dialogue_voice_segments(self, text: str, available: set[str], base_voice: str):
        """Split quoted dialogue and select character voices from nearby attribution."""
        robot_voice = os.getenv("KOKORO_ROBOT_VOICE", "am_michael").strip() or base_voice
        stickman_voice = os.getenv("KOKORO_CHARACTER_VOICE", "am_adam").strip() or base_voice
        if robot_voice not in available:
            robot_voice = base_voice
        if stickman_voice not in available:
            stickman_voice = base_voice

        pattern = re.compile(r'[“"]([^”"]+)[”"]')
        matches = list(pattern.finditer(text or ""))
        if not matches:
            return [(self._sanitize_text(text), base_voice)], {}

        segments = []
        dialogue_voices = {}
        cursor = 0
        for match in matches:
            prefix = (text or "")[cursor:match.start()]
            if prefix.strip():
                segments.append((self._sanitize_text(prefix), base_voice))

            before = (text or "")[max(0, match.start() - 100):match.start()].lower()
            after = (text or "")[match.end():match.end() + 90].lower()
            robot_cues = (
                "labels it", "screen flashes", "screen reads", "prints",
                "display flashes", "announces", "robot says", "machine says",
            )
            stickman_attribution = re.compile(
                r"\\b(?:stickman|he)\\s+(?:orders|says|yells|shouts|asks|begs|cries)\\s*[,.:]?\\s*$",
                flags=re.IGNORECASE,
            )
            stickman_after = re.compile(
                r"^\\s*(?:stickman|he)\\s+(?:orders|says|yells|shouts|asks|begs|cries)\\b",
                flags=re.IGNORECASE,
            )

            if stickman_attribution.search(before):
                speaker, selected_voice = "stickman", stickman_voice
            elif stickman_after.search(after):
                speaker, selected_voice = "stickman", stickman_voice
            elif any(cue in before for cue in robot_cues):
                speaker, selected_voice = "robot", robot_voice
            else:
                speaker, selected_voice = "stickman", stickman_voice

            dialogue_voices[speaker] = selected_voice
            segments.append((self._sanitize_text(match.group(1)), selected_voice))
            cursor = match.end()

        suffix = (text or "")[cursor:]
        if suffix.strip():
            segments.append((self._sanitize_text(suffix), base_voice))
        return [(segment, voice) for segment, voice in segments if segment], dialogue_voices

    def _generate_kokoro(self, text: str, profile: VoiceProfile, path: Path) -> dict[str, object]:
        import numpy as np

        engine = self._load_kokoro()
        available = set(engine.get_voices())
        voice = os.getenv("KOKORO_VOICE", "af_heart").strip() or "af_heart"
        if voice not in available:
            raise ValueError(f"Kokoro voice {voice!r} is unavailable. Available voices: {sorted(available)}")

        segments, dialogue_voices = self._dialogue_voice_segments(text, available, voice)
        speed = self._kokoro_speed(profile)
        lang = os.getenv("KOKORO_LANG", "en-us")
        audio_parts = []
        sample_rate = None
        silence_gap = 0.10

        for index, (segment_text, segment_voice) in enumerate(segments):
            samples, current_rate = engine.create(
                segment_text,
                voice=segment_voice,
                speed=speed,
                lang=lang,
            )
            samples = np.asarray(samples, dtype=np.float32).reshape(-1)
            if samples.size == 0:
                continue
            if sample_rate is None:
                sample_rate = int(current_rate)
            elif int(current_rate) != sample_rate:
                raise RuntimeError("Kokoro returned inconsistent sample rates between speech segments.")
            audio_parts.append(samples)
            if index < len(segments) - 1:
                audio_parts.append(np.zeros(int(sample_rate * silence_gap), dtype=np.float32))

        if not audio_parts or sample_rate is None:
            raise RuntimeError("Kokoro returned no speech segments.")
        combined = np.concatenate(audio_parts)
        self._write_float_wav(path, combined, sample_rate)
        return {
            "base_voice": voice,
            "dialogue_voices": dialogue_voices,
            "segment_count": len(segments),
            "available_character_voices": {
                "stickman": os.getenv("KOKORO_CHARACTER_VOICE", "am_adam") in available,
                "robot": os.getenv("KOKORO_ROBOT_VOICE", "am_michael") in available,
            },
        }

    def _wav_duration(self, path: Path) -> float:
        """Return the actual WAV duration after synthesis/normalization."""
        with wave.open(str(path), "rb") as audio:
            rate = audio.getframerate()
            return audio.getnframes() / float(rate) if rate else 0.0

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
            normalized.unlink(missing_ok=True)
            return False

        if normalized.is_file() and normalized.stat().st_size > 0:
            path.unlink(missing_ok=True)
            normalized.replace(path)
            return True
        return False

    def _generate_espeak(self, text: str, profile: VoiceProfile, path: Path) -> None:
        executable = shutil.which("espeak-ng") or shutil.which("espeak")
        if not executable:
            raise RuntimeError("Neither Kokoro nor eSpeak NG is available.")

        processed_text = self._inject_pauses(self._sanitize_text(text))
        command = [
            executable,
            "-m",
            "-v",
            profile.language,
            "-s",
            str(max(110, min(profile.speed_wpm, 190))),
            "-p",
            str(max(0, min(profile.pitch, 99))),
            "-a",
            str(max(0, min(profile.amplitude, 200))),
            "-g",
            str(max(1, min(profile.gap_ms, 20))),
            "-w",
            str(path),
            processed_text,
        ]
        subprocess.run(command, check=True, capture_output=True, text=True, timeout=120)

        if not path.is_file() or path.stat().st_size == 0:
            raise RuntimeError("eSpeak did not create a non-empty WAV file.")

    def generate(
        self,
        text: str,
        profile: VoiceProfile,
        output_path: str | Path | None = None,
    ) -> dict:
        result = {
            "text": text,
            "voice": profile.name,
            "status": "unavailable",
            "engine": None,
        }
        if not (text or "").strip() or output_path is None:
            result["reason"] = "missing_text_or_output_path"
            return result

        profile = self._apply_variant(profile)
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        requested_engine = os.getenv("VOICE_ENGINE", "auto").strip().lower()
        if requested_engine not in {"auto", "kokoro", "espeak"}:
            result["reason"] = f"unsupported_voice_engine:{requested_engine}"
            return result

        if requested_engine != "espeak":
            try:
                voice_info = self._generate_kokoro(text, profile, path)
                result["voice"] = voice_info["base_voice"]
                result["dialogue_voices"] = voice_info["dialogue_voices"]
                result["speech_segments"] = voice_info["segment_count"]
                result["available_character_voices"] = voice_info["available_character_voices"]
                result["engine"] = "kokoro-onnx"
                result["normalized"] = self._normalize_audio(path)
                result["duration_seconds"] = round(self._wav_duration(path), 3)
                result.update({"status": "generated", "audio_path": str(path)})
                return result
            except Exception as exc:
                fallback_reason = f"{type(exc).__name__}: {exc}"[:400]
                result["kokoro_fallback_reason"] = fallback_reason
                log.warning("Kokoro synthesis unavailable; falling back to eSpeak: %s", fallback_reason)

        try:
            self._generate_espeak(text, profile, path)
        except (OSError, RuntimeError, subprocess.CalledProcessError, subprocess.TimeoutExpired) as exc:
            result["reason"] = "speech_synthesis_failed"
            result["error"] = str(exc)[:300]
            return result

        result["engine"] = "espeak-ng"
        result["voice"] = profile.name
        result["normalized"] = self._normalize_audio(path)
        result["duration_seconds"] = round(self._wav_duration(path), 3)
        result.update({"status": "generated", "audio_path": str(path)})
        return result
