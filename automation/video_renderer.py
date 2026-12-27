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
    FPS = 30

    def __init__(
        self,
        output_dir: str | Path = "artifacts/videos",
        size: tuple[int, int] = (1080, 1920),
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

    def _wrap_text(self, text: str, width: int = 30) -> list[str]:
        lines: list[str] = []
        for paragraph in text.splitlines():
            if not paragraph.strip():
                lines.append("")
            else:
                lines.extend(wrap(paragraph, width=width) or [paragraph])
        return lines

    def _scene_energy(self, scene: dict, scene_index: int, scene_total: int) -> float:
        beat = str(scene.get("beat") or "story").lower()
        camera = str(scene.get("camera") or "quick cut").lower()
        actions = " ".join(scene.get("actions") or []).lower()

        energy = 0.75
        if beat == "hook":
            energy += 0.45
        elif beat == "punchline":
            energy += 0.55
        elif beat == "escalation":
            energy += 0.30

        if any(token in camera for token in ("zoom", "push")):
            energy += 0.20
        if "reaction" in camera:
            energy += 0.15
        if any(token in actions for token in ("panic", "wild", "freeze", "laugh", "point", "run", "move")):
            energy += 0.18

        if scene_total > 1:
            energy += min(0.18, abs((scene_index - 1) / max(1, scene_total - 1) - 0.5) * 0.18)
        return min(1.6, energy)

    def _draw_stickman(
        self,
        draw: ImageDraw.ImageDraw,
        progress: float,
        intensity: float = 1.0,
        x_shift: float = 0.0,
        y_shift: float = 0.0,
        shake: float = 0.0,
    ) -> None:
        width, height = self.size
        sway = math.sin(progress * math.tau)
        bob = math.sin(progress * math.tau * 2.0)
        scale = 1.0 + 0.05 * math.sin(progress * math.tau * 0.5) * intensity

        center_x = int(width * 0.68 + 0.02 * sway + x_shift + shake * math.sin(progress * math.tau * 3.0))
        head_y = int(height * 0.62 + 16 * bob + y_shift + shake * math.cos(progress * math.tau * 2.0))
        head_r = int(44 * scale)
        shoulder_y = head_y + int(78 * scale)
        hip_y = head_y + int(262 * scale)
        ground_y = int(height * 0.90 + y_shift * 0.2)
        stroke = (245, 245, 250, 255)

        draw.ellipse(
            (center_x - head_r, head_y - head_r, center_x + head_r, head_y + head_r),
            outline=stroke,
            width=max(6, int(8 * scale)),
        )
        draw.line((center_x, head_y + head_r, center_x, hip_y), fill=stroke, width=max(7, int(10 * scale)))
        draw.line(
            (center_x, shoulder_y, center_x - int(92 * scale), shoulder_y + int(26 + 22 * sway)),
            fill=stroke,
            width=max(6, int(8 * scale)),
        )
        draw.line(
            (center_x, shoulder_y, center_x + int(92 * scale), shoulder_y + int(26 - 22 * sway)),
            fill=stroke,
            width=max(6, int(8 * scale)),
        )
        draw.line(
            (center_x, hip_y, center_x - int(68 * scale), ground_y),
            fill=stroke,
            width=max(7, int(9 * scale)),
        )
        draw.line(
            (center_x, hip_y, center_x + int(68 * scale), ground_y),
            fill=stroke,
            width=max(7, int(9 * scale)),
        )
        draw.ellipse((center_x - 8, head_y - 9, center_x - 2, head_y - 3), fill=stroke)
        draw.ellipse((center_x + 2, head_y - 9, center_x + 8, head_y - 3), fill=stroke)

        # motion lines to create a more animated feel
        line_alpha = int(140 + 70 * intensity)
        draw.line((center_x - 130, shoulder_y - 8, center_x - 170, shoulder_y - 26), fill=(120, 140, 180, line_alpha), width=4)
        draw.line((center_x + 118, shoulder_y - 12, center_x + 164, shoulder_y - 32), fill=(120, 140, 180, line_alpha), width=4)

    def _current_caption_index(self, captions: list[dict], current_time: float) -> int | None:
        for index, item in enumerate(captions):
            try:
                start = float(item.get("start", 0.0))
                end = float(item.get("end", 0.0))
            except (TypeError, ValueError):
                continue
            if start <= current_time < end:
                return index
        if captions:
            return len(captions) - 1
        return None

    def _draw_captions(
        self,
        image: Image.Image,
        draw: ImageDraw.ImageDraw,
        captions: list[dict],
        current_time: float,
    ) -> None:
        if not captions:
            return

        width, height = self.size
        current_index = self._current_caption_index(captions, current_time)
        if current_index is None:
            return

        start_index = max(0, current_index - 2)
        end_index = min(len(captions), current_index + 3)
        window = captions[start_index:end_index]

        box_left = 58
        box_top = height - 320
        box_right = width - 58
        box_bottom = height - 82
        draw.rounded_rectangle(
            (box_left, box_top, box_right, box_bottom),
            radius=34,
            fill=(0, 0, 0, 150),
            outline=(255, 255, 255, 44),
            width=2,
        )

        label_font = self._load_font(26)
        word_font = self._load_font(52)
        small_font = self._load_font(24)
        draw.text((box_left + 28, box_top + 18), "LIVE CAPTIONS", font=label_font, fill=(170, 195, 255, 255))

        x = box_left + 30
        y = box_top + 86
        line_height = 68
        max_x = box_right - 30

        for token_index, token in enumerate(window, start=start_index):
            word = str(token.get("word", ""))
            if not word:
                continue
            fill = (255, 220, 100, 255) if token_index == current_index else (245, 245, 245, 255)
            bbox = draw.textbbox((0, 0), word, font=word_font)
            word_width = bbox[2] - bbox[0]
            if x + word_width > max_x:
                x = box_left + 30
                y += line_height
            if token_index == current_index:
                draw.rounded_rectangle(
                    (x - 10, y - 6, x + word_width + 12, y + 58),
                    radius=16,
                    fill=(255, 220, 100, 70),
                )
            draw.text((x, y), word, font=word_font, fill=fill)
            x += word_width + 26

        current_word = str(captions[current_index].get("word", ""))
        draw.text((box_left + 30, box_bottom - 42), current_word[:42], font=small_font, fill=(200, 210, 230, 255))

    def _scene_to_frame(
        self,
        title: str,
        description: str,
        scene: dict,
        scene_index: int,
        scene_total: int,
        progress: float,
        current_time: float,
        captions: list[dict],
    ) -> np.ndarray:
        scene_energy = self._scene_energy(scene, scene_index, scene_total)
        scene_title = str(scene.get("title") or f"Scene {scene_index}")
        camera = str(scene.get("camera") or "quick cut").lower()
        actions = " ".join(scene.get("actions") or []).lower()
        beat = str(scene.get("beat") or "story").lower()

        image = Image.new("RGBA", self.size, color=(15, 18, 28, 255))
        draw = ImageDraw.Draw(image)
        title_font = self._load_font(54)
        body_font = self._load_font(34)
        small_font = self._load_font(24)

        # animated background energy and panels
        bg_shift = int(18 * math.sin(progress * math.tau * scene_energy))
        draw.rounded_rectangle((44 + bg_shift, 34, 1036, 210), radius=42, fill=(24, 28, 44, 235), outline=(255, 255, 255, 36), width=2)
        draw.rounded_rectangle((54, 250, 620, 1000), radius=44, fill=(22, 26, 40, 220), outline=(255, 255, 255, 28), width=2)

        title_scale = 1.0 + (0.05 if beat == "hook" else 0.0)
        draw.text((82, 70), title[:30], fill=(255, 255, 255, 255), font=title_font)
        draw.text((82, 142), f"SCENE {scene_index:02d}/{scene_total:02d} · {camera}", fill=(155, 190, 255, 255), font=small_font)
        draw.text((82, 258), scene_title[:36], fill=(255, 220, 100, 255), font=body_font)

        y = 326
        for line in self._wrap_text(description, width=24)[:10]:
            draw.text((82, y), line, fill=(234, 236, 245, 255), font=body_font)
            y += 52

        footer = scene.get("actions") or scene.get("characters") or []
        footer_text = ", ".join(str(item) for item in footer) if footer else "Original Stickman Studio animation"
        draw.text((82, 940), footer_text[:42], fill=(160, 170, 190, 255), font=small_font)

        # action area reacts to scene energy
        stage_top = 1030
        draw.rounded_rectangle((54, stage_top, 1026, 1600), radius=56, fill=(14, 16, 24, 255), outline=(255, 255, 255, 24), width=2)
        glow_shift = int(140 * math.sin(progress * math.tau * 0.8 * scene_energy))
        glow_x = int(540 + glow_shift)
        draw.ellipse((glow_x - 240, 1220, glow_x + 240, 1690), fill=(62, 85, 140, int(40 + 28 * scene_energy)))

        x_shift = 18 * math.sin(progress * math.tau * scene_energy)
        y_shift = 8 * math.cos(progress * math.tau * (1.0 + scene_energy * 0.35))
        shake = 6.0 if any(token in actions for token in ("panic", "freeze", "explode", "wild")) else 2.2 * scene_energy
        if any(token in camera for token in ("zoom", "push")):
            x_shift += 10 * scene_energy
        if "reaction" in camera or beat == "punchline":
            shake += 2.5

        self._draw_stickman(draw, progress, intensity=scene_energy, x_shift=x_shift, y_shift=y_shift, shake=shake)

        draw.text((82, 1646), "FAST CUTS · MOTION · TWIST ENDING", fill=(160, 175, 205, 255), font=small_font)
        draw.text((820, 70), f"{current_time:04.1f}s", fill=(200, 210, 230, 255), font=small_font)

        self._draw_captions(image, draw, captions, current_time)
        return np.asarray(image.convert("RGB"))

    def render(
        self,
        title: str,
        description: str,
        scenes: Iterable[dict],
        output_name: str | None = None,
        audio_path: str | Path | None = None,
        captions: Iterable[dict] | None = None,
    ) -> dict:
        scene_list = list(scenes)
        if not scene_list:
            scene_list = [{"description": description or title, "duration_seconds": 4, "actions": []}]

        caption_list = list(captions or [])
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
            quality=9,
            macro_block_size=2,
            ffmpeg_params=["-pix_fmt", "yuv420p", "-movflags", "+faststart", "-preset", "medium"],
        )
        try:
            elapsed = 0.0
            for index, scene in enumerate(scene_list, start=1):
                scene_description = scene.get("description") or description or title
                try:
                    duration = float(scene.get("duration_seconds") or 4)
                except (TypeError, ValueError):
                    duration = 4.0
                duration = max(2.0, min(duration, 8.0))
                frame_total = max(1, int(round(duration * self.FPS)))
                for frame_index in range(frame_total):
                    progress = frame_index / max(1, frame_total - 1)
                    current_time = elapsed + (frame_index / self.FPS)
                    frame = self._scene_to_frame(
                        title,
                        scene_description,
                        scene,
                        index,
                        len(scene_list),
                        progress,
                        current_time,
                        caption_list,
                    )
                    writer.append_data(frame)
                total_frames += frame_total
                elapsed += frame_total / self.FPS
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
                "192k",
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
