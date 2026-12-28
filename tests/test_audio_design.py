"""Tests for original procedural music, scene effects, and safe audio mixing."""

import wave
from pathlib import Path
import subprocess

import numpy as np

from automation.audio_design import AudioDesigner


def _wave_peak(path: Path) -> int:
    with wave.open(str(path), "rb") as source:
        frames = source.readframes(source.getnframes())
        samples = np.frombuffer(frames, dtype="<i2")
        return int(np.max(np.abs(samples))) if samples.size else 0


def test_procedural_music_and_scene_effects_are_real_wav_tracks(tmp_path):
    designer = AudioDesigner(tmp_path)
    music = tmp_path / "music.wav"
    sfx = tmp_path / "sfx.wav"

    designer._render_music(2.0, music)
    count = designer._render_sfx(
        [
            {"sfx": "whoosh", "duration_seconds": 1.0},
            {"sfx": "impact", "duration_seconds": 1.0},
        ],
        2.0,
        sfx,
    )

    assert count == 2
    assert _wave_peak(music) > 0
    assert _wave_peak(sfx) > 0
    with wave.open(str(music), "rb") as source:
        rate = source.getframerate()
        frames = np.frombuffer(source.readframes(source.getnframes()), dtype="<i2")
    final_music = frames[-int(0.25 * rate):].astype(np.float64)
    assert float(np.sqrt(np.mean(final_music ** 2))) > 100.0
    with wave.open(str(music), "rb") as audio:
        assert audio.getframerate() == 48_000
        assert audio.getnframes() == 96_000


def test_music_tail_starts_at_reported_millisecond_boundary(tmp_path):
    designer = AudioDesigner(tmp_path)
    music = tmp_path / "source.wav"
    tail = tmp_path / "tail.wav"
    designer._render_music(2.0, music)

    exact_speech_duration = 1.23456
    designer._render_music_tail(music, exact_speech_duration, 2.0, tail)

    expected_start = int(round(round(exact_speech_duration, 3) * 48_000))
    with wave.open(str(tail), "rb") as output:
        samples = np.frombuffer(output.readframes(output.getnframes()), dtype="<i2")

    assert np.max(np.abs(samples[:expected_start])) == 0
    assert float(np.sqrt(np.mean(samples[expected_start:].astype(np.float64) ** 2))) > 100.0


def test_audio_mix_uses_voice_ducking_and_returns_mixed_track(tmp_path, monkeypatch):
    voice = tmp_path / "voice.wav"
    with wave.open(str(voice), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(48_000)
        output.writeframes(np.zeros(48_000, dtype="<i2").tobytes())

    commands = []

    def fake_which(name):
        return "ffmpeg" if name == "ffmpeg" else None

    def fake_run(command, **kwargs):
        commands.append(command)
        target = Path(command[-1])
        with wave.open(str(target), "wb") as output:
            output.setnchannels(1)
            output.setsampwidth(2)
            output.setframerate(48_000)
            output.writeframes(np.zeros(96_000, dtype="<i2").tobytes())

    monkeypatch.setattr("automation.audio_design.shutil.which", fake_which)
    monkeypatch.setattr("automation.audio_design.subprocess.run", fake_run)

    result = AudioDesigner(tmp_path).mix(
        voice_path=voice,
        scenes=[{"sfx": "whoosh", "duration_seconds": 2}],
        duration_seconds=2,
        output_name="test",
    )

    assert result["status"] == "mixed"
    assert result["music"] == "original_procedural_bed"
    assert result["sfx_count"] == 1
    assert Path(result["audio_path"]).is_file()
    filter_complex = commands[0][commands[0].index("-filter_complex") + 1]
    assert "sidechaincompress" in filter_complex
    assert "asplit=3[voiceout][sidechain_bg][sidechain_sfx]" in filter_complex
    assert "amix=inputs=4" in filter_complex
    assert "duration=longest" in filter_complex
    assert "music_tail_raw" not in filter_complex
    assert "volume=1.4,alimiter=limit=0.76:level=0:attack=5:release=100:latency=1" in filter_complex
    assert "afade=t=in:st=1.000" in filter_complex
    assert "volume=8.0[bg]" in filter_complex
    assert "sidechaincompress=threshold=0.08:ratio=3" in filter_complex

    input_paths = [
        Path(commands[0][index + 1])
        for index, token in enumerate(commands[0][:-1])
        if token == "-i"
    ]
    assert len(input_paths) == 4
    tail_path = input_paths[3]
    assert tail_path.is_file()
    with wave.open(str(tail_path), "rb") as tail:
        tail_rate = tail.getframerate()
        tail_samples = np.frombuffer(tail.readframes(tail.getnframes()), dtype="<i2")
    assert np.max(np.abs(tail_samples[:tail_rate])) == 0
    assert float(np.sqrt(np.mean(tail_samples[tail_rate:].astype(np.float64) ** 2))) > 100.0


def test_audio_mix_falls_back_to_voice_if_ffmpeg_fails(tmp_path, monkeypatch):
    voice = tmp_path / "voice.wav"
    with wave.open(str(voice), "wb") as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(48_000)
        output.writeframes(np.zeros(48_000, dtype="<i2").tobytes())

    def fail_run(*args, **kwargs):
        raise subprocess.CalledProcessError(1, "ffmpeg", stderr="mock failure")

    monkeypatch.setattr("automation.audio_design.shutil.which", lambda name: "ffmpeg")
    monkeypatch.setattr("automation.audio_design.subprocess.run", fail_run)

    result = AudioDesigner(tmp_path).mix(
        voice_path=voice,
        scenes=[{"sfx": "tap", "duration_seconds": 2}],
        duration_seconds=2,
        output_name="fallback",
    )

    assert result["status"] == "voice_only_fallback"
    assert result["audio_path"] == str(voice)
    assert "mock failure" in result["reason"]
