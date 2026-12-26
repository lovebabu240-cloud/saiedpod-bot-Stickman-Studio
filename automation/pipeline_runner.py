"""Main automation pipeline runner for Stickman Studio."""

from __future__ import annotations

import os
from typing import Any, Dict

from automation.orchestrator import ProductionOrchestrator


class PipelineRunner:
    def __init__(self, topic: str | None = None) -> None:
        self.topic = topic or os.getenv("STICKMAN_TOPIC") or "daily stickman studio update"
        self.orchestrator = ProductionOrchestrator()

    def run(self) -> Dict[str, Any]:
        return self.orchestrator.run(self.topic)


def run_pipeline() -> Dict[str, Any]:
    return PipelineRunner().run()


if __name__ == "__main__":
    print(run_pipeline())
