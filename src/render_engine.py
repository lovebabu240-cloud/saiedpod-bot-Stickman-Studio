"""Rendering engine interface."""


def render_scene(scene):
    """Placeholder render adapter for future animation backends."""
    return {
        "status": "queued",
        "scene": scene,
        "output": None,
    }
