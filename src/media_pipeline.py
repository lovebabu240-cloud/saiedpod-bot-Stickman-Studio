"""Media pipeline foundation for Stickman Studio v1.1.

Provides a provider-agnostic flow for voice, subtitles and rendering adapters.
"""

from dataclasses import dataclass


@dataclass
class MediaJob:
    job_id: str
    script: str
    status: str = "queued"


class MediaPipeline:
    def process(self, job: MediaJob):
        job.status = "processing"
        return job
