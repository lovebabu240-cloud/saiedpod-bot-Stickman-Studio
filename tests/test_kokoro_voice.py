"""Tests for the Kokoro neural voice path and safe eSpeak fallback."""

import hashlib
import io
import wave
from pathlib import Path

import numpy as np

from automation.voice import VoiceGenerator, VoiceProfile


class FakeKokoro:
    def __init__(self):
        self.calls = []

    def get_voices(self):
        return ["af_heart"]

    def create(self, text, voice, speed, lang):
        self.calls.append({"text": text, "voice": voice, "speed": speed, "lang": lang})
        return np.full(24_000, 0.12, dtype=np.float32), 24_000


def test_kokoro_generates_pcm_wav_without_external_tts(tmp_path, monkeypatch):
    monkeypatch.setenv("VOICE_ENGINE", "kokoro")
    monkeypatch.setenv("KOKORO_VOICE", "af_heart")
    engine = FakeKokoro()
    generator = VoiceGenerator()
    monkeypatch.setattr(generator, "_load_kokoro", lambda: engine)
    monkeypatch.setattr(VoiceGenerator, "_normalize_audio", lambda self, path: False)

    output = tmp_path / "kokoro.wav"
    result = generator.generate(
        "A short, lively test sentence.",
        VoiceProfile(name="stickman-energetic", variant="energetic"),
        output_path=output,
    )

    assert result["status"] == "generated"
    assert result["engine"] == "kokoro-onnx"
    assert result["voice"] == "af_heart"
    assert result["duration_seconds"] == 1.0
    assert output.is_file() and output.stat().st_size > 1000
    assert engine.calls[0]["lang"] == "en-us"
    assert engine.calls[0]["speed"] > 1.0

    with wave.open(str(output), "rb") as audio:
        assert audio.getnchannels() == 1
        assert audio.getsampwidth() == 2
        assert audio.getframerate() == 24_000
        assert audio.getnframes() == 24_000


def test_kokoro_failure_falls_back_to_espeak(tmp_path, monkeypatch):
    monkeypatch.setenv("VOICE_ENGINE", "kokoro")
    commands = []
    generator = VoiceGenerator()

    def unavailable():
        raise RuntimeError("model download unavailable")

    def fake_which(name):
        return "espeak-ng" if name in {"espeak-ng", "espeak"} else None

    def fake_run(command, **kwargs):
        commands.append(command)
        output = Path(command[command.index("-w") + 1])
        with wave.open(str(output), "wb") as audio:
            audio.setnchannels(1)
            audio.setsampwidth(2)
            audio.setframerate(48_000)
            audio.writeframes(b"\\x00\\x00" * 4_800)

    monkeypatch.setattr(generator, "_load_kokoro", unavailable)
    monkeypatch.setattr("automation.voice.shutil.which", fake_which)
    monkeypatch.setattr("automation.voice.subprocess.run", fake_run)
    monkeypatch.setattr(VoiceGenerator, "_normalize_audio", lambda self, path: False)

    result = generator.generate(
        "Fallback speech works.",
        VoiceProfile(name="test", variant="energetic"),
        output_path=tmp_path / "fallback.wav",
    )

    assert result["status"] == "generated"
    assert result["engine"] == "espeak-ng"
    assert "model download unavailable" in result["kokoro_fallback_reason"]
    assert "-m" in commands[0]


def test_model_asset_download_verifies_sha256(tmp_path, monkeypatch):
    payload = b"verified model fixture"
    expected = hashlib.sha256(payload).hexdigest()
    monkeypatch.setattr(
        "automation.voice.urllib.request.urlopen",
        lambda request, timeout: io.BytesIO(payload),
    )

    target = VoiceGenerator()._download_verified(
        "https://example.invalid/model.onnx",
        tmp_path / "model.onnx",
        expected,
    )

    assert target.read_bytes() == payload
    assert hashlib.sha256(target.read_bytes()).hexdigest() == expected


def test_kokoro_uses_distinct_voices_for_stickman_and_robot_dialogue(tmp_path, monkeypatch):
    monkeypatch.setenv("VOICE_ENGINE", "kokoro")
    monkeypatch.setenv("KOKORO_VOICE", "af_heart")
    monkeypatch.setenv("KOKORO_CHARACTER_VOICE", "am_adam")
    monkeypatch.setenv("KOKORO_ROBOT_VOICE", "am_michael")

    class MultiVoiceKokoro(FakeKokoro):
        def get_voices(self):
            return ["af_heart", "am_adam", "am_michael"]

    engine = MultiVoiceKokoro()
    generator = VoiceGenerator()
    monkeypatch.setattr(generator, "_load_kokoro", lambda: engine)
    monkeypatch.setattr(VoiceGenerator, "_normalize_audio", lambda self, path: False)

    output = tmp_path / "dialogue.wav"
    result = generator.generate(
        'The robot screen flashes, “DIRT DETECTED: OWNER.” Stickman yells, “I am the boss!”',
        VoiceProfile(name="stickman-energetic", variant="energetic"),
        output_path=output,
    )

    assert result["status"] == "generated"
    assert result["engine"] == "kokoro-onnx"
    assert result["dialogue_voices"] == {"robot": "am_michael", "stickman": "am_adam"}
    assert result["speech_segments"] == 4
    assert [call["voice"] for call in engine.calls] == [
        "af_heart", "am_michael", "af_heart", "am_adam"
    ]
    assert result["duration_seconds"] == 4.3
