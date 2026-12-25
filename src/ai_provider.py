"""AI provider abstraction for future model integrations."""

class AIProvider:
    def generate(self, prompt: str) -> str:
        return f"Generated response placeholder for: {prompt}"
