"""Stickman Studio automation engine entrypoint."""

from datetime import datetime

try:
    from automation.pipeline_runner import PipelineRunner
except ImportError:
    PipelineRunner = None


def run_pipeline():
    print(f"Stickman Studio started: {datetime.now().isoformat()}")

    if PipelineRunner:
        runner = PipelineRunner()
        return runner.run()

    stages = [
        "idea_generation",
        "script_generation",
        "scene_planning",
        "render_pipeline",
        "quality_check",
    ]
    for stage in stages:
        print(f"[READY] {stage}")


if __name__ == "__main__":
    run_pipeline()
