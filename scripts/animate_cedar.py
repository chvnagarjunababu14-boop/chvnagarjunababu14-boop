"""Animate the Cedar & Stone backdrop with layered leaf fall and drifting light."""

from math import cos, pi, sin
from pathlib import Path
from random import Random

from PIL import Image, ImageChops, ImageDraw, ImageFilter


ASSETS = Path(__file__).resolve().parents[1] / "assets"
FRAME_COUNT = 48
FRAME_MS = 130
PALETTE = (
    ((169, 87, 46), (252, 175, 96)),
    ((199, 121, 44), (255, 202, 116)),
    ((134, 138, 72), (210, 197, 113)),
    ((139, 63, 42), (225, 126, 82)),
)
OUTLINES = (
    [(51, 8), (60, 26), (73, 22), (70, 36), (87, 27), (84, 45), (97, 49),
     (78, 62), (80, 73), (61, 75), (51, 84), (38, 75), (21, 73), (24, 62),
     (7, 52), (19, 44), (16, 29), (33, 37), (30, 24), (43, 26)],
    [(50, 9), (67, 18), (80, 33), (83, 47), (78, 63), (65, 77), (50, 85),
     (36, 77), (24, 63), (20, 48), (25, 32), (37, 19)],
)


def leaf_sprite(outline, colors):
    base, edge = colors
    sprite = Image.new("RGBA", (104, 104))
    draw = ImageDraw.Draw(sprite)
    draw.polygon(outline, fill=base, outline=edge, width=2)
    draw.line((50, 94, 51, 20), fill=edge, width=2)
    for x, y in ((29, 40), (69, 36), (30, 58), (72, 53), (39, 72), (64, 68)):
        draw.line((51, y + 10, x, y), fill=edge, width=1)
    draw.line((50, 96, 51, 83), fill=(88, 54, 28), width=3)
    return sprite


def moving_light(backdrop, phase):
    width, height = backdrop.size
    mask = Image.new("L", backdrop.size)
    draw = ImageDraw.Draw(mask)
    swing = round(width * 0.065 * cos(2 * pi * phase))
    draw.polygon(
        ((int(width * 0.75) + swing, 0), (int(width * 0.86) + swing, 0),
         (int(width * 0.61) + swing, height), (int(width * 0.52) + swing, height)),
        fill=round(35 + 21 * sin(pi * phase) ** 2),
    )
    for index in range(2):
        x = int(width * (0.66 + index * 0.19)) + swing
        y = int(height * (0.65 + index * 0.19))
        draw.ellipse((x - 120, y - 17, x + 120, y + 17), fill=31)
    return mask.filter(ImageFilter.GaussianBlur(24))


def render():
    with Image.open(ASSETS / "cedar-grove.webp") as source:
        backdrop = source.convert("RGB")
    width, height = backdrop.size
    lit = ImageChops.screen(backdrop, Image.new("RGB", backdrop.size, (216, 160, 91)))
    sprites = [leaf_sprite(outline, colors) for outline in OUTLINES for colors in PALETTE]
    rng = Random(327)
    layers = [
        # Count, size range, horizontal drift, opacity.
        (12, (6, 12), 30, 0.62),
        (13, (13, 25), 64, 0.88),
        (6, (28, 43), 115, 1.0),
    ]
    leaves = [
        (rng.uniform(0.55, 1.04), rng.random(), rng.uniform(*size), drift, opacity,
         rng.randrange(len(sprites)), rng.uniform(-140, 140), rng.choice((-1, 1)))
        for count, size, drift, opacity in layers for _ in range(count)
    ]
    motes = [(rng.uniform(0.53, 0.99), rng.uniform(0.05, 0.91), rng.random()) for _ in range(38)]

    frames = []
    for index in range(FRAME_COUNT):
        phase = index / FRAME_COUNT
        frame = Image.composite(lit, backdrop, moving_light(backdrop, phase)).convert("RGBA")
        specks = Image.new("RGBA", frame.size)
        draw = ImageDraw.Draw(specks)
        for position_x, position_y, offset in motes:
            progress = (phase + offset) % 1
            x = width * position_x + 32 * progress
            y = height * position_y - 23 * progress
            alpha = round(165 * sin(pi * progress) ** 2)
            draw.ellipse((x - 1.4, y - 1.4, x + 1.4, y + 1.4), fill=(255, 224, 158, alpha))
        frame = Image.alpha_composite(frame, specks)

        for position, offset, size, drift, opacity, sprite_index, angle, direction in leaves:
            progress = (phase + offset) % 1
            flutter = 2 * pi * (progress * 1.5 + offset)
            x = width * position + sin(flutter) * drift * 0.40 + drift * (progress - 0.22)
            y = -size + (height + 2 * size) * progress
            squash = 0.35 + 0.65 * abs(cos(flutter))
            sprite = sprites[sprite_index].resize((max(3, round(size * squash)), round(size)), Image.Resampling.LANCZOS)
            sprite = sprite.rotate(angle + direction * progress * 230 + 40 * sin(flutter), expand=True,
                                   resample=Image.Resampling.BICUBIC)
            fade = min(1.0, progress * 9, (1 - progress) * 9) * opacity
            sprite.putalpha(sprite.getchannel("A").point(lambda alpha: round(alpha * fade)))
            frame.alpha_composite(sprite, (round(x - sprite.width / 2), round(y - sprite.height / 2)))
        frames.append(frame.convert("RGB"))

    target = ASSETS / "cedar-grove-motion.webp"
    frames[0].save(target, format="WEBP", save_all=True, append_images=frames[1:], duration=FRAME_MS,
                   loop=0, quality=83, method=4)
    with Image.open(target) as result:
        print(f"Cedar grove: {result.width}x{result.height}, {result.n_frames} frames, {target.stat().st_size // 1024} KiB")


if __name__ == "__main__":
    render()
