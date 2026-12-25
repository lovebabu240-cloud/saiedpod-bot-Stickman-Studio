"""Storage manager foundation for generated assets and outputs."""

from pathlib import Path


class StorageManager:
    def __init__(self, root="storage"):
        self.root = Path(root)
        self.root.mkdir(exist_ok=True)

    def get_path(self, name):
        return self.root / name
