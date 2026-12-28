"""Regression tests for vertical Shorts frame composition."""

import numpy as np

from automation.video_renderer import VideoRenderer


def test_scene_frame_is_vertical_rgb_and_renders_beat_prop(tmp_path):
    renderer = VideoRenderer(output_dir=tmp_path)
    scene = {
        "title": "Hook",
        "description": "A sudden problem appears and the stickman reacts.",
        "duration_seconds": 5,
        "characters": ["stickman"],
        "actions": ["point at the problem", "lean forward"],
        "camera": "fast zoom in",
        "beat": "hook",
        "mood": "urgent hook",
    }

    frame = renderer._scene_to_frame(
        title="A Much Longer Example Title That Must Not Be Cut Off",
        description=scene["description"],
        scene=scene,
        scene_index=1,
        scene_total=5,
        progress=0.5,
        current_time=2.5,
        captions=[
            {"word": "This", "start": 0.0, "end": 0.5},
            {"word": "is", "start": 0.5, "end": 1.0},
            {"word": "a", "start": 1.0, "end": 1.5},
            {"word": "test", "start": 1.5, "end": 3.0},
        ],
    )

    assert isinstance(frame, np.ndarray)
    assert frame.shape == (1920, 1080, 3)
    assert frame.dtype == np.uint8
    assert np.unique(frame.reshape(-1, 3), axis=0).shape[0] > 20
