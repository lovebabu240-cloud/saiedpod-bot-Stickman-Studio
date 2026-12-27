"""Natural-first narration generation with a local fallback."""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

import imageio_ffmpeg


@dataclass
class VoiceProfile:
    name: str = "en-US-AriaNeural"
    language: str = "en"
    speed_wpm: int = 155


class VoiceGenerator:
    """Prefer a neural voice; fall back to eSpeak NG if the network voice is unavailable."""

    def _run_edge_tts(self, text: str, profile: VoiceProfile, output_path: Path) -> bool:
        executable = shutil.which("edge-tts")
        if not executable:
            return False

        mp3_path = output_path.with_suffix(".edge.mp3")
        voice_name = profile.name if "Neural" in profile.name else "en-US-AriaNeural"
        try:
            subprocess.run(
                [
                    executable,
                    "--voice",
                    voice_name,
                    "--rate=-4%",
                    "--text",
                    text,
                    "--write-media",
                    str(mp3_path),
                ],
                check=True,
                capture_output=True,
                text=True,
                timeout=45,
            )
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
            return output_path.is_file() and output_path.stat().st_size > 0
        except (OSError, subprocess.CalledProcessError, subprocess.TimeoutExpired):
            return False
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
        result = {
            "text": text,
            "voice": profile.name,
            "provider": "none",
            "status": "unavailable",
        }
        if not text.strip() or output_path is None:
            result["reason"] = "missing_text_or_output_path"
            return result

        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)

        if self._run_edge_tts(text, profile, path):
            result.update(
                {
                    "status": "generated",
                    "provider": "edge_tts_neural",
                    "audio_path": str(path),
                }
            )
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
