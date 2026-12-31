"""Provider metadata for Stickman Studio."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ProviderInfo:
    name: str
    kind: str


DEFAULT_PROVIDERS = {
    "template": ProviderInfo(name="template", kind="local"),
    "openai": ProviderInfo(name="openai", kind="remote"),
}
