"""Scene planning module for Stickman Studio."""


def create_scene_plan(script):
    """Convert a short script into simple animation scenes."""
    scenes = []
    lines = [line.strip() for line in script.split("\n") if line.strip()]

    for index, line in enumerate(lines, start=1):
        scenes.append({
            "scene": index,
            "description": line,
            "duration_seconds": 3,
        })

    return scenes
