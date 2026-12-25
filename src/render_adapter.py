"""Rendering adapter foundation for future engines."""


class RenderAdapter:
    def render(self, scenes):
        return {
            "status": "queued",
            "scenes": scenes,
        }
