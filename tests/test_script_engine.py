"""Regression tests for the deterministic script fallback."""

from ai.script_engine import ScriptGenerator


def test_script_generator_builds_all_five_fallback_scenes():
    packet = ScriptGenerator().generate_script("How electric cars work")

    assert packet["status"] == "generated_fallback"
    assert len(packet["scenes"]) == 5
    assert [scene["mood"] for scene in packet["scenes"]] == [
        "urgent hook",
        "comic escalation",
        "near miss",
        "twist reveal",
        "punchline payoff",
    ]
    assert all(scene["title"] and scene["description"] for scene in packet["scenes"])
    assert all(scene["camera"] and scene["actions"] for scene in packet["scenes"])
    assert all(4 <= scene["duration_seconds"] <= 8 for scene in packet["scenes"])


def test_script_generator_handles_blank_topic():
    packet = ScriptGenerator().generate_script("")

    assert packet["topic"] == "stickman studio update"
    assert len(packet["scenes"]) == 5
    assert packet["script"].strip()
    assert "visual focus" not in packet["script"].lower()
    assert 55 <= len(packet["script"].split()) <= 95
