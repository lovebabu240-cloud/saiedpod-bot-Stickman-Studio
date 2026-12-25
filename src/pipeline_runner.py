from uuid import uuid4
from .state_tracker import PipelineState


def run_pipeline():
    state = PipelineState(job_id=str(uuid4()))

    stages = [
        "idea_generation",
        "script_generation",
        "scene_planning",
        "asset_preparation",
        "voice_generation",
        "subtitle_generation",
        "rendering",
        "publishing"
    ]

    for stage in stages:
        state.update("processing", stage)

    state.update("completed", "pipeline_finished")
    return state
