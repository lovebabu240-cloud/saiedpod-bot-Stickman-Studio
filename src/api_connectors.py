"""Provider connector interfaces for external services."""

class AIConnector:
    def generate(self, prompt: str):
        raise NotImplementedError


class VoiceConnector:
    def synthesize(self, text: str):
        raise NotImplementedError


class RenderConnector:
    def render(self, scenes):
        raise NotImplementedError


class PublishConnector:
    def upload(self, video, metadata):
        raise NotImplementedError
