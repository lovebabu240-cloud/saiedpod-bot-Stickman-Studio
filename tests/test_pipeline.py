"""Focused tests for the production entrypoints and upload safety."""

from pathlib import Path

import pytest

from ai.quality import QualityChecker
from ai.scene_planner import ScenePlanner
from ai.validators import AIValidator
from automation.pipeline_runner import PipelineRunner
from automation.youtube_uploader import YouTubeUploader


def test_pipeline_runner_uses_configured_topic(monkeypatch):
    seen = {}

    class FakeOrchestrator:
        def run(self, topic=None, dry_run=False):
            seen["topic"] = topic
            seen["dry_run"] = dry_run
            return {"status": "ok", "topic": topic, "dry_run": dry_run}

    monkeypatch.setenv("STICKMAN_TOPIC", "A test topic")
    monkeypatch.setattr("automation.pipeline_runner.ProductionOrchestrator", FakeOrchestrator)

    result = PipelineRunner().run()

    assert result["topic"] == "A test topic"
    assert seen == {"topic": "A test topic", "dry_run": False}


def test_dry_run_flag_is_forwarded(monkeypatch):
    class FakeOrchestrator:
        def run(self, topic=None, dry_run=False):
            return {"topic": topic, "dry_run": dry_run}

    monkeypatch.setattr("automation.pipeline_runner.ProductionOrchestrator", FakeOrchestrator)
    result = PipelineRunner().run(topic="Manual topic", dry_run=True)

    assert result == {"topic": "Manual topic", "dry_run": True}


def test_scene_planner_generates_animation_ready_scenes() -> None:
    scenes = ScenePlanner().plan("The stickman finds a giant button. Then he panics. Finally he laughs.")

    assert len(scenes) >= 3
    assert scenes[0]["title"] == "Hook"
    assert scenes[-1]["title"] == "Punchline"
    assert all(scene.get("camera") for scene in scenes)
    assert all(scene.get("actions") for scene in scenes)


def test_validator_rejects_weak_script() -> None:
    result = AIValidator().validate_script("short script")

    assert result["valid"] is False
    assert "script_too_short" in result["errors"]


def test_validator_accepts_richer_script() -> None:
    from datetime import date
    from ai.script_engine import ScriptGenerator

    packet = ScriptGenerator(
        today_provider=lambda: date(2026, 12, 28)
    ).generate_script("daily stickman studio update")
    result = AIValidator().validate_script(packet["script"])

    assert result["valid"] is True
    assert result["dialogue_count"] >= 2
    assert result["concrete_action_count"] >= 4
    assert result["hook_word_count"] <= 16


def test_quality_checker_rejects_repetitive_text() -> None:
    result = QualityChecker().check_text("word word word word word word word word word word")

    assert result["passed"] is False
    assert "too_few_words" in result["issues"] or "too_repetitive" in result["issues"]


def test_quality_checker_accepts_reasonable_script_packet() -> None:
    packet = {
        "title": "Button Disaster",
        "hook": "He pressed the wrong button.",
        "script": (
            "He pressed the wrong button and the room lit up. "
            "The stickman tried to fix it, but each move made it worse. "
            "At the end, the printer spat out a pizza receipt instead of a report."
        ),
        "estimated_duration_seconds": 30,
        "scenes": [
            {"title": "Hook", "description": "He pressed the wrong button.", "duration_seconds": 4, "camera": "zoom in", "actions": ["point"]},
            {"title": "Escalation", "description": "Things got worse.", "duration_seconds": 5, "camera": "pan", "actions": ["panic"]},
            {"title": "Punchline", "description": "Pizza receipt.", "duration_seconds": 4, "camera": "reaction zoom", "actions": ["freeze"]},
            {"title": "Outro", "description": "He stares at the mess.", "duration_seconds": 4, "camera": "cut", "actions": ["look at camera"]},
        ],
    }

    result = QualityChecker().check_script_packet(packet)

    assert result["passed"] is True


