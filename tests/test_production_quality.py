"""Tests for AI scripts, word timing, and Shorts render quality gates."""

import json
from pathlib import Path

from ai.quality import QualityChecker
from ai.scene_planner import ScenePlanner
from ai.script_engine import ScriptGenerator
from automation.video_renderer import VideoRenderer
from automation.voice import VoiceGenerator, VoiceProfile


def test_script_generator_builds_a_hook_and_twist_with_shorts_length():
    packet = ScriptGenerator().generate_script("a student making a terrible homework excuse")
    script = packet["script"]

    assert 70 <= packet["word_count"] <= 100
    assert script.split()[:4] == ["That", "homework", "excuse", "backfired."]
    assert "The real problem?" in script
    assert packet["provider"] == "built_in_story_template"


def test_openai_provider_fails_closed_without_api_key(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    import pytest

    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        ScriptGenerator().generate_script("a student making a terrible homework excuse")


def test_openai_provider_uses_structured_outputs(monkeypatch):
    script = (
        "His perfect shortcut failed spectacularly. Wait. Stickman tried to finish his project before lunch, "
        "but the printer swallowed his only copy. He sprinted to the office, borrowed a marker, and rebuilt "
        "every page by hand. His boss watched, impressed, until the final sheet emerged upside down. "
        "Stickman flipped it over with a flourish and revealed a perfect presentation. The twist? It was "
        "the printer's test page, and the real project was still sitting in the office trash."
    )
    response_body = {
        "choices": [
            {
                "message": {
                    "content": json.dumps(
                        {"title": "The Printer Prank", "script": script}
                    )
                }
            }
        ]
    }

    class FakeResponse:
        def __enter__(self):
            return self

        def __exit__(self, *_args):
            return False

        def read(self):
            return json.dumps(response_body).encode("utf-8")

    seen = {}
    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        seen["payload"] = json.loads(request.data.decode("utf-8"))
        seen["authorization"] = request.get_header("Authorization")
        seen["timeout"] = timeout
        return FakeResponse()

    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-6-luna")
    monkeypatch.setattr("urllib.request.urlopen", fake_urlopen)

    packet = ScriptGenerator().generate_script("a printer ruining an office presentation")

    assert packet["provider"] == "openai:gpt-6-luna"
    assert packet["title"] == "The Printer Prank"
    assert 70 <= packet["word_count"] <= 100
    assert seen["url"].endswith("/chat/completions")
    assert seen["payload"]["response_format"]["type"] == "json_schema"
    assert seen["payload"]["response_format"]["json_schema"]["strict"] is True
    assert seen["authorization"] == "Bearer test-key"


def test_scene_planner_creates_caption_sized_shots_with_word_spans():
    script = ScriptGenerator().generate_script("a student making a terrible homework excuse")["script"]
    scenes = ScenePlanner().plan(script)

    assert len(scenes) >= 12
    assert all(len(scene["caption"].split()) == 5 for scene in scenes[:-1])
    assert 1 <= len(scenes[-1]["caption"].split()) <= 5
    assert scenes[0]["word_start"] == 0
    assert scenes[-1]["word_end"] == len(script.split())
    assert all(
        scenes[index]["word_end"] == scenes[index + 1]["word_start"]
        for index in range(len(scenes) - 1)
    )
    assert scenes[-1]["punchline"] is True
    assert scenes[-1]["actions"] == ["facepalm"]


def test_voice_generator_returns_true_word_timestamps(monkeypatch, tmp_path: Path):
    text = "Wait. That plan failed."
    words = text.split()
    timestamps = [
        {"word": word, "start": index * 0.35, "end": index * 0.35 + 0.25}
        for index, word in enumerate(words)
    ]
    generator = VoiceGenerator()
    monkeypatch.setattr(
        generator,
        "_run_edge_tts",
        lambda _text, _profile, _path: (True, timestamps, True),
    )

    packet = generator.generate(
        text,
        VoiceProfile(),
        output_path=tmp_path / "voice.wav",
    )

    assert packet["status"] == "generated"
    assert packet["word_alignment_complete"] is True
    assert [item["word"] for item in packet["word_timestamps"]] == words


def test_renderer_uses_full_hd_portrait_at_30_fps(tmp_path: Path):
    renderer = VideoRenderer(output_dir=tmp_path, size=(1280, 720))

    assert renderer.size == (1080, 1920)
    assert renderer.FPS == 30


def test_render_quality_gate_requires_exact_word_alignment(tmp_path: Path):
    video = tmp_path / "sample.mp4"
    video.write_bytes(b"test-video")
    checker = QualityChecker()
    timestamps = [
        {"word": f"w{index}", "start": index * 0.3, "end": index * 0.3 + 0.2}
        for index in range(80)
    ]
    passing = checker.check_render(
        {
            "video_path": str(video),
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "duration_seconds": 33.5,
            "scene_count": 22,
            "static_ratio": 0.08,
            "voice_present": True,
            "audio": "voice_music_sfx_mixed",
            "word_boundary_count": 80,
            "word_level_captions": True,
            "scene_timing_mode": "word_boundaries",
        },
        {
            "status": "generated",
            "provider": "edge_tts_neural",
            "word_count": 80,
            "word_timestamps": timestamps,
            "word_alignment_complete": True,
        },
    )
    failing = checker.check_render(
        {
            "video_path": str(video),
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "duration_seconds": 33.5,
            "scene_count": 22,
            "static_ratio": 0.08,
            "voice_present": True,
            "audio": "voice_music_sfx_mixed",
            "word_boundary_count": 0,
            "word_level_captions": False,
            "scene_timing_mode": "even_fallback",
        },
        {
            "status": "generated_fallback",
            "provider": "espeak_ng_fallback",
            "word_count": 80,
            "word_timestamps": [],
            "word_alignment_complete": False,
        },
    )

    assert passing["passed"] is True
    assert failing["passed"] is False
    assert "word_level_caption_alignment_missing" in failing["issues"]
    assert "scene_changes_not_aligned_to_spoken_words" in failing["issues"]
