"""Subtitle generation foundation."""


def generate_subtitles(lines):
    return [
        {"text": line, "start": index * 2, "end": (index + 1) * 2}
        for index, line in enumerate(lines)
    ]
