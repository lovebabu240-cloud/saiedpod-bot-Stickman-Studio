"""Character asset management foundation."""

from dataclasses import dataclass


@dataclass
class Character:
    name: str
    style: str = "stickman"


class CharacterLibrary:
    def __init__(self):
        self.characters = {}

    def add(self, character: Character):
        self.characters[character.name] = character

    def get(self, name):
        return self.characters.get(name)
