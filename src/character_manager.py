"""Character and animation style configuration manager."""

DEFAULT_CHARACTER = {
    "name": "Stickman",
    "style": "minimal_2d",
    "expressions": ["happy", "sad", "surprised"],
}


def get_character_template():
    return DEFAULT_CHARACTER.copy()
