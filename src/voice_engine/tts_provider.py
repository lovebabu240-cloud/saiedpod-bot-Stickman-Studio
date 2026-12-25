"""Voice generation abstraction for Stickman-Studio."""

from dataclasses import dataclass


@dataclass
class VoiceRequest:
    text: str
    style: str = "storyteller"


class TTSProvider:
    def generate(self, request: VoiceRequest) -> str:
        raise NotImplementedError


class MockTTSProvider(TTSProvider):
    def generate(self, request: VoiceRequest) -> str:
        return f"audio_placeholder_for:{request.text[:40]}"
