import pytest


@pytest.fixture(autouse=True)
def isolated_history(tmp_path, monkeypatch):
    """Tests must not depend on, or change, the channel's real publish history."""
    monkeypatch.setenv("STICKMAN_HISTORY", str(tmp_path / "history.json"))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
