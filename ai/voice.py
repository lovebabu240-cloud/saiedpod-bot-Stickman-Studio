"""Voice generation abstraction layer."""

from dataclasses import dataclass


@dataclass
class VoiceProfile:
    name: str
    language: str = "en"
    style: str = "neutral"


class VoiceGenerator:
    def generate(self, text: str, profile: VoiceProfile) -> dict:
        return {
            "text": text,
            "voice": profile.name,
            "status": "queued"
        }
