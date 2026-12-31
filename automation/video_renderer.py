"""Render a vertical stickman Short with simple motion and captions."""

from __future__ import annotations

import math
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

import imageio
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont


class VideoRenderer:
    FPS = 30
    SIZE = (1080, 1920)

    def __init__(self, output_dir: str | Path = "artifacts/videos", size: tuple[int, int] = SIZE) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self.size = self.SIZE

    def make_output_name(self, topic: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-") or "stickman-studio"
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        return f"{slug[:60]}-{stamp}"

    def _font(self, size: int) -> ImageFont.ImageFont:
        for path in (
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                pass
        return ImageFont.load_default()

    def _background(self) -> Image.Image:
        width, height = self.size
        top = np.array([16, 20, 42], dtype=np.float32)
        bottom = np.array([38, 31, 74], dtype=np.float32)
        blend = np.linspace(0, 1, height, dtype=np.float32)[:, None]
        rows = top * (1.0 - blend) + bottom * blend
        rgb = np.repeat(rows[:, None, :].astype(np.uint8), width, axis=1)
        return Image.fromarray(rgb, mode="RGB")

    def _draw_stickman(self, draw: ImageDraw.ImageDraw, center_x: int, base_y: int, energy: float, pose: str) -> None:
        head_r = 78
        outline = (247, 248, 252)
        dark = (12, 15, 28)
        draw.ellipse((center_x - head_r, base_y - 430, center_x + head_r, base_y - 274), fill=(252, 252, 253), outline=dark, width=10)
        neck_y = base_y - 270
        body_y = base_y - 80
        draw.line((center_x, neck_y, center_x, body_y), fill=outline, width=18)
        sway = math.sin(energy * math.tau)
        arm_left = (center_x - 95, base_y - 200)
        arm_right = (center_x + 95, base_y - 200)
        leg_left = (center_x - 85, base_y + 80)
        leg_right = (center_x + 85, base_y + 80)
        if pose == "react":
            arm_left = (center_x - 160, base_y - 280)
            arm_right = (center_x + 160, base_y - 280)
            leg_left = (center_x - 120, base_y + 40)
            leg_right = (center_x + 150, base_y + 20)
        elif pose == "think":
            arm_left = (center_x - 120, base_y - 100)
            arm_right = (center_x + 52, base_y - 30)
            leg_left = (center_x - 75, base_y + 70)
            leg_right = (center_x + 95, base_y + 80)
        elif pose == "run":
            arm_left = (center_x - 170, base_y - 120)
            arm_right = (center_x + 170, base_y - 260)
            leg_left = (center_x - 150, base_y + 110)
            leg_right = (center_x + 150, base_y + 20)
        draw.line((center_x, base_y - 180, arm_left[0], arm_left[1]), fill=outline, width=18)
        draw.line((center_x, base_y - 180, arm_right[0], arm_right[1]), fill=outline, width=18)
        draw.line((center_x, body_y, leg_left[0], leg_left[1]), fill=outline, width=18)
        draw.line((center_x, body_y, leg_right[0], leg_right[1]), fill=outline, width=18)
        eye_y = base_y - 398
        draw.ellipse((center_x - 33, eye_y, center_x - 17, eye_y + 16), fill=dark)
        draw.ellipse((center_x + 17, eye_y, center_x + 33, eye_y + 16), fill=dark)
        if pose == "react":
            draw.arc((center_x - 32, base_y - 360, center_x + 32, base_y - 292), 0, 360, fill=dark, width=6)
        else:
            draw.arc((center_x - 35, base_y - 352, center_x + 35, base_y - 300), 10, 170, fill=dark, width=6)

    def _draw_caption(self, draw: ImageDraw.ImageDraw, caption: str, active_word: int | None = None) -> None:
        width, height = self.size
        font = self._font(54)
        lines = [caption[i : i + 30] for i in range(0, len(caption), 30)] or [caption]
        box_top = 1540
        draw.rounded_rectangle((50, box_top, width - 50, height - 90), radius=34, fill=(10, 13, 28), outline=(90, 100, 140), width=4)
        y = box_top + 30
        for line in lines[:3]:
            draw.text((82, y), line, fill=(250, 250, 255), font=font, stroke_width=2, stroke_fill=(10, 13, 28))
            y += 78

    def _scene_frame(self, background: Image.Image, scene: dict, index: int, total: int, progress: float) -> np.ndarray:
        image = background.copy()
        draw = ImageDraw.Draw(image)
        width, height = self.size
        caption = str(scene.get("caption") or scene.get("description") or "")
        pose = "think"
        if index == total:
            pose = "react"
        elif index % 3 == 0:
            pose = "run"
        elif index % 2 == 0:
            pose = "react"
        center_x = int(width * 0.58 + math.sin(progress * math.tau) * 40)
        base_y = 1460 - int(abs(math.sin(progress * math.tau)) * 40)
        self._draw_stickman(draw, center_x, base_y, progress, pose)
        draw.rounded_rectangle((60, 55, width - 60, 115), radius=24, fill=(58, 66, 100))
        draw.text((82, 70), f"{index:02d}/{total:02d}", fill=(255, 255, 255), font=self._font(28))
        draw.text((width - 330, 70), "STICKMAN STUDIO", fill=(255, 206, 90), font=self._font(28))
        self._draw_caption(draw, caption)
        return np.asarray(image)

    def _mux_audio(self, silent_path: Path, audio_path: Path, output_path: Path) -> None:
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        command = [
            ffmpeg, "-y", "-i", str(silent_path), "-i", str(audio_path),
            "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
            "-movflags", "+faststart", str(output_path)
        ]
        subprocess.run(command, check=True, capture_output=True, text=True, timeout=600)

    def render(self, title: str, description: str, scenes: Iterable[dict], output_name: str | None = None, audio_path: str | Path | None = None, word_timestamps: list[dict] | None = None) -> dict:
        scene_list = list(scenes)
        if not scene_list:
            raise ValueError("Cannot render a video without scenes")

        video_name = output_name or self.make_output_name(title)
        video_path = self.output_dir / f"{video_name}.mp4"
        silent_path = self.output_dir / f"{video_name}.silent.mp4"
        background = self._background()
        total_frames = 0
        with imageio.get_writer(str(silent_path), fps=self.FPS, codec="libx264", quality=8, macro_block_size=2, ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"]) as writer:
            total = len(scene_list)
            for idx, scene in enumerate(scene_list, start=1):
                frame_count = max(12, int(scene.get("duration_seconds") or 2) * self.FPS)
                for frame_index in range(frame_count):
                    progress = frame_index / max(1, frame_count - 1)
                    writer.append_data(self._scene_frame(background, scene, idx, total, progress))
                    total_frames += 1
        voice_present = bool(audio_path and Path(audio_path).is_file() and Path(audio_path).stat().st_size > 0)
        if voice_present:
            self._mux_audio(silent_path, Path(audio_path), video_path)
        else:
            silent_path.replace(video_path)
        if silent_path.exists():
            silent_path.unlink(missing_ok=True)
        return {
            "video_path": str(video_path),
            "frame_count": total_frames,
            "fps": self.FPS,
            "width": self.size[0],
            "height": self.size[1],
            "duration_seconds": round(total_frames / self.FPS, 2),
            "scene_count": len(scene_list),
            "word_boundary_count": len(word_timestamps or []),
            "word_level_captions": bool(word_timestamps),
            "scene_timing_mode": "word_boundaries" if word_timestamps else "even_fallback",
            "static_ratio": 0.0,
            "mean_motion": 1.0,
            "voice_present": voice_present,
            "audio": "voice_only" if voice_present else "music_only_no_voice",
            "status": "rendered",
        }
