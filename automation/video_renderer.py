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
        scene: dict | None = None,
    ) -> None:
        width, height = self.size
        scene_title = str((scene or {}).get("title") or "").strip().lower()
        if scene_title == "promotion to trash":
            # In the final beat the character is inside the bin, not standing
            # beside it. Keep the mini-figure within the bin's visible bounds.
            center_x = 330
            head_y = 1352 + int(2 * math.sin(progress * math.tau))
            head_r = 18
            shoulder_y = head_y + 34
            hip_y = head_y + 78
            stroke = (246, 246, 252, 255)
            draw.ellipse(
                (center_x - head_r, head_y - head_r, center_x + head_r, head_y + head_r),
                outline=stroke,
                width=6,
            )
            draw.ellipse((center_x - 6, head_y - 5, center_x - 2, head_y - 1), fill=stroke)
            draw.ellipse((center_x + 2, head_y - 5, center_x + 6, head_y - 1), fill=stroke)
            draw.line((center_x, head_y + head_r, center_x, hip_y), fill=stroke, width=7)
            draw.line((center_x, shoulder_y, center_x - 38, shoulder_y - 22), fill=stroke, width=6)
            draw.line((center_x, shoulder_y, center_x + 38, shoulder_y - 26), fill=stroke, width=6)
            draw.line((center_x, hip_y, center_x - 24, hip_y + 22), fill=stroke, width=6)
            draw.line((center_x, hip_y, center_x + 24, hip_y + 22), fill=stroke, width=6)
            return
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

    def _draw_vacuum_robot(self, draw: ImageDraw.ImageDraw, cx: int = 330, cy: int = 1390) -> None:
        """Draw a clearly recognizable compact robot vacuum."""
        body = (52, 70, 100, 255)
        edge = (155, 185, 235, 255)
        draw.ellipse((cx - 118, cy - 62, cx + 118, cy + 62), fill=body, outline=edge, width=8)
        draw.ellipse((cx - 82, cy - 40, cx + 82, cy + 40), fill=(25, 34, 52, 255), outline=(90, 120, 170, 255), width=4)
        draw.rounded_rectangle((cx - 35, cy - 20, cx + 35, cy + 20), radius=12, fill=(95, 175, 220, 255))
        draw.ellipse((cx - 17, cy - 12, cx - 4, cy + 1), fill=(230, 245, 255, 255))
        draw.ellipse((cx + 4, cy - 12, cx + 17, cy + 1), fill=(230, 245, 255, 255))
        draw.ellipse((cx - 88, cy - 69, cx - 34, cy - 15), fill=(40, 52, 75, 255), outline=edge, width=4)
        draw.ellipse((cx + 34, cy - 69, cx + 88, cy - 15), fill=(40, 52, 75, 255), outline=edge, width=4)
        draw.line((cx - 95, cy + 44, cx - 120, cy + 70), fill=(255, 220, 100, 255), width=7)
        draw.line((cx + 95, cy + 44, cx + 120, cy + 70), fill=(255, 220, 100, 255), width=7)

    def _draw_scene_prop(self, draw: ImageDraw.ImageDraw, scene: dict) -> None:
        """Render the actual story object/action, not only a generic beat icon."""
        accent = (255, 220, 100, 255)
        text = " ".join(
            str(scene.get(key) or "")
            for key in ("title", "description", "visual_focus", "narration")
        ).lower()
        scene_title = str(scene.get("title") or "").lower()
        robot_story = any(token in text for token in ("robot", "vacuum", "clutter", "recyclable", "owner"))
        printer_story = any(token in text for token in ("printer", "print", "paper", "invoice"))
        phone_story = any(token in text for token in ("phone", "notification", "screen time", "log off"))
        clone_story = any(token in text for token in ("clone", "duplicate", "manager created"))
        eraser_story = any(token in text for token in ("eraser", "erase", "shadow", "drawing"))
        fridge_story = any(token in text for token in ("fridge", "refrigerator", "cake", "lettuce"))
        drone_story = any(token in text for token in ("drone", "delivery", "package", "pizza"))
        electric_story = any(token in text for token in ("electric car", "battery", "inverter", "motor", "braking"))

        draw.rounded_rectangle(
            (160, 1165, 500, 1510),
            radius=48,
            fill=(18, 23, 37, 255),
            outline=(130, 160, 230, 255),
            width=4,
        )

        if robot_story:
            red = (255, 76, 92, 255)
            if "marked for cleaning" in scene_title:
                self._draw_vacuum_robot(draw, 320, 1390)
                draw.line((380, 1334, 450, 1230), fill=red, width=8)
                draw.ellipse((420, 1200, 476, 1256), outline=red, width=7)
                draw.line((432, 1212, 464, 1244), fill=red, width=8)
                draw.line((464, 1212, 432, 1244), fill=red, width=8)
                draw.arc((205, 1200, 435, 1430), start=205, end=330, fill=(105, 190, 245, 255), width=6)
                draw.text((215, 1190), "SCAN", font=self._load_font(25), fill=(170, 210, 245, 255))
            elif "wrong target" in scene_title:
                draw.rounded_rectangle((215, 1260, 440, 1322), radius=12, fill=(160, 120, 82, 255), outline=accent, width=4)
                draw.line((215, 1290, 440, 1290), fill=(225, 190, 135, 255), width=4)
                # Dirt pile remains untouched beside the robot.
                for x, y, radius in ((235, 1404, 10), (260, 1388, 13), (284, 1407, 8), (250, 1422, 7)):
                    draw.ellipse((x-radius, y-radius, x+radius, y+radius), fill=(180, 175, 160, 255))
                self._draw_vacuum_robot(draw, 380, 1415)
                draw.arc((255, 1320, 445, 1490), start=190, end=310, fill=(255, 220, 100, 255), width=7)
            elif "hiding place" in scene_title:
                draw.polygon([(220, 1215), (435, 1215), (435, 1360), (220, 1360)], fill=(170, 55, 62, 255), outline=(255, 210, 185, 255))
                draw.text((245, 1262), "KEEP OUT", font=self._load_font(32), fill=(255, 255, 255, 255))
                draw.line((235, 1230, 420, 1344), fill=(255, 225, 190, 255), width=7)
                self._draw_vacuum_robot(draw, 335, 1450)
            elif "diagnosis" in scene_title:
                draw.rounded_rectangle((205, 1200, 455, 1370), radius=25, fill=(30, 45, 68, 255), outline=(110, 190, 240, 255), width=6)
                draw.text((230, 1230), "DIRT DETECTED", font=self._load_font(24), fill=(160, 205, 245, 255))
                draw.text((230, 1290), "OWNER", font=self._load_font(48), fill=red)
                self._draw_vacuum_robot(draw, 330, 1445)
                draw.line((385, 1410, 445, 1350), fill=(110, 190, 240, 255), width=9)
            else:
                # Punchline: the robot has put its owner in the trash.
                draw.rounded_rectangle((215, 1260, 445, 1460), radius=18, fill=(43, 60, 78, 255), outline=(160, 190, 220, 255), width=6)
                draw.polygon([(195, 1250), (465, 1250), (445, 1280), (215, 1280)], fill=(95, 120, 145, 255), outline=(190, 210, 230, 255))
                draw.text((238, 1320), "RECYCLABLE", font=self._load_font(26), fill=(120, 225, 160, 255))
                draw.arc((290, 1355, 370, 1435), start=20, end=310, fill=(120, 225, 160, 255), width=8)
                self._draw_vacuum_robot(draw, 330, 1480)
            return

        if printer_story:
            draw.rounded_rectangle((210, 1320, 450, 1450), radius=25, fill=(73, 87, 110, 255), outline=(175, 195, 225, 255), width=6)
            draw.rectangle((245, 1220, 420, 1350), fill=(245, 245, 238, 255), outline=(90, 110, 145, 255), width=4)
            for y in (1250, 1280, 1310):
                draw.line((270, y, 390, y), fill=(75, 85, 105, 255), width=5)
            draw.ellipse((390, 1390, 415, 1415), fill=(255, 100, 100, 255))
            return

        if phone_story:
            draw.rounded_rectangle((255, 1195, 405, 1470), radius=28, fill=(12, 17, 28, 255), outline=(140, 175, 230, 255), width=7)
            draw.rounded_rectangle((273, 1230, 387, 1415), radius=12, fill=(44, 83, 135, 255))
            for y, label in ((1260, "PING"), (1320, "ALERT"), (1380, "19 HRS")):
                draw.rounded_rectangle((282, y, 378, y+38), radius=10, fill=(245, 245, 250, 255))
                draw.text((294, y+8), label, font=self._load_font(18), fill=(24, 35, 55, 255))
            return

        if clone_story:
            for cx in (260, 390):
                draw.ellipse((cx-48, 1210, cx+48, 1306), fill=(235, 235, 240, 255), outline=(125, 165, 220, 255), width=5)
                draw.line((cx, 1306, cx, 1435), fill=(235, 235, 240, 255), width=10)
                draw.line((cx, 1340, cx-45, 1385), fill=(235, 235, 240, 255), width=8)
                draw.line((cx, 1340, cx+45, 1385), fill=(235, 235, 240, 255), width=8)
            draw.text((235, 1450), "CLONE × 2", font=self._load_font(24), fill=accent)
            return

        if eraser_story:
            draw.rounded_rectangle((225, 1270, 440, 1390), radius=22, fill=(238, 130, 165, 255), outline=(255, 215, 225, 255), width=5)
            draw.line((250, 1300, 410, 1300), fill=(255, 205, 220, 255), width=7)
            draw.line((280, 1410, 390, 1410), fill=(140, 160, 195, 255), width=6)
            draw.line((325, 1395, 325, 1440), fill=(140, 160, 195, 255), width=6)
            draw.text((235, 1195), "ERASE", font=self._load_font(30), fill=accent)
            return

        if fridge_story:
            draw.rounded_rectangle((245, 1195, 415, 1470), radius=22, fill=(150, 185, 215, 255), outline=(220, 235, 250, 255), width=6)
            draw.line((245, 1332, 415, 1332), fill=(70, 100, 130, 255), width=5)
            draw.line((380, 1250, 380, 1300), fill=(45, 65, 85, 255), width=8)
            draw.line((380, 1360, 380, 1420), fill=(45, 65, 85, 255), width=8)
            draw.text((272, 1440), "LOCKED", font=self._load_font(22), fill=(150, 45, 55, 255))
            return

        if drone_story:
            draw.line((245, 1275, 405, 1275), fill=(170, 190, 220, 255), width=12)
            draw.line((325, 1210, 325, 1340), fill=(170, 190, 220, 255), width=12)
            for cx, cy in ((245, 1210), (405, 1210), (245, 1340), (405, 1340)):
                draw.ellipse((cx-34, cy-10, cx+34, cy+10), outline=(170, 190, 220, 255), width=5)
            draw.rounded_rectangle((285, 1370, 365, 1460), radius=12, fill=(180, 125, 70, 255), outline=accent, width=4)
            draw.text((300, 1400), "SHIP", font=self._load_font(20), fill=(30, 35, 40, 255))
            return

        if electric_story:
            draw.rounded_rectangle((215, 1250, 445, 1435), radius=24, fill=(35, 75, 100, 255), outline=(105, 200, 225, 255), width=5)
            for i in range(4):
                left = 245 + i * 45
                draw.rounded_rectangle((left, 1300, left+28, 1395), radius=7, fill=(100, 225, 155, 255))
            draw.line((250, 1460, 410, 1460), fill=(105, 200, 225, 255), width=7)
            draw.polygon([(400, 1445), (430, 1460), (400, 1475)], fill=(105, 200, 225, 255))
            return

        # Fallback for topics that do not have a dedicated visual kit yet.
        beat = str(scene.get("beat") or "story").lower()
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
        if scene_title.lower() != "promotion to trash":
            draw.ellipse(
                (actor_x - 118, actor_ground - 18, actor_x + 118, actor_ground + 18),
                fill=(62, 85, 140, int(28 + 20 * energy)),
            )
        self._draw_scene_prop(draw, scene)
        draw.line((90, 1568, 990, 1568), fill=(255, 255, 255, 38), width=3)

        x_shift = 18 * math.sin(progress * math.tau * energy)
        y_shift = 10 * math.cos(progress * math.tau * (1.0 + energy * 0.35))
        shake = 5.8 if any(token in actions for token in ("panic", "freeze", "explode", "wild")) else 2.0 * energy
        if any(token in camera for token in ("zoom", "push")):
            x_shift += 9 * energy
        if "reaction" in camera or beat in {"twist", "punchline"}:
            shake += 2.3

        self._draw_stickman(
            draw,
            progress,
            energy,
            beat,
            x_shift=x_shift,
            y_shift=y_shift,
            shake=shake,
            scene=scene,
        )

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
