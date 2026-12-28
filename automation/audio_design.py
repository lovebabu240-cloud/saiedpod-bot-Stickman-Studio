"""Original low-volume music bed and scene-timed sound effects."""

from __future__ import annotations

import logging
import shutil
import subprocess
import wave
from pathlib import Path
from typing import Any

import imageio_ffmpeg
import numpy as np

log = logging.getLogger("stickman_studio.audio_design")


class AudioDesigner:
    """Create simple royalty-free audio layers locally and duck them under narration."""

    sample_rate = 48_000

    def __init__(self, output_dir: str | Path = "artifacts/audio") -> None:
        self.output_dir = Path(output_dir)

    def _write_pcm(self, path: Path, samples: np.ndarray) -> None:
        audio = np.asarray(samples, dtype=np.float32).reshape(-1)
        audio = np.nan_to_num(audio, nan=0.0, posinf=0.0, neginf=0.0)
        pcm = (np.clip(audio, -1.0, 1.0) * 32767.0).astype("<i2")
        path.parent.mkdir(parents=True, exist_ok=True)
        with wave.open(str(path), "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(self.sample_rate)
            output.writeframes(pcm.tobytes())

    def _render_music(self, duration: float, path: Path) -> None:
        """Generate an original, soft upbeat synth bed; no stock music is used."""
        duration = max(1.0, float(duration))
        count = int(round(duration * self.sample_rate))
        time = np.arange(count, dtype=np.float32) / self.sample_rate
        music = np.zeros(count, dtype=np.float32)

        beat = 60.0 / 112.0
        bar = beat * 4.0
        chords = (
            (130.81, 164.81, 196.00),  # C major
            (98.00, 123.47, 146.83),   # G major
            (110.00, 130.81, 164.81),  # A minor
            (87.31, 110.00, 130.81),   # F major
        )

        bar_count = int(np.ceil(duration / bar))
        for bar_index in range(bar_count):
            start = int(round(bar_index * bar * self.sample_rate))
            end = min(count, int(round((bar_index + 1) * bar * self.sample_rate)))
            if end <= start:
                continue
            local = time[start:end] - (bar_index * bar)
            envelope = np.minimum(1.0, local / 0.18)
            envelope *= np.minimum(1.0, np.maximum(0.0, (bar - local) / 0.30))
            chord = chords[bar_index % len(chords)]
            pad = np.zeros(end - start, dtype=np.float32)
            for frequency in chord:
                pad += (
                    np.sin(2.0 * np.pi * frequency * local)
                    + 0.18 * np.sin(2.0 * np.pi * frequency * 2.0 * local)
                ) / len(chord)
            music[start:end] += 0.032 * envelope * pad

        # Gentle plucked notes add forward motion without competing with speech.
        notes = (523.25, 587.33, 659.25, 783.99, 659.25, 587.33, 523.25, 392.00)
        note_step = beat / 2.0
        for note_index, start_time in enumerate(np.arange(0.0, duration, note_step)):
            start = int(round(start_time * self.sample_rate))
            end = min(count, start + int(0.22 * self.sample_rate))
            if end <= start:
                continue
            local = np.arange(end - start, dtype=np.float32) / self.sample_rate
            pluck = np.sin(2.0 * np.pi * notes[note_index % len(notes)] * local)
            music[start:end] += 0.014 * np.exp(-local * 15.0) * pluck

        rng = np.random.default_rng(9173)
        kick_duration = 0.18
        kick_count = int(np.ceil(duration / (beat * 2.0)))
        for kick_index in range(kick_count):
            start_time = kick_index * beat * 2.0
            start = int(round(start_time * self.sample_rate))
            end = min(count, start + int(kick_duration * self.sample_rate))
            if end <= start:
                continue
            local = np.arange(end - start, dtype=np.float32) / self.sample_rate
            sweep = 78.0 - 25.0 * (local / kick_duration)
            phase = 2.0 * np.pi * np.cumsum(sweep) / self.sample_rate
            music[start:end] += 0.042 * np.exp(-local * 19.0) * np.sin(phase)

        for hat_time in np.arange(0.0, duration, beat):
            start = int(round(hat_time * self.sample_rate))
            end = min(count, start + int(0.035 * self.sample_rate))
            if end <= start:
                continue
            local = np.arange(end - start, dtype=np.float32) / self.sample_rate
            noise = rng.standard_normal(end - start).astype(np.float32)
            music[start:end] += 0.0035 * np.exp(-local * 125.0) * noise

        # Keep the source bed alive to the final sample. The mixer applies
        # the only fade-out, after narration, so the music is not faded twice.
        fade_in = np.minimum(1.0, time / 0.8)
        music *= fade_in
        self._write_pcm(path, music)

    def _effect(self, kind: str, seed: int) -> np.ndarray:
        """Synthesize a short original transition effect."""
        duration = 0.48
        count = int(duration * self.sample_rate)
        time = np.arange(count, dtype=np.float32) / self.sample_rate
        progress = time / duration
        rng = np.random.default_rng(seed)
        noise = rng.standard_normal(count).astype(np.float32)

        if kind == "whoosh":
            envelope = np.sin(np.pi * progress) ** 1.5
            sweep_phase = 2.0 * np.pi * (180.0 * time + 430.0 * time * time)
            sound = 0.60 * noise + 0.40 * np.sin(sweep_phase)
            return (0.12 * envelope * sound).astype(np.float32)

        if kind == "tap":
            return (
                0.18 * np.exp(-time * 34.0) * np.sin(2.0 * np.pi * 920.0 * time)
                + 0.035 * np.exp(-time * 90.0) * noise
            ).astype(np.float32)

        if kind == "stutter":
            gate = ((np.floor(time / 0.075) % 2.0) == 0.0).astype(np.float32)
            envelope = np.exp(-time * 3.0) * gate
            return (0.055 * envelope * noise).astype(np.float32)

        if kind == "record-scratch":
            sweep = 820.0 - 650.0 * progress
            phase = 2.0 * np.pi * np.cumsum(sweep) / self.sample_rate
            envelope = np.sin(np.pi * np.minimum(1.0, progress * 1.4)) ** 1.2
            return (0.11 * envelope * np.sin(phase) + 0.045 * envelope * noise).astype(np.float32)

        # impact / punchline
        thump = np.sin(2.0 * np.pi * (92.0 - 28.0 * progress) * time)
        transient = np.exp(-time * 17.0)
        return (0.18 * transient * thump + 0.055 * np.exp(-time * 75.0) * noise).astype(np.float32)

    def _render_music_tail(
        self,
        music_path: str | Path,
        speech_duration: float,
        duration: float,
        output_path: str | Path,
    ) -> None:
        """Create a deterministic post-dialogue music tail as PCM, not an FFmpeg time expression."""
        source_path = Path(music_path)
        target_path = Path(output_path)
        sample_count = max(1, int(round(float(duration) * self.sample_rate)))
        start_index = min(sample_count, max(0, int(round(round(float(speech_duration), 3) * self.sample_rate))))

        with wave.open(str(source_path), "rb") as source:
            if source.getnchannels() != 1 or source.getsampwidth() != 2 or source.getframerate() != self.sample_rate:
                raise RuntimeError("Music source WAV must be mono PCM16 at 48 kHz.")
            source_samples = np.frombuffer(
                source.readframes(source.getnframes()),
                dtype="<i2",
            ).astype(np.float32) / 32768.0

        if source_samples.size < sample_count:
            source_samples = np.pad(source_samples, (0, sample_count - source_samples.size))
        else:
            source_samples = source_samples[:sample_count]

        tail = np.zeros(sample_count, dtype=np.float32)
        if start_index < sample_count:
            tail[start_index:] = source_samples[start_index:]
        self._write_pcm(target_path, tail)

    def _render_sfx(self, scenes: list[dict[str, Any]], duration: float, path: Path) -> int:
        duration = max(1.0, float(duration))
        count = int(round(duration * self.sample_rate))
        track = np.zeros(count, dtype=np.float32)
        cursor = 0.0
        supported = {"whoosh", "tap", "stutter", "record-scratch", "impact"}
        effect_count = 0

        for index, scene in enumerate(scenes or []):
            kind = str(scene.get("sfx") or "whoosh").strip().lower()
            if kind not in supported:
                kind = "tap"
            effect = self._effect(kind, seed=2700 + index)
            start = int(round(cursor * self.sample_rate))
            end = min(count, start + len(effect))
            if end > start:
                track[start:end] += effect[: end - start]
                effect_count += 1
            try:
                cursor += max(0.0, float(scene.get("duration_seconds") or 0.0))
            except (TypeError, ValueError):
                cursor += 5.0

        self._write_pcm(path, track)
        return effect_count

    def mix(
        self,
        voice_path: str | Path,
        scenes: list[dict[str, Any]],
        duration_seconds: float,
        output_name: str,
    ) -> dict[str, Any]:
        """Mix voice, ducked background music, and scene effects into one WAV."""
        voice = Path(voice_path)
        result: dict[str, Any] = {
            "status": "voice_only_fallback",
            "audio_path": str(voice),
            "music": "not_mixed",
            "sfx_count": 0,
        }
        duration = max(1.0, float(duration_seconds))
        music_path = self.output_dir / f"{output_name}.music.wav"
        music_tail_path = self.output_dir / f"{output_name}.music-tail.wav"
        sfx_path = self.output_dir / f"{output_name}.sfx.wav"
        mixed_path = self.output_dir / f"{output_name}.mix.wav"

        try:
            if not voice.is_file() or voice.stat().st_size == 0:
                raise FileNotFoundError(f"Voice WAV missing or empty: {voice}")

            with wave.open(str(voice), "rb") as speech:
                speech_rate = speech.getframerate()
                speech_duration = speech.getnframes() / float(speech_rate) if speech_rate else 0.0
            if speech_duration <= 0:
                raise RuntimeError("Voice WAV has no measurable speech duration.")
            if speech_duration > duration + 0.02:
                raise RuntimeError(
                    f"Voice duration ({speech_duration:.3f}s) exceeds video duration ({duration:.3f}s)."
                )

            music_tail_seconds = max(0.0, duration - speech_duration)
            fade_in_seconds = min(0.08, music_tail_seconds)
            fade_out_seconds = min(0.25, music_tail_seconds)
            fade_out_start = max(speech_duration, duration - fade_out_seconds)

            self._render_music(duration, music_path)
            self._render_music_tail(music_path, speech_duration, duration, music_tail_path)
            sfx_count = self._render_sfx(scenes, duration, sfx_path)
            ffmpeg = shutil.which("ffmpeg") or imageio_ffmpeg.get_ffmpeg_exe()
            if not ffmpeg:
                raise RuntimeError("FFmpeg is unavailable for audio mixing.")

            filter_complex = (
                "[0:a]aresample=48000,volume=1.0[voice];"
                "[1:a]aresample=48000,volume=8.0[bg];"
                "[2:a]aresample=48000,volume=0.80[sfx];"
                f"[3:a]aresample=48000,volume=8.0,"
                f"afade=t=in:st={speech_duration:.3f}:d={fade_in_seconds:.3f},"
                f"afade=t=out:st={fade_out_start:.3f}:d={fade_out_seconds:.3f}[music_tail];"
                "[voice]asplit=3[voiceout][sidechain_bg][sidechain_sfx];"
                "[bg][sidechain_bg]sidechaincompress=threshold=0.08:ratio=3:"
                "attack=25:release=350[duckbg];"
                "[sfx][sidechain_sfx]sidechaincompress=threshold=0.035:ratio=5:"
                "attack=5:release=180[ducksfx];"
                "[voiceout][duckbg][ducksfx][music_tail]amix=inputs=4:duration=longest:"
                "dropout_transition=0:normalize=0,"
                f"apad=whole_dur={duration:.3f},atrim=duration={duration:.3f},volume=1.4,"
                "alimiter=limit=0.76:level=0:attack=5:release=100:latency=1,aresample=48000[aout]"
            )
            command = [
                ffmpeg,
                "-y",
                "-i",
                str(voice),
                "-i",
                str(music_path),
                "-i",
                str(sfx_path),
                "-i",
                str(music_tail_path),
                "-filter_complex",
                filter_complex,
                "-map",
                "[aout]",
                "-ac",
                "1",
                "-ar",
                str(self.sample_rate),
                str(mixed_path),
            ]
            subprocess.run(command, check=True, capture_output=True, text=True, timeout=180)
            if not mixed_path.is_file() or mixed_path.stat().st_size == 0:
                raise RuntimeError("FFmpeg did not create a mixed audio track.")

            result.update(
                {
                    "status": "mixed",
                    "audio_path": str(mixed_path),
                    "music": "original_procedural_bed",
                    "music_path": str(music_path),
                    "music_tail_path": str(music_tail_path),
                    "sfx_path": str(sfx_path),
                    "sfx_count": sfx_count,
                    "duration_seconds": duration,
                    "speech_duration_seconds": round(speech_duration, 3),
                    "music_tail_seconds": round(music_tail_seconds, 3),
                    "music_tail_fade_out_seconds": round(fade_out_seconds, 3),
                    "sample_rate": self.sample_rate,
                    "mix_duration_policy": "speech_mix_plus_faded_music_tail",
                    "mix": "voice + sidechain-ducked music + scene-timed sfx",
                    "music_gain": 8.0,
                    "master_gain": 1.4,
                    "music_ducking": {"threshold": 0.08, "ratio": 3.0, "attack_ms": 25, "release_ms": 350},
                }
            )
        except Exception as exc:
            details = str(exc)
            if isinstance(exc, subprocess.CalledProcessError):
                diagnostic = exc.stderr or exc.stdout
                if diagnostic:
                    if isinstance(diagnostic, bytes):
                        diagnostic = diagnostic.decode("utf-8", errors="replace")
                    details = f"{details} | ffmpeg: {str(diagnostic).strip()}"
            log.warning("Audio layer mix failed; keeping voice-only track: %s", details)
            result["reason"] = f"{type(exc).__name__}: {details}"[:400]
            for temporary in (music_path, music_tail_path, sfx_path, mixed_path):
                temporary.unlink(missing_ok=True)
        return result
