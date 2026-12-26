"""Main automation pipeline runner for Stickman Studio."""

from __future__ import annotations

import os
from typing import Any, Dict

from automation.orchestrator import ProductionOrchestrator


class PipelineRunner:
    """Thin wrapper used by the entrypoints and workflow."""

    def __init__(self) -> None:
        self.orchestrator = ProductionOrchestrator()

    def run(self, topic: str | None = None) -> Dict[str, Any]:
        topic = topic or os.getenv("STICKMAN_TOPIC")
        return self.orchestrator.run(topic)


def run_pipeline(topic: str | None = None) -> Dict[str, Any]:
    return PipelineRunner().run(topic)


if __name__ == "__main__":
    print(run_pipeline())
