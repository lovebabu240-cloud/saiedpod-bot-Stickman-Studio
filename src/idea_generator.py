"""Idea generation module foundation."""


def generate_ideas(topic="stickman stories", count=5):
    return [f"{topic} concept #{i}" for i in range(1, count + 1)]


if __name__ == "__main__":
    print(generate_ideas())
