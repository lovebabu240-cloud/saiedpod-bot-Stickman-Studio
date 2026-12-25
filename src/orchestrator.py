"""Stickman Studio v1.2 pipeline orchestrator.

Coordinates production stages while keeping providers replaceable.
"""

from datetime import datetime


class ProductionOrchestrator:
    def __init__(self, pipeline=None):
        self.pipeline = pipeline or []

    def run(self, topic: str):
        job = {
            "topic": topic,
            "status": "started",
            "started_at": datetime.utcnow().isoformat(),
            "steps": [],
        }

        for step in self.pipeline:
            job["steps"].append(step)

        job["status"] = "ready_for_execution"
        return job


if __name__ == "__main__":
    orchestrator = ProductionOrchestrator(
        ["script", "scenes", "assets", "voice", "render", "publish", "analytics"]
    )
    print(orchestrator.run("demo stickman episode"))
