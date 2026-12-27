"""Template-based Shorts story generator.

This repository does not currently call an external LLM. The generator therefore
uses a deterministic, editable comedy arc instead of claiming LLM-generated copy.
"""

from __future__ import annotations

import re


class ScriptGenerator:
    """Generate a hook/escalation/twist script sized for a 25–40 second Short."""

    MIN_WORDS = 70
    MAX_WORDS = 100

    def generate_script(self, topic: str, style: str = "shorts") -> dict:
        cleaned_topic = re.sub(r"\\s+", " ", (topic or "a student making a homework excuse")).strip()
        # Keep the topic concise so it cannot overwhelm the story or captions.
        topic_phrase = " ".join(cleaned_topic.split()[:7]) or "a homework excuse"

        beats = [
            f"Think {topic_phrase} is easy? Stickman thought so too. That was mistake number one.",
            "He arrived confident, holding a perfect plan and absolutely no backup.",
            "Then one tiny problem appeared. He rushed to fix it and created three more.",
            "Everyone watched as he blamed the chair, the clock, and even an innocent sandwich.",
            "Ready to quit, he finally noticed the answer sitting right in front of him.",
            "He tried it once. Instant success. The real problem? He never read the instructions.",
        ]
        script = " ".join(beats)
        word_count = len(re.findall(r"\\b[\\w'-]+\\b", script))

        return {
            "topic": cleaned_topic,
            "style": style,
            "script": script,
            "beats": beats,
            "word_count": word_count,
            "provider": "built_in_story_template",
            "status": "generated",
        }
