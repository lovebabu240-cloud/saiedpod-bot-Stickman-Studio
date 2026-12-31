"""Optional new-story writer using the Gemini free tier. Used only when GEMINI_API_KEY is set."""

from __future__ import annotations

import json
import os
import urllib.request

_TEXT = ("title", "narration", "description", "visual_focus", "camera", "mood", "caption")


def write_story(avoid: list[str]) -> dict:
    model = os.getenv("GEMINI_MODEL") or "gemini-3.5-flash-lite"
    prompt = (
        "Write one original family-friendly stickman comedy for a 25-40 second YouTube Short. "
        "Return JSON: {\"title\": str, \"beats\": [exactly 5 objects with keys title, narration, description, "
        "visual_focus, actions (3 short strings), camera, mood, caption]}. "
        "The 5 beats are hook, goal, escalation, twist, punchline. All narration together: 70-95 words, "
        "7-12 sentences, at least two lines of dialogue in double quotes. The first sentence is under 14 words "
        "and describes a visible action with a verb like prints, throws, opens, pulls, locks or grabs. "
        "No famous people, brands or existing characters. Do not reuse these stories: " + "; ".join(avoid)
    )
    request = urllib.request.Request(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        data=json.dumps({
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"responseMimeType": "application/json"},
        }).encode("utf-8"),
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"], "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=90) as response:
        body = json.load(response)
    story = json.loads(body["candidates"][0]["content"]["parts"][0]["text"])
    beats = story["beats"]
    if len(beats) != 5 or not str(story["title"]).strip():
        raise ValueError("Gemini story needs a title and exactly 5 beats")
    for beat in beats:
        if not all(str(beat.get(key, "")).strip() for key in _TEXT) or not beat.get("actions"):
            raise ValueError("Gemini beat is missing fields")
    return story
