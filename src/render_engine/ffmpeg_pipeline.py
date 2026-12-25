"""FFmpeg rendering pipeline foundation for Stickman-Studio."""

from dataclasses import dataclass


@dataclass
class RenderConfig:
    width: int = 1080
    height: int = 1920
    fps: int = 30


class FFmpegPipeline:
    def __init__(self, config=None):
        self.config = config or RenderConfig()

    def build_command(self, inputs, output):
        return ["ffmpeg", "-i", inputs, output]
