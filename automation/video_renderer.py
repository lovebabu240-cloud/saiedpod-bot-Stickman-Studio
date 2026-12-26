"""Render animated stickman MP4 videos with optional narration audio."""

from __future__ import annotations

import math
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from textwrap import wrap
from typing import Iterable

import imageio.v2 as imageio
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont


class VideoRenderer:
    FPS = 24

    def __init__(
        self,
        output_dir: str | Path = "artifacts/videos",
        size: tuple[int, int] = (1280, 720),
    ) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.size = size

    def make_output_name(self, topic: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-") or "stickman-studio"
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        return f"{slug[:60]}-{stamp}"

    def _load_font(self, size: int) -> ImageFont.ImageFont:
        try:
            return ImageFont.truetype("DejaVuSans.ttf", size=size)
        except OSError:
            return ImageFont.load_default()

    def _wrap_text(self, text: str, width: int = 38) -> list[str]:
        lines: list[str] = []
        for paragraph in text.splitlines():
            if not paragraph.strip():
                lines.append("")
            else:
                lines.extend(wrap(paragraph, width=width) or [paragraph])
        return lines

    def _draw_stickman(self, draw: ImageDraw.ImageDraw, progress: float) -> None:
        width, height = self.size
        sway = math.sin(progress * math.tau)
        center_x = int(width * 0.80 + 16 * math.sin(progress * math.tau))
        head_y = height - 330
        shoulder_y = head_y + 62
        hip_y = height - 155
        ground_y = height - 82
        stroke = (245, 245, 250)

        draw.line((width * 0.66, ground_y, width * 0.96, ground_y), fill=(80, 85, 105), width=4)
        draw.ellipse(
            (center_x - 34, head_y - 34, center_x + 34, head_y + 34),
            outline=stroke,
            width=8,
        )
        draw.line((center_x, head_y + 36, center_x, hip_y), fill=stroke, width=9)
        draw.line(
            (center_x, shoulder_y, center_x - 74, shoulder_y + 34 + int(24 * sway)),
            fill=stroke,
            width=8,
        )
        draw.line(
            (center_x, shoulder_y, center_x + 74, shoulder_y + 34 - int(24 * sway)),
            fill=stroke,
            width=8,
        )
        draw.line(
            (center_x, hip_y, center_x - 48 - int(18 * sway), ground_y),
            fill=stroke,
            width=9,
        )
        draw.line(
            (center_x, hip_y, center_x + 48 + int(18 * sway), ground_y),
            fill=stroke,
            width=9,
        )
        draw.ellipse((center_x - 6, head_y - 5, center_x - 1, head_y), fill=stroke)
        draw.ellipse((center_x + 1, head_y - 5, center_x + 6, head_y), fill=stroke)

    def _scene_to_frame(
        self,
        title: str,
        description: str,
        scene: dict,
        scene_index: int,
        scene_total: int,
        progress: float,
    ) -> np.ndarray:
        image = Image.new("RGB", self.size, color=(18, 20, 30))
        draw = ImageDraw.Draw(image)
        title_font = self._load_font(43)
        body_font = self._load_font(30)
        small_font = self._load_font(22)

        draw.text((58, 48), title[:52], fill=(255, 255, 255), font=title_font)
        draw.text(
            (60, 112),
            f"SCENE {scene_index:02d} / {scene_total:02d}",
            fill=(150, 190, 245),
            font=small_font,
        )

        y = 180
        for line in self._wrap_text(description, width=36)[:9]:
            draw.text((60, y), line, fill=(230, 232, 240), font=body_font)
            y += 45

        actions = scene.get("actions") or scene.get("characters") or []
        footer = ", ".join(str(item) for item in actions) if actions else "Original Stickman Studio animation"
        draw.text((60, self.size[1] - 64), footer[:76], fill=(160, 170, 190), font=small_font)

        self._draw_stickman(draw, progress)
        return np.asarray(image)

    def render(
        self,
        title: str,
        description: str,
        scenes: Iterable[dict],
        output_name: str | None = None,
        audio_path: str | Path | None = None,
    ) -> dict:
        scene_list = list(scenes)
        if not scene_list:
            scene_list = [{"description": description or title, "duration_seconds": 4, "actions": []}]

        video_name = output_name or self.make_output_name(title)
        video_path = self.output_dir / f"{video_name}.mp4"
        audio_file = Path(audio_path) if audio_path else None
        has_audio = audio_file is not None and audio_file.is_file() and audio_file.stat().st_size > 0
        silent_path = self.output_dir / f"{video_name}.silent.mp4" if has_audio else video_path

        total_frames = 0
        writer = imageio.get_writer(
            str(silent_path),
            fps=self.FPS,
            codec="libx264",
            quality=8,
            macro_block_size=16,
            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"],
        )
        try:
            for index, scene in enumerate(scene_list, start=1):
                scene_description = scene.get("description") or description or title
                try:
                    duration = int(scene.get("duration_seconds") or 4)
                except (TypeError, ValueError):
                    duration = 4
                duration = max(1, min(duration, 8))
                frame_total = duration * self.FPS
                for frame_index in range(frame_total):
                    progress = frame_index / max(1, frame_total)
                    frame = self._scene_to_frame(
                        title,
                        scene_description,
                        scene,
                        index,
                        len(scene_list),
                        progress,
                    )
                    writer.append_data(frame)
                total_frames += frame_total
        finally:
            writer.close()

        audio_status = "not_available"
        if has_audio:
            ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
            command = [
                ffmpeg,
                "-y",
                "-i",
                str(silent_path),
                "-i",
                str(audio_file),
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                "-af",
                "apad",
                "-shortest",
                "-movflags",
                "+faststart",
                str(video_path),
            ]
            try:
                subprocess.run(command, check=True, capture_output=True, text=True, timeout=240)
            finally:
                if silent_path.exists():
                    silent_path.unlink()
            audio_status = "merged"

        duration_seconds = round(total_frames / self.FPS, 2)
        return {
            "video_path": str(video_path),
            "frame_count": total_frames,
            "fps": self.FPS,
            "duration_seconds": duration_seconds,
            "scene_count": len(scene_list),
            "audio": audio_status,
            "status": "rendered",
        }
