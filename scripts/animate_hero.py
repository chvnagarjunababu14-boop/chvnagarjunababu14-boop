#!/usr/bin/env python3
"""Render the StarLord banner and footer as lightweight animated WebP images."""

from math import cos, pi, sin
from pathlib import Path
from random import Random

from PIL import Image, ImageChops, ImageDraw, ImageFilter


ASSETS = Path(__file__).resolve().parents[1] / "assets" / "starlord"
FRAME_COUNT = 42
FRAME_DURATION_MS = 150
VIOLET = (166, 116, 218)

# Hero particles stay to the right of the wordmark.
rng = Random(17)
DUST = [
    (rng.uniform(0.53, 0.98), rng.uniform(0.12, 0.85), rng.random())
    for _ in range(22)
]


def render_scene(name: str, glow_center: tuple[float, float]) -> None:
    with Image.open(ASSETS / f"{name}.webp") as still:
        artwork = still.convert("RGB")
    width, height = artwork.size
    glow_mask = Image.new("L", artwork.size)
    x = width * glow_center[0]
    y = height * glow_center[1]
    rx, ry = width * 0.14, height * 0.31
    ImageDraw.Draw(glow_mask).ellipse((x - rx, y - ry, x + rx, y + ry), fill=135)
    glow_mask = glow_mask.filter(ImageFilter.GaussianBlur(height * 0.18))
    glow_color = Image.new("RGB", artwork.size, VIOLET)
    illuminated = ImageChops.screen(artwork, glow_color)

    frames = []
    for index in range(FRAME_COUNT):
        phase = index / FRAME_COUNT
        angle = 2 * pi * phase
        # The glow breathes over a full cycle while the typography stays fixed.
        mask = glow_mask
        strength = 0.055 + 0.24 * (1 - cos(angle)) / 2
        if name == "footer":
            mask = Image.new("L", artwork.size)
            mask.paste(glow_mask, (round(width * 0.08 * sin(angle)), 0))
            strength *= 2.2
        mask = mask.point(lambda value: int(value * strength))
        frame = Image.composite(illuminated, artwork, mask)

        if name == "hero":
            dust = ImageDraw.Draw(frame, "RGBA")
            for x_fraction, y_fraction, offset in DUST:
                drift = (phase + offset) % 1
                x = width * (x_fraction + 0.012 * sin(2 * pi * drift))
                y = height * (y_fraction - 0.15 * drift)
                alpha = int(105 * sin(pi * drift) ** 2)
                size = 1.8 if offset > 0.72 else 1
                dust.ellipse((x - size, y - size, x + size, y + size), fill=(224, 197, 255, alpha))

        frames.append(frame)

    target = ASSETS / f"{name}-motion.webp"
    frames[0].save(
        target,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=FRAME_DURATION_MS,
        loop=0,
        quality=84,
        method=4,
    )
    with Image.open(target) as animation:
        print(f"{target.name}: {width}x{height}, {animation.n_frames} frames, {target.stat().st_size // 1024} KiB")


if __name__ == "__main__":
    render_scene("hero", (0.73, 0.44))
    render_scene("footer", (0.82, 0.39))
