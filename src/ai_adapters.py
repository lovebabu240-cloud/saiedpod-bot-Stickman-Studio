"""AI service adapter layer foundation."""


class AIAdapter:
    def generate(self, prompt: str) -> str:
        raise NotImplementedError("Connect an AI provider adapter")


class MockAIAdapter(AIAdapter):
    def generate(self, prompt: str) -> str:
        return f"Generated concept from prompt: {prompt}"
