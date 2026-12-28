"""Regression tests for eSpeak SSML pause handling."""

from pathlib import Path

from automation.voice import VoiceGenerator, VoiceProfile


def test_espeak_is_run_with_ssml_markup_enabled(tmp_path, monkeypatch):
    commands = []
    monkeypatch.setenv("VOICE_ENGINE", "espeak")

    def fake_which(name):
        return "espeak-ng" if name in {"espeak-ng", "espeak"} else None

    def fake_run(command, **kwargs):
        commands.append(command)
        output_path = Path(command[command.index("-w") + 1])
        output_path.write_bytes(b"mock-wave-data")

    monkeypatch.setattr("automation.voice.shutil.which", fake_which)
    monkeypatch.setattr("automation.voice.subprocess.run", fake_run)
    monkeypatch.setattr(VoiceGenerator, "_normalize_audio", lambda self, path: True)

    output = tmp_path / "speech.wav"
    result = VoiceGenerator().generate(
        "First sentence. Then another sentence!",
        VoiceProfile(name="test", variant="energetic"),
        output_path=output,
    )

    assert result["status"] == "generated"
    assert commands
    assert "-m" in commands[0]
    assert "<break time=" in commands[0][-1]
