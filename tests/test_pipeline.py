"""Focused tests for the production entrypoints and upload safety."""

from pathlib import Path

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



def test_oauth_invalid_client_has_actionable_message(monkeypatch):
    from google.auth.exceptions import RefreshError
    from google.oauth2.credentials import Credentials
    import pytest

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
