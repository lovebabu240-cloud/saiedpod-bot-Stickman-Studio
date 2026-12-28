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

    def __init__(self, output_dir: str | Path = "artifacts/videos", size: tuple[int, int] = (1080, 1920)) -> None:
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
        for paragraph in (text or "").splitlines():
            if not paragraph.strip():
                lines.append("")
            else:
                lines.extend(wrap(paragraph, width=width) or [paragraph])
        return lines

    def _scene_energy(self, scene: dict, scene_index: int, scene_total: int) -> float:
        beat = str(scene.get("beat") or "story").lower()
        camera = str(scene.get("camera") or "quick cut").lower()
        actions = " ".join(scene.get("actions") or []).lower()
        mood = str(scene.get("mood") or "").lower()

        energy = 0.70
        if beat == "hook":
            energy += 0.35
        elif beat in {"escalation", "complication"}:
            energy += 0.22
        elif beat in {"twist", "punchline"}:
            energy += 0.45

        if any(token in camera for token in ("zoom", "push")):
            energy += 0.18
        if "reaction" in camera:
            energy += 0.12
        if any(token in actions for token in ("panic", "wild", "freeze", "laugh", "point", "run", "move", "shrug")):
            energy += 0.18
        if any(token in mood for token in ("chaos", "urgent", "comedic")):
            energy += 0.08

        if scene_total > 1:
            energy += min(0.16, abs((scene_index - 1) / max(1, scene_total - 1) - 0.5) * 0.16)
        return min(1.55, energy)

    def _scene_palette(self, energy: float, beat: str) -> tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]:
        if beat == "hook":
            return (14, 18, 32), (28, 34, 52), (88, 112, 180)
        if beat in {"twist", "punchline"}:
            return (15, 15, 24), (34, 28, 44), (120, 84, 168)
        return (13, 16, 25), (24, 28, 42), (72, 96, 156)

    def _draw_background(self, image: Image.Image, draw: ImageDraw.ImageDraw, progress: float, energy: float, beat: str) -> None:
        width, height = self.size
        dark, mid, accent = self._scene_palette(energy, beat)

        draw.rectangle((0, 0, width, height), fill=dark)
        for i in range(8):
            alpha = int(42 - i * 4)
            y = int(height * 0.06 + i * 0.12 * height)
            draw.ellipse((int(width * 0.05), y - 300, int(width * 0.95), y + 320), fill=(*mid, max(10, alpha)))

        # subtle horizon glow
        glow_shift = int(math.sin(progress * math.tau) * (18 + 14 * energy))
        draw.ellipse((width // 2 - 340 + glow_shift, int(height * 0.58), width // 2 + 340 + glow_shift, int(height * 0.97)), fill=(*accent, int(32 + 34 * energy)))
        draw.rounded_rectangle((34, 26, width - 34, 206), radius=42, fill=(18, 22, 34, 238), outline=(255, 255, 255, 28), width=2)
        draw.rounded_rectangle((48, 236, 614, 1026), radius=40, fill=(18, 21, 34, 218), outline=(255, 255, 255, 18), width=2)
        draw.rounded_rectangle((48, 1038, width - 48, height - 72), radius=48, fill=(10, 12, 18, 248), outline=(255, 255, 255, 18), width=2)

    def _draw_stickman(
        self,
        draw: ImageDraw.ImageDraw,
        progress: float,
        energy: float,
        beat: str,
        x_shift: float = 0.0,
        y_shift: float = 0.0,
        shake: float = 0.0,
    ) -> None:
        width, height = self.size
        sway = math.sin(progress * math.tau)
        bob = math.sin(progress * math.tau * 2.0)
        pose = 1.0 + 0.04 * math.sin(progress * math.tau * 0.5) * energy

        center_x = int(width * 0.69 + 0.02 * sway + x_shift + shake * math.sin(progress * math.tau * 3.0))
        head_y = int(height * 0.60 + 10 * bob + y_shift + shake * math.cos(progress * math.tau * 2.0))
        head_r = int(38 * pose)
        shoulder_y = head_y + int(66 * pose)
        hip_y = head_y + int(208 * pose)
        # Keep the complete character inside the animation stage, above captions.
        ground_y = int(height * 0.785 + y_shift * 0.15)
        stroke = (246, 246, 252, 255)

        arm_swing = 16 + int(16 * energy * math.sin(progress * math.tau))
        leg_swing = 12 + int(14 * energy * math.cos(progress * math.tau))

        draw.ellipse((center_x - head_r, head_y - head_r, center_x + head_r, head_y + head_r), outline=stroke, width=max(6, int(8 * pose)))
        draw.ellipse((center_x - 8, head_y - 9, center_x - 2, head_y - 3), fill=stroke)
        draw.ellipse((center_x + 2, head_y - 9, center_x + 8, head_y - 3), fill=stroke)

        # torso
        draw.line((center_x, head_y + head_r, center_x, hip_y), fill=stroke, width=max(7, int(10 * pose)))

        # arms
        if beat == "hook":
            left_arm = (center_x - int(90 * pose), shoulder_y - 10 - arm_swing)
            right_arm = (center_x + int(100 * pose), shoulder_y + 16 + arm_swing // 2)
        elif beat in {"twist", "punchline"}:
            left_arm = (center_x - int(72 * pose), shoulder_y + 12 + arm_swing // 2)
            right_arm = (center_x + int(92 * pose), shoulder_y - 18 - arm_swing)
        else:
            left_arm = (center_x - int(96 * pose), shoulder_y + 4 + arm_swing // 2)
            right_arm = (center_x + int(96 * pose), shoulder_y + 4 - arm_swing // 2)

        draw.line((center_x, shoulder_y, *left_arm), fill=stroke, width=max(6, int(8 * pose)))
        draw.line((center_x, shoulder_y, *right_arm), fill=stroke, width=max(6, int(8 * pose)))

        # legs
        left_leg = (center_x - int(70 * pose), ground_y - 12 - leg_swing)
        right_leg = (center_x + int(72 * pose), ground_y - 12 + leg_swing)
        draw.line((center_x, hip_y, *left_leg), fill=stroke, width=max(7, int(9 * pose)))
        draw.line((center_x, hip_y, *right_leg), fill=stroke, width=max(7, int(9 * pose)))

        # motion streaks
        streak_alpha = int(120 + 75 * energy)
        draw.line((center_x - 138, shoulder_y - 6, center_x - 182, shoulder_y - 28), fill=(110, 132, 176, streak_alpha), width=4)
        draw.line((center_x + 122, shoulder_y - 10, center_x + 166, shoulder_y - 36), fill=(110, 132, 176, streak_alpha), width=4)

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

    def _draw_captions(self, draw: ImageDraw.ImageDraw, captions: list[dict], current_time: float) -> None:
        if not captions:
            return

        width, height = self.size
        current_index = self._current_caption_index(captions, current_time)
        if current_index is None:
            return

        # Show only recent context through the active word.
        start_index = max(0, current_index - 4)
        window = captions[start_index : current_index + 1]

        box_left = 58
        box_top = height - 320
        box_right = width - 58
        box_bottom = height - 82
        draw.rounded_rectangle(
            (box_left, box_top, box_right, box_bottom),
            radius=34,
            fill=(0, 0, 0, 190),
            outline=(255, 255, 255, 55),
            width=2,
        )

        label_font = self._load_font(24)
        word_font = self._load_font(48)
        draw.text((box_left + 28, box_top + 18), "LIVE CAPTIONS", font=label_font, fill=(170, 195, 255, 255))

        x = box_left + 30
        y = box_top + 82
        line_height = 62
        max_x = box_right - 30
        for token_index, token in enumerate(window, start=start_index):
            word = str(token.get("word", "")).strip()
            if not word:
                continue
            bbox = draw.textbbox((0, 0), word, font=word_font)
            word_width = bbox[2] - bbox[0]
            if x + word_width > max_x:
                x = box_left + 30
                y += line_height
            if y + 54 > box_bottom - 12:
                if token_index == current_index:
                    x = box_left + 30
                    y = box_top + 82
                else:
                    continue

            if token_index == current_index:
                draw.rounded_rectangle(
                    (x - 8, y - 5, x + word_width + 10, y + 54),
                    radius=14,
                    fill=(255, 220, 100, 235),
                )
                text_fill = (20, 22, 30, 255)
            else:
                text_fill = (245, 245, 248, 255)

            draw.text((x, y), word, font=word_font, fill=text_fill)
            x += word_width + 22

    def _draw_scene_prop(self, draw: ImageDraw.ImageDraw, beat: str) -> None:
        """Draw a beat-specific prop on the left side of the stage."""
        accent = (255, 220, 100, 255)
        draw.rounded_rectangle(
            (160, 1165, 500, 1510),
            radius=48,
            fill=(18, 23, 37, 255),
            outline=(130, 160, 230, 255),
            width=4,
        )
        if beat == "hook":
            draw.polygon([(330, 1205), (225, 1420), (435, 1420)], fill=(42, 52, 76, 255), outline=accent)
            draw.line((330, 1270, 330, 1350), fill=(255, 240, 190, 255), width=18)
            draw.ellipse((319, 1370, 341, 1392), fill=(255, 240, 190, 255))
        elif beat == "escalation":
            for x, top in ((245, 1300), (330, 1240), (415, 1185)):
                draw.line((x, 1430, x, top + 42), fill=accent, width=15)
                draw.polygon([(x - 30, top + 55), (x, top), (x + 30, top + 55)], fill=accent)
        elif beat == "complication":
            draw.ellipse((255, 1260, 405, 1410), outline=accent, width=18)
            draw.ellipse((305, 1310, 355, 1360), fill=(130, 160, 230, 255))
            for angle in range(0, 360, 45):
                radians = math.radians(angle)
                x1, y1 = 330 + int(72 * math.cos(radians)), 1335 + int(72 * math.sin(radians))
                x2, y2 = 330 + int(105 * math.cos(radians)), 1335 + int(105 * math.sin(radians))
                draw.line((x1, y1, x2, y2), fill=accent, width=14)
        elif beat == "twist":
            draw.text((265, 1175), "?", font=self._load_font(220), fill=accent)
            draw.arc((230, 1230, 430, 1430), start=210, end=35, fill=(130, 160, 230, 255), width=12)
        else:
            points = []
            for index in range(10):
                angle = -math.pi / 2 + index * math.pi / 5
                radius = 125 if index % 2 == 0 else 55
                points.append((330 + int(radius * math.cos(angle)), 1335 + int(radius * math.sin(angle))))
            draw.polygon(points, fill=accent, outline=(255, 242, 190, 255))
            draw.ellipse((310, 1315, 350, 1355), fill=(35, 40, 58, 255))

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
        energy = self._scene_energy(scene, scene_index, scene_total)
        beat = str(scene.get("beat") or "story").lower()
        camera = str(scene.get("camera") or "quick cut").lower()
        actions = " ".join(scene.get("actions") or []).lower()
        mood = str(scene.get("mood") or "").lower()

        image = Image.new("RGBA", self.size, color=(0, 0, 0, 255))
        draw = ImageDraw.Draw(image)

        self._draw_background(image, draw, progress, energy, beat)

        title_font = self._load_font(42)
        body_font = self._load_font(34)
        small_font = self._load_font(22)
        label_font = self._load_font(25)

        # Top banner: wrap the full title and keep metadata outside the badge.
        scene_title = str(scene.get("title") or f"Scene {scene_index}")
        title_lines = self._wrap_text(title, width=27)[:2]
        for line_index, line in enumerate(title_lines):
            draw.text((80, 48 + line_index * 48), line, fill=(255, 255, 255, 255), font=title_font)
        draw.text(
            (80, 156),
            f"SCENE {scene_index:02d}/{scene_total:02d} · {camera}",
            fill=(155, 190, 255, 255),
            font=small_font,
        )
        beat_label = beat.upper() if beat else "STORY"
        draw.rounded_rectangle(
            (826, 52, 1002, 132),
            radius=26,
            fill=(255, 220, 100, 52),
            outline=(255, 220, 100, 120),
            width=2,
        )
        badge_text = beat_label[:12]
        badge_bbox = draw.textbbox((0, 0), badge_text, font=label_font)
        badge_width = badge_bbox[2] - badge_bbox[0]
        badge_x = 826 + (176 - badge_width) // 2
        draw.text((badge_x, 78), badge_text, fill=(24, 29, 42, 255), font=label_font)
        draw.text((850, 158), f"{current_time:04.1f}s", fill=(200, 210, 230, 255), font=small_font)
        draw.text((80, 258), scene_title[:36], fill=(255, 220, 100, 255), font=body_font)

        y = 326
        # Visual focus is renderer metadata, not explanatory on-screen copy.
        display_description = str(description or "").split("Visual focus:", 1)[0].strip()
        for line in self._wrap_text(display_description, width=24)[:10]:
            draw.text((82, y), line, fill=(236, 238, 248, 255), font=body_font)
            y += 52

        footer = scene.get("actions") or scene.get("characters") or []
        footer_text = ", ".join(str(item) for item in footer) if footer else "Original Stickman Studio animation"
        draw.text((82, 940), footer_text[:48], fill=(160, 170, 190, 255), font=small_font)
        draw.text((82, 985), (mood[:42] if mood else "Zero-cost cinematic edit"), fill=(145, 160, 190, 255), font=small_font)

        # stage and glow
        stage_top = 1040
        draw.rounded_rectangle((54, stage_top, 1026, 1604), radius=56, fill=(12, 14, 20, 255), outline=(255, 255, 255, 18), width=2)
        actor_x = int(self.size[0] * 0.69)
        actor_ground = int(self.size[1] * 0.785)
        draw.ellipse(
            (actor_x - 118, actor_ground - 18, actor_x + 118, actor_ground + 18),
            fill=(62, 85, 140, int(28 + 20 * energy)),
        )
        self._draw_scene_prop(draw, beat)
        draw.line((90, 1568, 990, 1568), fill=(255, 255, 255, 38), width=3)

        x_shift = 18 * math.sin(progress * math.tau * energy)
        y_shift = 10 * math.cos(progress * math.tau * (1.0 + energy * 0.35))
        shake = 5.8 if any(token in actions for token in ("panic", "freeze", "explode", "wild")) else 2.0 * energy
        if any(token in camera for token in ("zoom", "push")):
            x_shift += 9 * energy
        if "reaction" in camera or beat in {"twist", "punchline"}:
            shake += 2.3

        self._draw_stickman(draw, progress, energy, beat, x_shift=x_shift, y_shift=y_shift, shake=shake)

        # progress ribbon and timestamps
        ribbon_x = 82
        ribbon_y = 1538
        draw.rounded_rectangle((ribbon_x, ribbon_y, 1000, ribbon_y + 18), radius=9, fill=(255, 255, 255, 24))
        draw.rounded_rectangle(
            (ribbon_x, ribbon_y, ribbon_x + int(918 * progress), ribbon_y + 18),
            radius=9,
            fill=(255, 220, 100, 210),
        )
        draw.text((82, 1567), "SCENE PROGRESS", fill=(160, 175, 205, 255), font=small_font)

        self._draw_captions(draw, captions, current_time)

        vignette = Image.new("RGBA", self.size, (0, 0, 0, 0))
        vignette_draw = ImageDraw.Draw(vignette)
        vignette_draw.rectangle((0, 0, self.size[0], self.size[1]), outline=(0, 0, 0, 0))
        for pad, alpha in ((0, 34), (14, 22), (28, 16)):
            vignette_draw.rounded_rectangle((pad, pad, self.size[0] - pad, self.size[1] - pad), radius=72, outline=(0, 0, 0, alpha), width=10)
        image = Image.alpha_composite(image, vignette)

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
                    if frame_index < 3:
                        progress *= 0.35
                    elif frame_index > frame_total - 4:
                        progress = 0.75 + 0.25 * progress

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
