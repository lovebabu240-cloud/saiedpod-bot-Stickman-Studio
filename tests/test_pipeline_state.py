from src.state_tracker import PipelineState


def test_pipeline_state_update():
    state = PipelineState(job_id="test")
    state.update("processing", "render")

    assert state.status == "processing"
    assert "render" in state.steps