def test_title_selection_keeps_story_concept_title_exact():
    from automation.orchestrator import ProductionOrchestrator

    orchestrator = ProductionOrchestrator(output_dir=Path("artifacts"))
    story_title = "The Cleaning Robot Fired Its Owner"
    title, meta = orchestrator._select_title(
        "daily stickman studio update",
        "The cleaning robot scans the studio and marks Stickman as trash.",
        [
            {"title": "Marked for Cleaning", "description": "The robot scans Stickman.", "duration_seconds": 4, "camera": "zoom in", "actions": ["scan"]},
            {"title": "The Wrong Target", "description": "The robot vacuums the chair.", "duration_seconds": 6, "camera": "pan", "actions": ["vacuum"]},
            {"title": "The Hiding Place", "description": "The robot labels the sign clutter.", "duration_seconds": 6, "camera": "pan", "actions": ["label"]},
            {"title": "The Diagnosis", "description": "The robot detects its owner.", "duration_seconds": 5, "camera": "zoom", "actions": ["detect"]},
            {"title": "Promotion to Trash", "description": "The robot bins Stickman.", "duration_seconds": 6, "camera": "pull back", "actions": ["drop"]},
        ],
        concept=story_title,
    )

    assert title == story_title
    assert meta["best"]["title"] == story_title


def test_title_selection_prefers_clickable_variants(monkeypatch):
    from automation.orchestrator import ProductionOrchestrator

    orchestrator = ProductionOrchestrator(output_dir=Path("artifacts"))
    title, meta = orchestrator._select_title(
        "The stickman meets a giant button",
        "The stickman meets a giant button and chaos starts immediately.",
        [
            {"title": "Hook", "description": "The stickman meets a giant button.", "duration_seconds": 4, "camera": "zoom in", "actions": ["point"]},
            {"title": "Escalation", "description": "Chaos starts immediately.", "duration_seconds": 5, "camera": "pan", "actions": ["panic"]},
            {"title": "Punchline", "description": "Total chaos.", "duration_seconds": 4, "camera": "reaction zoom", "actions": ["freeze"]},
        ],
    )

    assert title
    assert meta["best"]["title"] == title
    assert meta["best"]["score"] >= 50


def test_uploader_skips_without_oauth_credentials(tmp_path: Path, monkeypatch):
    for key in ("YOUTUBE_CLIENT_ID", "YOUTUBE_CLIENT_SECRET", "YOUTUBE_REFRESH_TOKEN"):
        monkeypatch.delenv(key, raising=False)

    video = tmp_path / "sample.mp4"
    video.write_bytes(b"test video")

    result = YouTubeUploader().upload(
        video_path=video,
        title="Test upload",
        description="Test description",
    )

    assert result["status"] == "skipped"
    assert result["reason"] == "missing_youtube_oauth_credentials"


def test_uploader_rejects_invalid_privacy_status(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("YOUTUBE_CLIENT_ID", "client-id")
    monkeypatch.setenv("YOUTUBE_CLIENT_SECRET", "client-secret")
    monkeypatch.setenv("YOUTUBE_REFRESH_TOKEN", "refresh-token")

    video = tmp_path / "sample.mp4"
    video.write_bytes(b"test video")

    uploader = YouTubeUploader()
    with pytest.raises(ValueError, match="privacy_status"):
        uploader.upload(
            video_path=video,
            title="Test upload",
            description="Test description",
            privacy_status="secret",
        )


def test_oauth_invalid_client_has_actionable_message(monkeypatch):
    from google.auth.exceptions import RefreshError
    from google.oauth2.credentials import Credentials

    monkeypatch.setenv("YOUTUBE_CLIENT_ID", "client-id")
    monkeypatch.setenv("YOUTUBE_CLIENT_SECRET", "client-secret")
    monkeypatch.setenv("YOUTUBE_REFRESH_TOKEN", "refresh-token")

    def reject_client(self, request):
        raise RefreshError("invalid_client: The OAuth client was not found.")

    monkeypatch.setattr(Credentials, "refresh", reject_client)
    with pytest.raises(RuntimeError, match="invalid_client") as error:
        YouTubeUploader().validate_credentials()

    assert "YOUTUBE_CLIENT_ID" in str(error.value)
    assert "YOUTUBE_REFRESH_TOKEN" in str(error.value)


def test_oauth_secrets_are_trimmed(monkeypatch):
    monkeypatch.setenv("YOUTUBE_CLIENT_ID", '"client-id" ')
    monkeypatch.setenv("YOUTUBE_CLIENT_SECRET", " client-secret ")
    monkeypatch.setenv("YOUTUBE_REFRESH_TOKEN", "'refresh-token'")

    uploader = YouTubeUploader()

    assert uploader.client_id == "client-id"
    assert uploader.client_secret == "client-secret"
    assert uploader.refresh_token == "refresh-token"
