"""Tests for the upgraded Shorts story and render quality contracts."""

from pathlib import Path

from ai.quality import QualityChecker
from ai.scene_planner import ScenePlanner
from ai.script_engine import ScriptGenerator
from automation.video_renderer import VideoRenderer


def test_script_generator_builds_a_hook_and_twist_with_shorts_length():
    packet = ScriptGenerator().generate_script("a student making a terrible homework excuse")
    script = packet["script"]

    assert 70 <= packet["word_count"] <= 100
    assert script.split()[:4] in (["That", "homework", "excuse", "backfired."], ["His", "perfect", "plan", "backfired."])
    assert "The real problem?" in script
    assert packet["provider"] == "built_in_story_template"


def test_scene_planner_creates_caption_sized_fast_shots():
    script = ScriptGenerator().generate_script("a student making a terrible homework excuse")["script"]
    scenes = ScenePlanner().plan(script)

    assert len(scenes) >= 12
    assert all(3 <= len(scene["caption"].split()) <= 4 for scene in scenes)
    assert all(scene["duration_seconds"] == 2 for scene in scenes)
    assert scenes[-1]["punchline"] is True
    assert scenes[-1]["actions"] == ["facepalm"]


def test_renderer_uses_full_hd_portrait_at_30_fps(tmp_path: Path):
    renderer = VideoRenderer(output_dir=tmp_path, size=(1280, 720))

    assert renderer.size == (1080, 1920)
    assert renderer.FPS == 30


def test_render_quality_gate_accepts_only_passing_short(tmp_path: Path):
    video = tmp_path / "sample.mp4"
    video.write_bytes(b"test-video")
    checker = QualityChecker()

    passing = checker.check_render(
        {
            "video_path": str(video),
            "width": 1080,
            "height": 1920,
            "fps": 30,
            "duration_seconds": 33.5,
            "scene_count": 18,
            "static_ratio": 0.08,
            "voice_present": True,
            "audio": "voice_music_sfx_mixed",
        },
        {"status": "generated", "provider": "edge_tts_neural"},
    )
    failing = checker.check_render(
        {
            "video_path": str(video),
            "width": 1280,
            "height": 720,
            "fps": 24,
            "duration_seconds": 10,
            "scene_count": 3,
            "static_ratio": 0.85,
            "voice_present": False,
            "audio": "music_only_no_voice",
        },
        {"status": "unavailable"},
    )

    assert passing["passed"] is True
    assert failing["passed"] is False
    assert "render_not_full_hd_vertical" in failing["issues"]
    assert "narration_audio_missing" in failing["issues"]
