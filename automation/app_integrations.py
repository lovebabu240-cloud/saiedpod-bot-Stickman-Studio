"""Central integration configuration for Stickman Studio services.

Keeps external service wiring in one place so the pipeline can discover
available capabilities without hardcoding providers throughout the app.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class IntegrationStatus:
    name: str
    enabled: bool
    configured: bool


class AppIntegrations:
    """Runtime integration registry."""

    def status(self) -> list[IntegrationStatus]:
        checks = {
            "ai_script": ["GEMINI_API_KEY", "OPENAI_API_KEY"],
            "youtube": ["YOUTUBE_CLIENT_SECRETS", "YOUTUBE_TOKEN"],
            "voice": ["VOICE_NAME"],
            "assets": ["PEXELS_API_KEY"],
        }
        result = []
        for name, keys in checks.items():
            configured = any(bool(os.getenv(key)) for key in keys)
            result.append(IntegrationStatus(name=name, enabled=True, configured=configured))
        return result

    def summary(self) -> dict[str, bool]:
        return {item.name: item.configured for item in self.status()}


integrations = AppIntegrations()
