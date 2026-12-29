"""Simple pipeline state tracking for Stickman Studio."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class PipelineState:
    """Track the status and ordered steps for a pipeline job."""

    job_id: str
    status: str = "queued"
    steps: List[str] = field(default_factory=list)

    def update(self, status: str, step: str | None = None) -> None:
        """Update the current status and optionally append a step label."""
        self.status = status
        if step:
            self.steps.append(step)
