"""Animation and video render pipeline foundation."""

from dataclasses import dataclass


@dataclass
class RenderJob:
    scene_id: int
    status: str = "pending"


class RenderPipeline:
    def submit(self, scene_id: int) -> RenderJob:
        return RenderJob(scene_id=scene_id)

    def process(self, job: RenderJob):
        job.status = "processing"
        return job
