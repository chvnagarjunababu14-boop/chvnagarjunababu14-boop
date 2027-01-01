"""Build the kinetic hero and the four illustrated project cards."""

import json
from math import cos, pi, sin
from pathlib import Path
from random import Random

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps


SCRIPTS = Path(__file__).resolve().parent
ART = SCRIPTS.parent / "assets" / "starlord" / "ice"
BLUE = (113, 218, 247)
FRAME_COUNT = 40
FRAME_DURATION = 150
CARD_WIDTH, CARD_HEIGHT = 800, 248
ARTWORK_Y_OFFSET = (318 - CARD_HEIGHT) // 2


def write_motion(path, frames):
    frames[0].save(
        path,
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=FRAME_DURATION,
        loop=0,
        quality=84,
        method=4,
    )
    with Image.open(path) as animation:
        print(f"{path.name}: {animation.n_frames} frames, {path.stat().st_size // 1024} KiB")


def render_hero():
    with Image.open(ART / "hero.webp") as source:
        top = round(source.height * 0.025)
        bottom = top + round(source.height * 0.75)
        hero = source.crop((0, top, source.width, bottom)).convert("RGB")
    hero.save(ART / "hero-compact.webp", quality=92, method=4)
    width, height = hero.size
    illuminated = ImageChops.screen(hero, Image.new("RGB", hero.size, BLUE))
    rng = Random(41)
    particles = [(rng.uniform(0.58, 0.96), rng.uniform(0.14, 0.92), rng.random()) for _ in range(28)]
    frames = []
    for index in range(FRAME_COUNT):
        phase = index / FRAME_COUNT
        beam = width * (0.77 + 0.075 * sin(2 * pi * phase))
        light = Image.new("L", hero.size)
        ImageDraw.Draw(light).polygon(
            [(beam, 0), (beam + 105, 0), (beam - 55, height), (beam - 145, height)],
            fill=round(66 + 30 * sin(pi * phase) ** 2),
        )
        frame = Image.composite(illuminated, hero, light.filter(ImageFilter.GaussianBlur(38)))
        details = ImageDraw.Draw(frame, "RGBA")
        for fraction_x, fraction_y, offset in particles:
            drift = (phase + offset) % 1
            x = width * (fraction_x + 0.044 * drift)
            y = height * (fraction_y - 0.18 * drift)
            opacity = round(176 * sin(pi * drift) ** 3)
            details.line((x - 3, y + 2, x + 2, y - 2), fill=(*BLUE, opacity), width=2)
        frames.append(frame)
    write_motion(ART / "hero-compact-motion.webp", frames)


def make_card(project, image):
    card = Image.new("RGB", (CARD_WIDTH, CARD_HEIGHT), "#0c1015")
    graphic = ImageOps.fit(image, (490, CARD_HEIGHT), method=Image.Resampling.LANCZOS)
    mask = Image.new("L", (490, 1))
    mask.putdata([min(255, max(0, (x - 17) * 255 // 159)) for x in range(490)])
    card.paste(graphic, (310, 0), mask.resize(graphic.size))

    draw = ImageDraw.Draw(card)
    title = ImageFont.load_default(size=51)
    summary = ImageFont.load_default(size=30)
    draw.rounded_rectangle((2, 2, CARD_WIDTH - 3, CARD_HEIGHT - 3), radius=19, outline="#52606a", width=2)
    draw.text((36, 43), project["name"], fill="#f2f8fb", font=title, stroke_width=1)
    draw.line((38, 111, 102, 111), fill=BLUE, width=3)
    draw.multiline_text((36, 131), "\n".join(project["summary"]), fill="#c9d8e1", font=summary, spacing=5)
    return card


def animate_card(slug, card):
    frames = []
    for index in range(FRAME_COUNT):
        phase = index / FRAME_COUNT
        frame = card.copy()
        draw = ImageDraw.Draw(frame, "RGBA")
        if slug == "safeher":
            for offset in (0, 0.5):
                ripple = (phase + offset) % 1
                radius = 14 + 92 * ripple
                alpha = round(196 * sin(pi * ripple) ** 1.4)
                center_y = 157 - ARTWORK_Y_OFFSET
                draw.ellipse((617 - radius, center_y - radius, 617 + radius, center_y + radius), outline=(*BLUE, alpha), width=3)
        elif slug == "knox":
            route = [(397, 76), (553, 155), (706, 241)]
            segment = int(phase * (len(route) - 1))
            t = phase * (len(route) - 1) - segment
            ax, ay = route[segment]
            bx, by = route[segment + 1]
            x, y = ax + (bx - ax) * t, ay + (by - ay) * t - ARTWORK_Y_OFFSET
            opacity = round(235 * sin(pi * phase) ** 0.65)
            draw.line((ax, ay - ARTWORK_Y_OFFSET, x, y), fill=(*BLUE, opacity // 2), width=2)
            draw.ellipse((x - 6, y - 6, x + 6, y + 6), fill=(196, 244, 255, opacity))
        elif slug == "storepoint":
            y = 179 + 63 * phase - ARTWORK_Y_OFFSET
            alpha = round(224 * sin(pi * phase) ** 1.8)
            draw.line((475, y, 642, y + 8), fill=(*BLUE, alpha), width=3)
            draw.line((490, y + 4, 624, y + 11), fill=(*BLUE, alpha // 4), width=2)
        else:
            for row in range(3):
                level = (1 + sin(2 * pi * (phase - row / 3))) / 2
                alpha = round(200 * level ** 2)
                x, y = 506 + row * 31, 207 - row * 32 - ARTWORK_Y_OFFSET
                draw.rounded_rectangle((x, y, x + 70, y + 4), radius=2, fill=(*BLUE, alpha))
        frames.append(frame)
    return frames


def render_projects():
    projects = json.loads((SCRIPTS / "showcase_projects.json").read_text(encoding="utf-8"))
    with Image.open(ART / "project-atlas.webp") as source:
        atlas = source.convert("RGB")
    width, height = atlas.size
    for index, project in enumerate(projects):
        if source := project.get("demo_art"):
            with Image.open(ART / source) as demo:
                crop = demo.convert("RGB")
        else:
            row, col = divmod(index, 2)
            crop = atlas.crop((col * width // 2, row * height // 2, (col + 1) * width // 2, (row + 1) * height // 2))
        card = make_card(project, crop)
        slug = project["slug"]
        card.save(ART / f"{slug}.webp", quality=92, method=4)
        write_motion(ART / f"{slug}-motion.webp", animate_card(slug, card))


if __name__ == "__main__":
    render_hero()
    render_projects()
