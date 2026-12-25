"""Stickman Studio v1.1 production batch foundations."""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class ProductionJob:
    job_id: str
    status: str = "queued"
    created_at: str = ""

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.utcnow().isoformat()


class ProductionBatch:
    def __init__(self):
        self.providers = {
            "ai": "adapter",
            "voice": "adapter",
            "render": "adapter",
            "publish": "adapter",
        }

    def create_job(self, job_id: str):
        return ProductionJob(job_id=job_id)
