"""Template-based Shorts story generator.

This repository does not currently call an external LLM. The generator therefore
uses a deterministic, editable comedy arc instead of claiming LLM-generated copy.
"""

from __future__ import annotations

import re


class ScriptGenerator:
    """Generate a short hook, escalating visual comedy, and a clear final payoff."""

    MIN_WORDS = 70
    MAX_WORDS = 100

    @staticmethod
    def _hook_for(topic: str) -> str:
        value = topic.lower()
        if any(word in value for word in ("homework", "student", "school", "teacher", "exam")):
            return "That homework excuse backfired. Wait."
        if any(word in value for word in ("corporate", "office", "job", "salary", "9 to 5", "9-5")):
            return "That office job backfired. Wait."
        if any(word in value for word in ("robot", "ai", "artificial intelligence")):
            return "That robot plan backfired. Wait."
        return "His perfect plan backfired. Wait."

    def generate_script(self, topic: str, style: str = "shorts") -> dict:
        cleaned_topic = re.sub(r"\s+", " ", (topic or "a student making a homework excuse")).strip()
        topic_phrase = " ".join(cleaned_topic.split()[:7]) or "a homework excuse"

        beats = [
            self._hook_for(cleaned_topic),
            f"Stickman thought {topic_phrase} would be easy. He was wrong.",
            "He arrived confident, holding a perfect plan and absolutely no backup.",
            "Then one tiny problem appeared. He rushed to fix it and created three more.",
            "Everyone watched as he blamed the chair, the clock, and even an innocent sandwich.",
            "Ready to quit, he finally noticed the answer sitting right in front of him.",
            "He tried it once. Instant success. The real problem? He never read the instructions.",
        ]
        script = " ".join(beats)
        word_count = len(re.findall(r"\b[\w'-]+\b", script))

        return {
            "topic": cleaned_topic,
            "style": style,
            "script": script,
            "beats": beats,
            "word_count": word_count,
            "provider": "built_in_story_template",
            "status": "generated",
        }
