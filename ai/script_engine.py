"""Topic-aware script generation for Stickman Studio Shorts."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from datetime import datetime, timezone


class ScriptGenerator:
    """Generate original Shorts scripts with OpenAI or an explicit local template mode."""

    MIN_WORDS = 70
    MAX_WORDS = 100
    DEFAULT_MODEL = "gpt-6-luna"

    @staticmethod
    def _sentence_split(text: str) -> list[str]:
        return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]

    @staticmethod
    def _topic_phrase(topic: str) -> str:
        cleaned = re.sub(r"\s+", " ", (topic or "a student making a homework excuse")).strip()
        return " ".join(cleaned.split()[:8]) or "a homework excuse"

    def _strengthen_opening(self, script: str, topic: str) -> str:
        text = re.sub(r"\s+", " ", (script or "")).strip()
        if not text:
            return text

        sentences = self._sentence_split(text)
        if not sentences:
            return text

        opening = " ".join(re.findall(r"\b[\w'-]+\b", " ".join(sentences[:1]))[:12]).lower()
        needs_help = not re.search(r"[?!]|\b(wait|look|imagine)\b", opening, re.I)
        if not needs_help:
            return text

        replacement = f"Wait—how did {self._topic_phrase(topic)} go wrong so fast?"
        if len(sentences) == 1:
            return replacement
        return " ".join([replacement, *sentences[1:]])

    def _openai_fallback_packet(self, topic: str, style: str, model: str, reason: str) -> dict:
        fallback = self._generate_template(topic, style)
        fallback["provider"] = f"openai:{model}:fallback"
        fallback["status"] = "generated_fallback"
        fallback["reason"] = reason
        fallback["script"] = self._strengthen_opening(fallback["script"], topic)
        fallback["beats"] = [part.strip() for part in self._sentence_split(fallback["script"])]
        fallback["word_count"] = len(re.findall(r"\b[\w'-]+\b", fallback["script"]))
        return fallback

    def _generate_openai(self, topic: str, style: str) -> dict:
        api_key = (os.getenv("OPENAI_API_KEY") or "").strip()
        if not api_key:
            raise RuntimeError(
                "AI_PROVIDER=openai but OPENAI_API_KEY is missing. Add the OPENAI_API_KEY "
                "repository Actions secret before enabling scheduled AI script generation."
            )

        model = (os.getenv("OPENAI_MODEL") or self.DEFAULT_MODEL).strip()
        endpoint = (os.getenv("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        schema = {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "script": {"type": "string"},
            },
            "required": ["title", "script"],
            "additionalProperties": False,
        }
        system_prompt = (
            "You are the comedy head writer for a high-retention animated stickman Shorts channel. "
            "Write original, specific, visual comedy—not generic motivational filler. "
            "Return only the requested JSON fields. The narration must sound natural when spoken aloud. "
            "Build a complete micro-story: an immediate hook, a clear character goal, escalating visual "
            "setbacks, and a surprising but logical punchline. Make every sentence drawable as an action. "
            "Use short spoken sentences and concrete objects. Avoid calls to subscribe, introductions, "
            "repeated phrases, vague advice, and stage directions that are not spoken narration."
        )
        user_prompt = (
            f"Topic: {topic}\n"
            f"Style: {style}\n"
            f"Creative freshness: {datetime.now(timezone.utc).strftime('%Y-%m-%d')} production run; "
            "choose a fresh angle and do not reuse a stock classroom/office gag unless it is central to the topic.\n\n"
            "Write 78–92 spoken words for a 25–40 second YouTube Short. The first four spoken words "
            "must form a strong curiosity hook. The first sentence should create an unanswered question "
            "or an immediate comic problem. Escalate at least twice, then end with a clear twist or punchline. "
            "The final line must land as a joke, not a fade-out or subscribe request. Include the literal "
            "phrase 'The twist?' or 'The real problem?' naturally near the payoff so the script can be "
            "validated automatically. Keep the language family-friendly and easy to understand."
        )
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {
                    "name": "stickman_short_script",
                    "strict": True,
                    "schema": schema,
                },
            },
            "max_completion_tokens": 700,
        }
        request = urllib.request.Request(
            f"{endpoint}/chat/completions",
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=75) as response:
                result = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:1200]
            raise RuntimeError(
                f"OpenAI script request failed (HTTP {exc.code}). Check OPENAI_API_KEY, "
                f"model access, and API billing. Details: {detail}"
            ) from None
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            raise RuntimeError(f"OpenAI script request could not complete: {exc}") from exc

        try:
            message = result["choices"][0]["message"]
            if message.get("refusal"):
                raise RuntimeError(f"OpenAI refused to generate this script: {message['refusal']}")
            data = json.loads(message["content"])
            title = re.sub(r"\s+", " ", str(data["title"])).strip()[:90]
            script = re.sub(r"\s+", " ", str(data["script"])).strip()
        except (KeyError, IndexError, TypeError, json.JSONDecodeError) as exc:
            return self._openai_fallback_packet(topic, style, model, f"openai_invalid_response:{exc}")

        script = self._strengthen_opening(script, topic)

        words = re.findall(r"\b[\w'-]+\b", script)
        if not self.MIN_WORDS <= len(words) <= self.MAX_WORDS:
            return self._openai_fallback_packet(topic, style, model, f"openai_word_count_out_of_bounds:{len(words)}")
        if not re.search(r"\b(real problem|the twist)\??", script, re.I):
            return self._openai_fallback_packet(topic, style, model, "openai_missing_payoff")
        if not re.search(r"[?!]|\b(wait|look|imagine)\b", script[:100], re.I):
            return self._openai_fallback_packet(topic, style, model, "openai_weak_opening")

        return {
            "topic": topic,
            "style": style,
            "title": title,
            "script": script,
            "beats": [part.strip() for part in self._sentence_split(script)],
            "word_count": len(words),
            "provider": f"openai:{model}",
            "status": "generated",
        }

    def _generate_template(self, topic: str, style: str) -> dict:
        cleaned_topic = re.sub(r"\s+", " ", (topic or "a student making a homework excuse")).strip()
        topic_phrase = " ".join(cleaned_topic.split()[:7]) or "a homework excuse"
        value = cleaned_topic.lower()
        if any(word in value for word in ("homework", "student", "school", "teacher", "exam")):
            hook = "That homework excuse backfired. Wait."
        elif any(word in value for word in ("corporate", "office", "job", "salary", "9 to 5", "9-5")):
            hook = "That office job backfired. Wait."
        elif any(word in value for word in ("robot", "ai", "artificial intelligence")):
            hook = "That robot plan backfired. Wait."
        else:
            hook = "His perfect plan backfired. Wait."

        beats = [
            hook,
            f"Stickman thought {topic_phrase} would be easy. He was wrong.",
            "He arrived confident, holding a perfect plan and absolutely no backup.",
            "Then one tiny problem appeared. He rushed to fix it and created three more.",
            "Everyone watched as he blamed the chair, the clock, and even an innocent sandwich.",
            "Ready to quit, he finally noticed the answer sitting right in front of him.",
            "He tried it once. Instant success. The real problem? He never read the instructions.",
        ]
        script = " ".join(beats)
        return {
            "topic": cleaned_topic,
            "style": style,
            "title": f"Stickman: {cleaned_topic[:55]}",
            "script": script,
            "beats": beats,
            "word_count": len(re.findall(r"\b[\w'-]+\b", script)),
            "provider": "built_in_story_template",
            "status": "generated",
        }

    def generate_script(self, topic: str, style: str = "shorts") -> dict:
        cleaned_topic = re.sub(r"\s+", " ", (topic or "a student making a homework excuse")).strip()
        provider = (os.getenv("AI_PROVIDER") or "template").strip().lower()
        if provider in {"openai", "openai_api"}:
            return self._generate_openai(cleaned_topic, style)
        if provider in {"template", "mock", "local"}:
            return self._generate_template(cleaned_topic, style)
        raise ValueError(
            f"Unsupported AI_PROVIDER={provider!r}. Use 'openai' or 'template'."
        )
