"""Video rendering pipeline foundation."""

from dataclasses import dataclass


@dataclass
class RenderJob:
    scenes: list
    output: str


class Renderer:
    def render(self, job: RenderJob):
        return {
            "status": "ready",
            "output": job.output,
            "scenes": len(job.scenes),
        }
