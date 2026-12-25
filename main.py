"""Stickman Studio automation engine starter."""

from datetime import datetime


def run_pipeline():
    stages = [
        "idea_generation",
        "script_generation",
        "scene_planning",
        "render_pipeline",
        "quality_check",
    ]
    print(f"Stickman Studio started: {datetime.now().isoformat()}")
    for stage in stages:
        print(f"[READY] {stage}")


if __name__ == "__main__":
    run_pipeline()
