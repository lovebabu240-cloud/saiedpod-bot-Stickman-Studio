"""AI provider connector abstraction."""
import os


class AIProvider:
    def __init__(self, name: str = "default"):
        self.name = name
        self.api_key = os.getenv("AI_API_KEY")

    def generate(self, prompt: str):
        return {"provider": self.name, "prompt": prompt, "status": "generated"}


class ProviderRegistry:
    def __init__(self):
        self.providers = {}

    def register(self, provider: AIProvider):
        self.providers[provider.name] = provider

    def get(self, name):
        return self.providers.get(name)
