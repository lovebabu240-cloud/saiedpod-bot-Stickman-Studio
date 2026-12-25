from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class PipelineState:
    job_id: str
    status: str = "queued"
    steps: list = field(default_factory=list)
    updated_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def update(self, status, step):
        self.status = status
        self.steps.append(step)
        self.updated_at = datetime.utcnow().isoformat()
