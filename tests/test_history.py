from ai.script_engine import ScriptGenerator
from automation import history


def test_published_story_is_not_repeated(tmp_path, monkeypatch):
    monkeypatch.setenv("STICKMAN_HISTORY", str(tmp_path / "h.json"))
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    first = ScriptGenerator().generate_script("daily stickman studio update")["title"]
    history.record(first, "abc")
    assert ScriptGenerator().generate_script("daily stickman studio update")["title"] != first
