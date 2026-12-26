"""Main automation pipeline runner for Stickman Studio."""

from __future__ import annotations

import os
from typing import Any

from automation.orchestrator import ProductionOrchestrator


class PipelineRunner:
    """Thin wrapper used by the CLI and GitHub Actions workflow."""

    def __init__(self) -> None:
        self.orchestrator = ProductionOrchestrator()

    def run(self, topic: str | None = None, dry_run: bool = False) -> dict[str, Any]:
        selected_topic = (topic or os.getenv("STICKMAN_TOPIC") or "daily stickman studio update").strip()
        return self.orchestrator.run(selected_topic, dry_run=dry_run)


def run_pipeline(topic: str | None = None, dry_run: bool = False) -> dict[str, Any]:
    return PipelineRunner().run(topic=topic, dry_run=dry_run)


if __name__ == "__main__":
    import json

    print(json.dumps(run_pipeline(), ensure_ascii=False, indent=2))
