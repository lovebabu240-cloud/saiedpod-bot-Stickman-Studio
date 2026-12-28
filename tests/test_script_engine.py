"""Regression tests for the local dialogue-led story generator."""

from datetime import date

from ai.script_engine import ScriptGenerator
from ai.validators import AIValidator


def test_script_generator_builds_a_complete_electric_car_story():
    packet = ScriptGenerator(today_provider=lambda: date(2026, 12, 28)).generate_script(
        "How electric cars work"
    )

    assert packet["status"] == "generated_local"
    assert packet["provider"] == "local-story-engine"
    assert packet["concept"] == "How an Electric Car Actually Moves"
    assert len(packet["scenes"]) == 5
    assert [scene["beat"] for scene in packet["scenes"]] == [
        "hook", "escalation", "complication", "twist", "punchline"
    ]
    assert all(scene["title"] and scene["description"] and scene["narration"] for scene in packet["scenes"])
    assert all(scene["camera"] and scene["actions"] for scene in packet["scenes"])
    assert all(4 <= scene["duration_seconds"] <= 8 for scene in packet["scenes"])
    assert 60 <= len(packet["script"].split()) <= 100
    assert "inverter" in packet["script"].lower()
    assert "regenerative" not in packet["script"].lower()  # explained in plain words, not jargon
    assert len([scene for scene in packet["scenes"] if scene["dialogue"]]) >= 2
    assert AIValidator().validate_script(packet["script"])["valid"] is True


def test_daily_default_topic_creates_a_specific_story_not_an_update_template():
    packet = ScriptGenerator(today_provider=lambda: date(2026, 12, 28)).generate_script("")

    assert packet["topic"] == "stickman studio update"
    assert packet["concept"] == "The Cleaning Robot Fired Its Owner"
    assert packet["script"].startswith("Stickman hires a cleaning robot.")
    assert "ducks behind a KEEP OUT sign" in packet["script"]
    assert "DIRT DETECTED: OWNER" in packet["script"]
    assert "RECYCLABLE" in packet["script"]
    assert len(packet["scenes"]) == 5
    assert 60 <= len(packet["script"].split()) <= 100
    assert "first," not in packet["script"].lower()
    assert "then," not in packet["script"].lower()
    assert AIValidator().validate_script(packet["script"])["valid"] is True


def test_daily_story_bank_rotates_by_date():
    first = ScriptGenerator(today_provider=lambda: date(2026, 12, 28)).generate_script(
        "daily stickman studio update"
    )
    second = ScriptGenerator(today_provider=lambda: date(2026, 12, 29)).generate_script(
        "daily stickman studio update"
    )

    assert first["concept"] == "The Cleaning Robot Fired Its Owner"
    assert second["concept"] == "The Printer That Exposed Every Thought"
    assert first["script"] != second["script"]


def test_explicit_topics_select_relevant_story_templates():
    generator = lambda topic: ScriptGenerator(
        today_provider=lambda: date(2026, 12, 28)
    ).generate_script(topic)

    expected = {
        "printer": "The Printer That Exposed Every Thought",
        "phone notifications": "The Phone That Wouldn't Let Him Log Off",
        "clone machine": "The Clone Machine Hired a Manager",
        "magic eraser": "The Eraser That Deleted Real Life",
        "smart fridge": "The Smart Fridge Put Him on a Diet",
        "pizza delivery drone": "The Drone Delivered the Wrong Package",
    }
    for topic, concept in expected.items():
        packet = generator(topic)
        assert packet["concept"] == concept
        assert AIValidator().validate_script(packet["script"])["valid"] is True


def test_daily_bank_has_seven_distinct_stories():
    from datetime import timedelta

    start = date(2026, 12, 28)
    concepts = {
        ScriptGenerator(today_provider=lambda day=day: day).generate_script(
            "daily stickman studio update"
        )["concept"]
        for day in (start + timedelta(days=offset) for offset in range(7))
    }

    assert len(concepts) == 7


def test_generic_filler_is_rejected_by_story_validator():
    weak = (
        "Can this daily update be explained with one fast joke? "
        "A huge problem appears out of nowhere. The quick fix looks clever. "
        "One tiny mistake breaks everything. The twist hits hard. "
        "The final move backfires in the worst possible way. "
        "The final freeze-frame makes the whole thing feel like a joke with a twist."
    )

    result = AIValidator().validate_script(weak)

    assert result["valid"] is False
    assert "generic_story_filler" in result["errors"]
    assert "not_enough_spoken_dialogue" in result["errors"]
