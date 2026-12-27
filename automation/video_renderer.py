"""Render lively 1080x1920 stickman Shorts with captions and a mixed soundtrack."""

from __future__ import annotations

import math
import re
import subprocess
import wave
from datetime import datetime, timezone
from pathlib import Path
from textwrap import wrap
from typing import Iterable

import imageio.v2 as imageio
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont


class VideoRenderer:
    """Procedural 2D stickman renderer designed for vertical YouTube Shorts."""

    FPS = 30
    SIZE = (1080, 1920)
    ACCENTS = (
        (255, 190, 75),
        (92, 210, 220),
        (255, 117, 145),
        (168, 145, 255),
        (130, 225, 150),
        (255, 155, 75),
    )
    HIGHLIGHT_WORDS = {
        "easy", "mistake", "problem", "wrong", "three", "blamed",
        "answer", "success", "real", "never", "instructions", "quit",
    }

    def __init__(
        self,
        output_dir: str | Path = "artifacts/videos",
        size: tuple[int, int] = SIZE,
    ) -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        # Shorts must remain portrait Full HD. Ignore legacy landscape overrides.
        self.size = self.SIZE

    def make_output_name(self, topic: str) -> str:
        slug = re.sub(r"[^a-z0-9]+", "-", topic.lower()).strip("-") or "stickman-studio"
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
        return f"{slug[:60]}-{stamp}"

    def _load_font(self, size: int, bold: bool = False) -> ImageFont.ImageFont:
        candidates = (
            ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
             "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf")
            if bold else
            ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",)
        )
        for candidate in candidates:
            try:
                return ImageFont.truetype(candidate, size=size)
            except OSError:
                continue
        try:
            return ImageFont.truetype("DejaVuSans.ttf", size=size)
        except OSError:
            return ImageFont.load_default()

    def _background(self) -> Image.Image:
        width, height = self.size
        top = np.array((13, 18, 38), dtype=np.float32)
        bottom = np.array((38, 29, 67), dtype=np.float32)
        blend = np.linspace(0.0, 1.0, height, dtype=np.float32)[:, None, None]
        rows = top[None, None, :] * (1.0 - blend) + bottom[None, None, :] * blend
        pixels = np.repeat(rows.astype(np.uint8), width, axis=1)
        return Image.fromarray(pixels, mode="RGB")

    @staticmethod
    def _action(scene: dict, index: int) -> str:
        actions = scene.get("actions") or []
        action = str(actions[0]).lower() if actions else ""
        allowed = {"walk", "think", "run", "point", "shock", "facepalm", "celebrate", "jump"}
        if action not in allowed:
            return ("walk", "think", "run", "shock", "facepalm", "celebrate")[index % 6]
        return action

    def _draw_prop(self, draw: ImageDraw.ImageDraw, caption: str, accent: tuple[int, int, int]) -> None:
        words = caption.lower()
        x, y = 130, 1030
        ink = (230, 235, 248)
        if any(word in words for word in ("clock", "time", "late")):
            draw.ellipse((x, y, x + 210, y + 210), outline=accent, width=13)
            draw.line((x + 105, y + 105, x + 105, y + 48), fill=ink, width=12)
            draw.line((x + 105, y + 105, x + 157, y + 132), fill=ink, width=12)
            draw.ellipse((x + 92, y + 92, x + 118, y + 118), fill=ink)
        elif any(word in words for word in ("book", "homework", "read", "instructions")):
            draw.rounded_rectangle((x, y + 25, x + 220, y + 175), radius=18, fill=(42, 54, 92), outline=accent, width=8)
            draw.line((x + 110, y + 30, x + 110, y + 170), fill=accent, width=7)
            for row in range(3):
                yy = y + 65 + row * 32
                draw.line((x + 25, yy, x + 90, yy), fill=ink, width=5)
                draw.line((x + 130, yy, x + 195, yy), fill=ink, width=5)
        elif any(word in words for word in ("phone", "message", "text", "screen")):
            draw.rounded_rectangle((x + 45, y - 15, x + 175, y + 220), radius=25, fill=(25, 31, 53), outline=accent, width=10)
            draw.rounded_rectangle((x + 60, y + 15, x + 160, y + 170), radius=12, fill=(72, 95, 137))
            draw.ellipse((x + 100, y + 183, x + 120, y + 203), fill=ink)
        elif any(word in words for word in ("sandwich", "food", "lunch")):
            draw.polygon(((x + 10, y + 155), (x + 110, y + 30), (x + 220, y + 155)), fill=(229, 184, 106), outline=accent)
            draw.line((x + 34, y + 136, x + 188, y + 136), fill=(90, 190, 110), width=15)
            draw.line((x + 48, y + 158, x + 174, y + 158), fill=(170, 95, 67), width=11)
        elif any(word in words for word in ("computer", "job", "work", "office")):
            draw.rounded_rectangle((x, y + 15, x + 235, y + 165), radius=14, fill=(29, 39, 67), outline=accent, width=9)
            draw.rectangle((x + 18, y + 34, x + 217, y + 145), fill=(73, 96, 145))
            draw.line((x + 115, y + 165, x + 115, y + 205), fill=ink, width=13)
            draw.line((x + 65, y + 207, x + 165, y + 207), fill=ink, width=13)
        else:
            draw.ellipse((x + 24, y + 35, x + 190, y + 201), outline=accent, width=10)
            draw.line((x + 68, y + 120, x + 105, y + 158, x + 165, y + 79), fill=ink, width=13)

    def _draw_stickman(
        self,
        draw: ImageDraw.ImageDraw,
        progress: float,
        action: str,
        scene_index: int,
    ) -> None:
        width, height = self.size
        phase = progress * math.tau
        stride = math.sin(phase) * 58
        bob = abs(math.sin(phase)) * 28
        jump = math.sin(math.pi * progress) * 145 if action in {"jump", "celebrate"} else 0
        center_x = int(width * 0.60 + math.sin(phase * 0.5) * 30)
        ground_y = 1470 - int(jump)
        head_y = 700 - int(bob * 0.35) - int(jump)
        shoulder_y = head_y + 125
        hip_y = head_y + 405
        stroke = (247, 248, 252)
        outline = (11, 15, 29)
        limb = 19

        # Consistent character model: round head, white line body, same proportions.
        draw.ellipse(
            (center_x - 78, head_y - 78, center_x + 78, head_y + 78),
            fill=(250, 250, 252),
            outline=outline,
            width=12,
        )
        draw.line((center_x, head_y + 78, center_x, shoulder_y + 2), fill=stroke, width=limb)
        draw.line((center_x, shoulder_y, center_x, hip_y), fill=stroke, width=limb)

        left_shoulder = (center_x - 8, shoulder_y + 10)
        right_shoulder = (center_x + 8, shoulder_y + 10)
        left_hip = (center_x - 4, hip_y)
        right_hip = (center_x + 4, hip_y)

        if action == "celebrate":
            left_arm = ((center_x - 95, shoulder_y - 95), (center_x - 145, shoulder_y - 185))
            right_arm = ((center_x + 95, shoulder_y - 95), (center_x + 145, shoulder_y - 185))
        elif action == "shock":
            left_arm = ((center_x - 112, shoulder_y - 10), (center_x - 150, shoulder_y - 115))
            right_arm = ((center_x + 112, shoulder_y - 10), (center_x + 150, shoulder_y - 115))
        elif action == "facepalm":
            left_arm = ((center_x - 100, shoulder_y + 78), (center_x - 70, shoulder_y + 115))
            right_arm = ((center_x + 85, shoulder_y - 25), (center_x + 35, head_y - 75))
        elif action == "point":
            left_arm = ((center_x - 105, shoulder_y + 72), (center_x - 125, shoulder_y + 145))
            right_arm = ((center_x + 105, shoulder_y - 8), (center_x + 230, shoulder_y - 42))
        elif action == "think":
            left_arm = ((center_x - 105, shoulder_y + 75), (center_x - 120, shoulder_y + 145))
            right_arm = ((center_x + 90, shoulder_y + 60), (center_x + 45, head_y + 92))
        elif action == "run":
            left_arm = ((center_x - 105, shoulder_y - 5), (center_x - 165, shoulder_y + 62))
            right_arm = ((center_x + 105, shoulder_y + 65), (center_x + 165, shoulder_y - 10))
        else:
            swing = int(stride * 0.7)
            left_arm = ((center_x - 100, shoulder_y + 75), (center_x - 142 - swing, shoulder_y + 145))
            right_arm = ((center_x + 100, shoulder_y + 75), (center_x + 142 + swing, shoulder_y + 145))

        for shoulder, (elbow_x, elbow_y), wrist in (
            (left_shoulder, left_arm[0], left_arm[1]),
            (right_shoulder, right_arm[0], right_arm[1]),
        ):
            draw.line((shoulder, (elbow_x, elbow_y), wrist), fill=stroke, width=limb, joint="curve")
            draw.ellipse((elbow_x - 10, elbow_y - 10, elbow_x + 10, elbow_y + 10), fill=stroke)

        if action in {"jump", "celebrate"}:
            left_leg = ((center_x - 78, hip_y + 120), (center_x - 140, ground_y - 10))
            right_leg = ((center_x + 78, hip_y + 120), (center_x + 145, ground_y - 10))
        elif action == "run":
            left_leg = ((center_x - 92 + stride, hip_y + 135), (center_x - 175 + stride, ground_y))
            right_leg = ((center_x + 92 - stride, hip_y + 135), (center_x + 170 - stride, ground_y))
        elif action == "facepalm":
            left_leg = ((center_x - 55, hip_y + 145), (center_x - 95, ground_y))
            right_leg = ((center_x + 55, hip_y + 145), (center_x + 95, ground_y))
        else:
            left_leg = ((center_x - 85 + stride, hip_y + 145), (center_x - 125 + stride, ground_y))
            right_leg = ((center_x + 85 - stride, hip_y + 145), (center_x + 125 - stride, ground_y))

        for hip, (knee_x, knee_y), ankle in (
            (left_hip, left_leg[0], left_leg[1]),
            (right_hip, right_leg[0], right_leg[1]),
        ):
            draw.line((hip, (knee_x, knee_y), ankle), fill=stroke, width=limb, joint="curve")
            draw.ellipse((knee_x - 10, knee_y - 10, knee_x + 10, knee_y + 10), fill=stroke)
            draw.line((ankle[0] - 8, ankle[1], ankle[0] + 50, ankle[1] + 3), fill=stroke, width=limb)

        # Expressive but consistent face.
        eye_y = head_y - 9
        draw.ellipse((center_x - 31, eye_y - 7, center_x - 15, eye_y + 10), fill=outline)
        draw.ellipse((center_x + 15, eye_y - 7, center_x + 31, eye_y + 10), fill=outline)
        if action == "shock":
            draw.ellipse((center_x - 16, head_y + 25, center_x + 16, head_y + 62), outline=outline, width=7)
        elif action == "facepalm":
            draw.arc((center_x - 28, head_y + 18, center_x + 28, head_y + 55), 190, 345, fill=outline, width=7)
        else:
            draw.arc((center_x - 34, head_y + 8, center_x + 34, head_y + 58), 10, 170, fill=outline, width=7)

    def _draw_caption(
        self,
        draw: ImageDraw.ImageDraw,
        caption: str,
        word_start: int = 0,
        word_timestamps: list[dict] | None = None,
        elapsed_seconds: float = 0.0,
    ) -> None:
        width, height = self.size
        font = self._load_font(53, bold=True)
        words = caption.strip().split()
        lines: list[list[str]] = [words[index : index + 4] for index in range(0, len(words), 4)] or [[]]
        panel_top = 1580
        draw.rounded_rectangle(
            (55, panel_top, width - 55, height - 95),
            radius=34,
            fill=(8, 12, 25),
            outline=(76, 90, 126),
            width=4,
        )
        line_height = 72
        start_y = panel_top + (height - 95 - panel_top - len(lines) * line_height) // 2
        local_word_index = 0
        for row, line_words in enumerate(lines):
            widths = [draw.textbbox((0, 0), word + " ", font=font)[2] for word in line_words]
            cursor_x = (width - sum(widths)) / 2
            y = start_y + row * line_height
            for word, word_width in zip(line_words, widths):
                absolute_word_index = word_start + local_word_index
                timing = (
                    word_timestamps[absolute_word_index]
                    if word_timestamps and absolute_word_index < len(word_timestamps)
                    else None
                )
                is_active = bool(
                    timing
                    and float(timing.get("start", 0)) <= elapsed_seconds < float(timing.get("end", 0))
                )
                key = re.sub(r"[^a-z]", "", word.lower())
                color = (
                    (255, 205, 86)
                    if is_active or (not word_timestamps and key in self.HIGHLIGHT_WORDS)
                    else (250, 250, 255)
                )
                draw.text(
                    (int(cursor_x), y),
                    word + " ",
                    fill=color,
                    font=font,
                    stroke_width=1,
                    stroke_fill=(8, 12, 25),
                )
                cursor_x += word_width
                local_word_index += 1

    def _scene_to_frame(
        self,
        background: Image.Image,
        scene: dict,
        scene_index: int,
        scene_total: int,
        progress: float,
        word_timestamps: list[dict] | None = None,
        elapsed_seconds: float = 0.0,
    ) -> np.ndarray:
        image = background.copy()
        draw = ImageDraw.Draw(image)
        width, height = self.size
        accent = self.ACCENTS[(scene_index - 1) % len(self.ACCENTS)]
        action = self._action(scene, scene_index - 1)
        caption = str(scene.get("caption") or scene.get("description") or "")

        # Scene accent, horizon, stage lights, and progress marker.
        draw.ellipse((width - 410, 370, width + 110, 890), outline=accent, width=8)
        draw.ellipse((width - 330, 450, width + 30, 810), outline=(68, 79, 119), width=4)
        draw.line((0, 1490, width, 1490), fill=(83, 91, 127), width=5)
        draw.line((0, 1498, width, 1498), fill=(42, 51, 82), width=4)
        draw.rounded_rectangle((55, 55, width - 55, 76), radius=10, fill=(46, 54, 83))
        draw.rounded_rectangle(
            (55, 55, 55 + int((width - 110) * scene_index / max(1, scene_total)), 76),
            radius=10,
            fill=accent,
        )
        badge_font = self._load_font(27, bold=True)
        draw.text((60, 105), "STICKMAN SHORTS", fill=(215, 224, 245), font=badge_font)
        draw.text((width - 230, 105), f"{scene_index:02d} / {scene_total:02d}", fill=accent, font=badge_font)

        self._draw_prop(draw, caption, accent)
        self._draw_stickman(draw, progress, action, scene_index)

        # Subtle reaction zoom and camera drift only for high-energy beats.
        if action in {"shock", "facepalm", "celebrate", "jump", "run"}:
            zoom = 1.035 + 0.025 * math.sin(progress * math.pi)
            crop_w = int(width / zoom)
            crop_h = int(height / zoom)
            pan_x = int((width - crop_w) * (0.35 + 0.3 * progress))
            pan_y = int((height - crop_h) * 0.48)
            image = image.crop((pan_x, pan_y, pan_x + crop_w, pan_y + crop_h)).resize(
                (width, height), Image.Resampling.LANCZOS
            )

        draw = ImageDraw.Draw(image)
        self._draw_caption(
            draw, caption, int(scene.get("word_start") or 0), word_timestamps, elapsed_seconds
        )
        return np.asarray(image)

    @staticmethod
    def _wav_duration(path: Path) -> float | None:
        try:
            with wave.open(str(path), "rb") as stream:
                rate = stream.getframerate()
                return stream.getnframes() / float(rate) if rate else None
        except (OSError, wave.Error):
            return None

    def _write_audio_bed(self, path: Path, duration: float, scenes: list[dict]) -> None:
        """Create a quiet original synth bed plus action-timed cartoon accents."""
        sample_rate = 24000
        sample_count = max(1, int(duration * sample_rate))
        bed = np.zeros(sample_count, dtype=np.float32)

        # Gentle major-key chord pads, changing every four seconds.
        chord_progression = (
            (130.81, 164.81, 196.00),
            (110.00, 130.81, 164.81),
            (87.31, 110.00, 130.81),
            (98.00, 123.47, 146.83),
        )
        for chord_index, start in enumerate(np.arange(0.0, duration, 4.0)):
            start_sample = int(start * sample_rate)
            count = min(4 * sample_rate, sample_count - start_sample)
            if count <= 0:
                continue
            local = np.arange(count, dtype=np.float32) / sample_rate
            fade_in = np.minimum(1.0, local / 0.35)
            fade_out = np.minimum(1.0, (count / sample_rate - local) / 0.45)
            envelope = np.maximum(0.0, fade_in * fade_out)
            for frequency in chord_progression[chord_index % len(chord_progression)]:
                bed[start_sample : start_sample + count] += (
                    0.018 * envelope * np.sin(2.0 * math.pi * frequency * local)
                )

        # Light plucked melody and soft kick pulses keep the bed playful, not intrusive.
        melody = (261.63, 329.63, 392.00, 329.63, 293.66, 349.23, 440.00, 392.00)
        beat = 60.0 / 108.0
        for beat_index, start in enumerate(np.arange(0.0, duration, beat)):
            start_sample = int(start * sample_rate)
            pluck_count = min(int(0.20 * sample_rate), sample_count - start_sample)
            if pluck_count <= 0:
                continue
            local = np.arange(pluck_count, dtype=np.float32) / sample_rate
            pluck = np.exp(-local * 13.0) * np.sin(
                2.0 * math.pi * melody[beat_index % len(melody)] * local
            )
            bed[start_sample : start_sample + pluck_count] += 0.025 * pluck

            if beat_index % 2 == 0:
                kick_count = min(int(0.12 * sample_rate), sample_count - start_sample)
                kick_t = np.arange(kick_count, dtype=np.float32) / sample_rate
                kick = np.exp(-kick_t * 27.0) * np.sin(
                    2.0 * math.pi * (92.0 - 250.0 * kick_t) * kick_t
                )
                bed[start_sample : start_sample + kick_count] += 0.045 * kick

        # Timed whoosh/pop cues on reaction beats; they are part of the same sync track.
        for index, scene in enumerate(scenes):
            action = self._action(scene, index)
            if action not in {"shock", "facepalm", "celebrate", "jump", "run"}:
                continue
            start = int((duration * index / max(1, len(scenes))) * sample_rate)
            cue_count = min(int(0.22 * sample_rate), sample_count - start)
            if cue_count <= 0:
                continue
            local = np.arange(cue_count, dtype=np.float32) / sample_rate
            cue_duration = cue_count / sample_rate
            frequency = 880.0 - 620.0 * (local / max(cue_duration, 0.001))
            envelope = np.sin(math.pi * local / max(cue_duration, 0.001)) ** 2
            cue = 0.055 * envelope * np.sin(2.0 * math.pi * frequency * local)
            bed[start : start + cue_count] += cue

        bed = np.clip(bed, -0.22, 0.22)
        pcm = (bed * 32767.0).astype("<i2")
        with wave.open(str(path), "wb") as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(sample_rate)
            stream.writeframes(pcm.tobytes())

    def render(
        self,
        title: str,
        description: str,
        scenes: Iterable[dict],
        output_name: str | None = None,
        audio_path: str | Path | None = None,
        word_timestamps: list[dict] | None = None,
    ) -> dict:
        scene_list = list(scenes)
        if not scene_list:
            raise ValueError("Cannot render a video without planned scenes.")

        video_name = output_name or self.make_output_name(title)
        video_path = self.output_dir / f"{video_name}.mp4"
        audio_file = Path(audio_path) if audio_path else None
        voice_present = bool(
            audio_file and audio_file.is_file() and audio_file.stat().st_size > 0
        )
        audio_duration = self._wav_duration(audio_file) if voice_present and audio_file else None

        planned_duration = sum(
            max(1.0, min(float(scene.get("duration_seconds") or 2), 3.0))
            for scene in scene_list
        )
        total_duration = audio_duration if audio_duration and audio_duration > 0 else planned_duration
        total_frames = max(1, round(total_duration * self.FPS))
        total_duration = total_frames / self.FPS

        silent_path = self.output_dir / f"{video_name}.silent.mp4"
        bed_path = self.output_dir / f"{video_name}.bed.wav"
        base_background = self._background()
        previous_sample: np.ndarray | None = None
        motion_differences: list[float] = []

        writer = imageio.get_writer(
            str(silent_path),
            fps=self.FPS,
            codec="libx264",
            quality=9,
            macro_block_size=2,
            ffmpeg_params=[
                "-preset", "veryfast",
                "-crf", "19",
                "-profile:v", "high",
                "-pix_fmt", "yuv420p",
                "-movflags", "+faststart",
            ],
        )
        scene_total = len(scene_list)
        scene_timing_mode = "word_boundaries"
        scene_edges = [0]
        if word_timestamps and all(
            int(scene.get("word_start", -1)) >= 0
            and int(scene.get("word_start", -1)) < len(word_timestamps)
            for scene in scene_list[1:]
        ):
            # Start each new visual beat on the exact audio timestamp of its first word.
            for index, scene in enumerate(scene_list[1:], start=1):
                word_index = int(scene.get("word_start") or 0)
                proposed = round(float(word_timestamps[word_index]["start"]) * self.FPS)
                remaining = scene_total - index
                earliest = scene_edges[-1] + 1
                latest = total_frames - remaining
                scene_edges.append(min(max(proposed, earliest), latest))
        else:
            scene_timing_mode = "even_fallback"
            scene_edges = [
                round(index * total_frames / scene_total)
                for index in range(scene_total)
            ]
        scene_edges.append(total_frames)

        try:
            for index, scene in enumerate(scene_list, start=1):
                frame_start = scene_edges[index - 1]
                frame_end = scene_edges[index]
                frame_count = max(1, frame_end - frame_start)
                for frame_index in range(frame_count):
                    progress = frame_index / max(1, frame_count - 1)
                    elapsed_seconds = (frame_start + frame_index) / self.FPS
                    frame = self._scene_to_frame(
                        base_background,
                        scene,
                        index,
                        scene_total,
                        progress,
                        word_timestamps,
                        elapsed_seconds,
                    )
                    writer.append_data(frame)

                    if frame_index % max(1, self.FPS // 2) == 0:
                        sample = np.asarray(
                            Image.fromarray(frame).resize((54, 96), Image.Resampling.BILINEAR).convert("L"),
                            dtype=np.float32,
                        )
                        if previous_sample is not None:
                            motion_differences.append(
                                float(np.mean(np.abs(sample - previous_sample)))
                            )
                        previous_sample = sample
        finally:
            writer.close()

        static_ratio = (
            sum(difference < 0.9 for difference in motion_differences) / len(motion_differences)
            if motion_differences else 1.0
        )
        mean_motion = (
            float(np.mean(motion_differences)) if motion_differences else 0.0
        )

        self._write_audio_bed(bed_path, total_duration, scene_list)
        ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
        if voice_present and audio_file:
            command = [
                ffmpeg, "-y",
                "-i", str(silent_path),
                "-i", str(audio_file),
                "-i", str(bed_path),
                "-filter_complex",
                "[1:a]loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[voice];"
                "[2:a]aresample=48000[bed];"
                "[voice][bed]amix=inputs=2:duration=longest:dropout_transition=1,"
                "alimiter=limit=0.96[mix]",
                "-map", "0:v:0",
                "-map", "[mix]",
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "192k",
                "-shortest",
                "-movflags", "+faststart",
                str(video_path),
            ]
        else:
            command = [
                ffmpeg, "-y",
                "-i", str(silent_path),
                "-i", str(bed_path),
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-c:v", "copy",
                "-c:a", "aac",
                "-b:a", "160k",
                "-shortest",
                "-movflags", "+faststart",
                str(video_path),
            ]

        try:
            subprocess.run(command, check=True, capture_output=True, text=True, timeout=600)
        finally:
            for temporary in (silent_path, bed_path):
                if temporary.exists():
                    temporary.unlink()

        return {
            "video_path": str(video_path),
            "frame_count": total_frames,
            "fps": self.FPS,
            "width": self.size[0],
            "height": self.size[1],
            "duration_seconds": round(total_duration, 2),
            "scene_count": len(scene_list),
            "word_boundary_count": len(word_timestamps or []),
            "word_level_captions": bool(word_timestamps),
            "scene_timing_mode": scene_timing_mode,
            "static_ratio": round(static_ratio, 4),
            "mean_motion": round(mean_motion, 3),
            "voice_present": voice_present,
            "audio": "voice_music_sfx_mixed" if voice_present else "music_only_no_voice",
            "status": "rendered",
        }
