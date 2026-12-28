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


def test_cleaning_robot_story_renders_a_robot_specific_scan_prop(tmp_path):
    from PIL import Image, ImageDraw

    renderer = VideoRenderer(output_dir=tmp_path)
    image = Image.new("RGBA", renderer.size, (0, 0, 0, 255))
    draw = ImageDraw.Draw(image)
    renderer._draw_scene_prop(
        draw,
        {
            "title": "Marked for Cleaning",
            "description": "A robot vacuum scans Stickman and projects a red X.",
            "visual_focus": "robot scan and red X",
            "narration": "The robot scans him and tags him as trash.",
            "beat": "hook",
        },
    )

    pixels = np.asarray(image)
    stage_prop = pixels[1165:1510, 160:500, :]
    red_scan_pixels = (
        (stage_prop[:, :, 0] > 220)
        & (stage_prop[:, :, 1] < 120)
        & (stage_prop[:, :, 2] < 130)
    )
    assert int(red_scan_pixels.sum()) > 150
    assert np.unique(stage_prop.reshape(-1, 4), axis=0).shape[0] > 40


def test_cleaning_robot_punchline_draws_bin_and_recyclable_label(tmp_path):
    from PIL import Image, ImageDraw

    renderer = VideoRenderer(output_dir=tmp_path)
    image = Image.new("RGBA", renderer.size, (0, 0, 0, 255))
    draw = ImageDraw.Draw(image)
    renderer._draw_scene_prop(
        draw,
        {
            "title": "Promotion to Trash",
            "description": "The robot drops Stickman into a bin and labels him recyclable.",
            "visual_focus": "Stickman in bin with RECYCLABLE label",
            "beat": "punchline",
        },
    )

    pixels = np.asarray(image)
    prop = pixels[1165:1510, 160:500, :]
    green_pixels = (
        (prop[:, :, 1] > 170)
        & (prop[:, :, 0] < 190)
        & (prop[:, :, 2] < 210)
    )
    assert int(green_pixels.sum()) > 100


def test_recyclable_punchline_places_stickman_inside_the_bin(tmp_path):
    from PIL import Image, ImageDraw

    renderer = VideoRenderer(output_dir=tmp_path)
    image = Image.new("RGBA", renderer.size, (0, 0, 0, 255))
    draw = ImageDraw.Draw(image)

    renderer._draw_stickman(
        draw,
        progress=0.5,
        energy=0.7,
        beat="punchline",
        scene={"title": "Promotion to Trash"},
    )

    pixels = np.asarray(image)
    bin_character = pixels[1325:1455, 275:385, :3]
    outside_standing_area = pixels[1080:1550, 660:850, :3]
    white_in_bin = np.all(bin_character > 220, axis=2)
    white_outside = np.all(outside_standing_area > 220, axis=2)

    assert int(white_in_bin.sum()) > 150
    assert int(white_outside.sum()) == 0
