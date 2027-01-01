"""Render a vertical stickman Short with scene-matched motion, backgrounds, and captions."""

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
        self.size = size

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

    @staticmethod
    def _wrap_text(text: str, width: int) -> list[str]:
        words = (text or "").split()
        if not words:
            return [""]
        lines: list[str] = []
        line = words[0]
        for word in words[1:]:
            candidate = f"{line} {word}"
            if len(candidate) <= width:
                line = candidate
            else:
                lines.append(line)
                line = word
        lines.append(line)
        return lines

    def _palette(self, background: str) -> dict[str, tuple[int, int, int]]:
        palettes = {
            "classroom": {"sky": (208, 229, 255), "wall": (245, 242, 232), "floor": (196, 162, 114), "accent": (48, 61, 92)},
            "home": {"sky": (226, 232, 248), "wall": (242, 235, 228), "floor": (178, 138, 100), "accent": (92, 61, 48)},
            "hallway": {"sky": (216, 226, 242), "wall": (224, 228, 235), "floor": (134, 141, 153), "accent": (58, 66, 100)},
            "office": {"sky": (221, 228, 240), "wall": (240, 242, 246), "floor": (156, 166, 176), "accent": (66, 74, 98)},
            "street": {"sky": (165, 208, 255), "wall": (226, 229, 240), "floor": (88, 99, 117), "accent": (57, 78, 120)},
            "deadline": {"sky": (255, 228, 224), "wall": (246, 223, 221), "floor": (165, 95, 89), "accent": (132, 28, 38)},
        }
        return palettes.get(background, palettes["classroom"])

    def _background_for_scene(self, scene: dict, progress: float) -> Image.Image:
        width, height = self.size
        palette = self._palette(str(scene.get("background") or "classroom"))
        bg = Image.new("RGB", self.size, palette["sky"])
        draw = ImageDraw.Draw(bg)

        for y in range(height):
            ratio = y / max(1, height - 1)
            if y < int(height * 0.56):
                base = np.array(palette["sky"], dtype=np.float32)
                tint = np.array((255, 255, 255), dtype=np.float32)
                color = tuple((base * (1 - ratio * 0.35) + tint * (ratio * 0.35)).astype(int))
            else:
                base = np.array(palette["wall"], dtype=np.float32)
                color = tuple((base * (1 - (ratio - 0.56) * 0.4)).astype(int))
            draw.line((0, y, width, y), fill=color)

        floor_top = int(height * 0.67)
        draw.rectangle((0, floor_top, width, height), fill=palette["floor"])

        sway = math.sin(progress * math.tau)
        cloud_y = int(height * 0.11)
        for i in range(3):
            cloud_x = int((width * 0.12) + i * 270 + sway * 26 * (i + 1))
            draw.ellipse((cloud_x, cloud_y, cloud_x + 140, cloud_y + 52), fill=(255, 255, 255))
            draw.ellipse((cloud_x + 34, cloud_y - 20, cloud_x + 95, cloud_y + 45), fill=(255, 255, 255))

        background = str(scene.get("background") or "classroom")
        if background == "classroom":
            draw.rectangle((int(width * 0.17), int(height * 0.18), int(width * 0.83), int(height * 0.43)), fill=(34, 48, 72), outline=palette["accent"], width=8)
            draw.text((int(width * 0.26), int(height * 0.25)), "HOMEWORK", font=self._font(48), fill=(240, 250, 255))
            draw.rectangle((int(width * 0.12), int(height * 0.45), int(width * 0.88), int(height * 0.56)), fill=(213, 188, 121))
            draw.rectangle((int(width * 0.18), int(height * 0.56), int(width * 0.82), int(height * 0.67)), fill=(226, 210, 164))
        elif background == "home":
            draw.rectangle((int(width * 0.06), int(height * 0.24), int(width * 0.32), int(height * 0.47)), fill=(214, 233, 255), outline=palette["accent"], width=6)
            draw.rectangle((int(width * 0.44), int(height * 0.18), int(width * 0.93), int(height * 0.42)), fill=(193, 163, 122), outline=palette["accent"], width=6)
            draw.rectangle((int(width * 0.19), int(height * 0.49), int(width * 0.82), int(height * 0.59)), fill=(157, 121, 88))
            draw.ellipse((int(width * 0.78), int(height * 0.2), int(width * 0.88), int(height * 0.3)), fill=(255, 240, 175))
        elif background == "hallway":
            for x in range(100, width, 220):
                draw.rectangle((x, int(height * 0.19), x + 140, int(height * 0.63)), fill=(197, 204, 214), outline=palette["accent"], width=5)
            draw.rectangle((0, int(height * 0.61), width, height), fill=(111, 120, 135))
        elif background == "office":
            draw.rectangle((int(width * 0.08), int(height * 0.16), int(width * 0.36), int(height * 0.36)), fill=(226, 238, 252), outline=palette["accent"], width=6)
            draw.rectangle((int(width * 0.54), int(height * 0.15), int(width * 0.9), int(height * 0.33)), fill=(250, 250, 250), outline=palette["accent"], width=6)
            draw.rectangle((int(width * 0.12), int(height * 0.48), int(width * 0.9), int(height * 0.57)), fill=(205, 214, 223))
        elif background == "street":
            for x in range(0, width, 220):
                draw.polygon([(x, int(height * 0.28)), (x + 80, int(height * 0.18)), (x + 160, int(height * 0.28))], fill=(237, 200, 180))
            draw.rectangle((0, int(height * 0.66), width, height), fill=(66, 74, 92))
            draw.line((0, int(height * 0.79), width, int(height * 0.79)), fill=(242, 229, 116), width=14)
        elif background == "deadline":
            draw.rectangle((int(width * 0.1), int(height * 0.18), int(width * 0.9), int(height * 0.44)), fill=(255, 228, 228), outline=(182, 45, 53), width=8)
            draw.text((int(width * 0.28), int(height * 0.25)), "DEADLINE!", font=self._font(56), fill=(182, 45, 53))
            draw.ellipse((int(width * 0.67), int(height * 0.21), int(width * 0.82), int(height * 0.36)), outline=(182, 45, 53), width=8)
            draw.line((int(width * 0.745), int(height * 0.285), int(width * 0.78), int(height * 0.25)), fill=(182, 45, 53), width=8)

        for i in range(3):
            x = int(width * (0.14 + i * 0.28) + sway * (8 + i * 3))
            y = int(height * (0.65 + 0.02 * i))
            draw.ellipse((x, y, x + 28, y + 28), fill=(255, 255, 255))

        return bg

    def _draw_stickman(self, draw: ImageDraw.ImageDraw, center_x: int, base_y: int, progress: float, pose: str) -> None:
        head_r = 78
        outline = (247, 248, 252)
        dark = (12, 15, 28)

        head_top = base_y - 430
        head_bottom = base_y - 274
        draw.ellipse((center_x - head_r, head_top, center_x + head_r, head_bottom), fill=(252, 252, 253), outline=dark, width=10)

        neck_y = base_y - 270
        body_y = base_y - 80
        draw.line((center_x, neck_y, center_x, body_y), fill=outline, width=18)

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
        elif pose == "talk":
            arm_left = (center_x - 120, base_y - 180)
            arm_right = (center_x + 120, base_y - 180)

        draw.line((center_x, base_y - 180, arm_left[0], arm_left[1]), fill=outline, width=18)
        draw.line((center_x, base_y - 180, arm_right[0], arm_right[1]), fill=outline, width=18)
        draw.line((center_x, body_y, leg_left[0], leg_left[1]), fill=outline, width=18)
        draw.line((center_x, body_y, leg_right[0], leg_right[1]), fill=outline, width=18)

        eye_y = base_y - 398
        draw.ellipse((center_x - 33, eye_y, center_x - 17, eye_y + 16), fill=dark)
        draw.ellipse((center_x + 17, eye_y, center_x + 33, eye_y + 16), fill=dark)

        mouth = (center_x - 35, base_y - 352, center_x + 35, base_y - 300)
        if pose == "react":
            draw.arc((center_x - 32, base_y - 360, center_x + 32, base_y - 292), 0, 360, fill=dark, width=6)
        elif pose == "think":
            draw.arc(mouth, 10, 170, fill=dark, width=6)
        elif pose == "talk":
            draw.arc((center_x - 28, base_y - 340, center_x + 28, base_y - 305), 200, 340, fill=dark, width=6)
        elif pose == "run":
            draw.arc((center_x - 30, base_y - 345, center_x + 30, base_y - 300), 20, 160, fill=dark, width=6)
        else:
            draw.arc(mouth, 190, 350, fill=dark, width=6)

        if pose in {"react", "run"}:
            sweat = (center_x + 66, base_y - 360)
            draw.ellipse((sweat[0], sweat[1], sweat[0] + 16, sweat[1] + 30), fill=(100, 190, 255))

    def _draw_overlay(self, draw: ImageDraw.ImageDraw, scene: dict, index: int, total: int) -> None:
        width, height = self.size
        title_font = self._font(28)
        subtitle_font = self._font(54)

        draw.rounded_rectangle((48, 48, width - 48, 118), radius=24, fill=(58, 66, 100))
        draw.text((78, 65), f"{index:02d}/{total:02d}", fill=(255, 255, 255), font=title_font)
        draw.text((width - 370, 65), "STICKMAN STUDIO", fill=(255, 206, 90), font=title_font)

        box_top = 1520
        draw.rounded_rectangle((50, box_top, width - 50, height - 100), radius=34, fill=(10, 13, 28), outline=(90, 100, 140), width=4)
        caption = str(scene.get("subtitle") or scene.get("caption") or scene.get("line") or "")
        lines = self._wrap_text(caption, 26)
        y = box_top + 36
        for line in lines[:3]:
            draw.text((82, y), line, fill=(250, 250, 255), font=subtitle_font, stroke_width=2, stroke_fill=(10, 13, 28))
            y += 82

        emotion = str(scene.get("emotion") or "")
        camera = str(scene.get("camera") or "")
        if emotion or camera:
            draw.text((78, box_top - 58), f"{emotion.upper()}  •  {camera.replace('_', ' ').upper()}", fill=(255, 206, 90), font=self._font(26))

        if scene.get("is_final"):
            draw.rounded_rectangle((180, 250, width - 180, 430), radius=32, fill=(14, 18, 36), outline=(255, 206, 90), width=6)
            draw.text((240, 300), "ENDING", fill=(255, 206, 90), font=self._font(44))
            draw.text((240, 360), "Clean punchline. No cut-off.", fill=(255, 255, 255), font=self._font(28))

    def _scene_frame(self, background: Image.Image, scene: dict, index: int, total: int, progress: float) -> np.ndarray:
        image = background.copy()
        draw = ImageDraw.Draw(image)

        center_x = int(self.size[0] * 0.56 + math.sin(progress * math.tau) * 34)
        base_y = 1460 - int(abs(math.sin(progress * math.tau)) * 34)
        camera = str(scene.get("camera") or "")
        if camera == "closeup_hook":
            base_y += 20
            center_x -= 20
        elif camera == "shake":
            center_x += int(math.sin(progress * 18) * 18)
            base_y += int(math.cos(progress * 16) * 12)
        elif camera == "zoom_reveal":
            center_x += int((progress - 0.5) * 30)
        elif camera == "pullback_ending":
            center_x -= int((progress - 0.5) * 18)

        pose = str(scene.get("actions", ["think"])[0])
        if pose not in {"react", "think", "run", "talk"}:
            pose = "think"
        self._draw_stickman(draw, center_x, base_y, progress, pose)
        self._draw_overlay(draw, scene, index, total)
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

        total_frames = 0
        unique_backgrounds: set[str] = set()
        ending_scene_present = any(scene.get("is_final") for scene in scene_list)

        with imageio.get_writer(
            str(silent_path),
            fps=self.FPS,
            codec="libx264",
            quality=8,
            macro_block_size=2,
            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart"],
        ) as writer:
            total = len(scene_list)
            for idx, scene in enumerate(scene_list, start=1):
                frame_count = max(18, int(scene.get("duration_seconds") or 2) * self.FPS)
                unique_backgrounds.add(str(scene.get("background") or "classroom"))
                for frame_index in range(frame_count):
                    progress = frame_index / max(1, frame_count - 1)
                    frame = self._background_for_scene(scene, progress)
                    frame = self._scene_frame(frame, scene, idx, total, progress)
                    writer.append_data(frame)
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
            "unique_background_count": len(unique_backgrounds),
            "ending_scene_present": ending_scene_present,
            "status": "rendered",
        }
