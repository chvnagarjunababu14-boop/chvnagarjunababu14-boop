"""Generate the StarLord language orbits and public activity cards."""

import json
from datetime import date
from math import cos, pi, sin
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps


ASSETS = Path(__file__).resolve().parents[1] / "assets" / "starlord"
WIDTH = 1100
TEXT = "#f3ecf6"
MUTED = "#b9a9c7"
VIOLET = "#d7a9fa"
COLORS = ["#ddb6ff", "#9ba5fa", "#b98af1", "#df97ba", "#86c9dc"]
LEVELS = ["#282235", "#513765", "#80539d", "#b179d0", "#e0b0fa"]
SMALL = ImageFont.load_default(size=22)
LABEL = ImageFont.load_default(size=28)
TITLE = ImageFont.load_default(size=43)


def panel(height):
    image = Image.new("RGB", (WIDTH, height), "#1a1522")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, WIDTH - 2, height - 2), radius=28, fill="#15101d", outline="#50375f", width=2)
    return image


def write_orbits(data):
    scene = panel(500)
    draw = ImageDraw.Draw(scene)
    draw.text((42, 25), "Language orbits", font=TITLE, fill=TEXT)
    draw.text((43, 82), "Code across public projects", font=SMALL, fill=MUTED)
    draw.line((566, 139, 566, 454), fill="#382742", width=2)
    cx, cy = 296, 303
    with Image.open(ASSETS / "orbit-avatar.webp") as original:
        avatar = ImageOps.fit(original.convert("RGB"), (94, 94))
    mask = Image.new("L", avatar.size)
    ImageDraw.Draw(mask).ellipse((0, 0, 93, 93), fill=255)

    rng = Random(72)
    for _ in range(150):
        x, y = rng.randrange(35, 553), rng.randrange(143, 472)
        draw.point((x, y), fill=rng.choice(("#5e496b", "#7c6689", "#ac89b9")))

    glows = Image.new("RGBA", scene.size)
    ImageDraw.Draw(glows).ellipse((cx - 63, cy - 63, cx + 63, cy + 63), fill=(135, 75, 168, 100))
    glow = glows.filter(ImageFilter.GaussianBlur(25))
    scene.paste(glow, (0, 0), glow)

    tracks = []
    for index, language in enumerate(data["languages"]):
        rx, ry = 74 + 38 * index, 60 + 22 * index
        tracks.append((rx, ry))
        draw.ellipse((cx - rx, cy - ry, cx + rx, cy + ry), outline="#523b62", width=2)
        color = COLORS[index]
        share = language["bytes"] / data["languageBytes"]
        y = 144 + index * 63
        draw.ellipse((604, y + 7, 620, y + 23), fill=color)
        draw.text((636, y), language["name"], font=LABEL, fill=TEXT)
        draw.text((1054, y + 3), f"{share:.1%}", font=SMALL, fill=MUTED, anchor="rt")
        draw.rounded_rectangle((637, y + 37, 1053, y + 43), radius=3, fill="#34263f")
        draw.rounded_rectangle((637, y + 37, 638 + round(415 * share), y + 43), radius=3, fill=color)

    scene.paste(avatar, (cx - 47, cy - 47), mask)
    draw.ellipse((cx - 50, cy - 50, cx + 50, cy + 50), outline=VIOLET, width=3)

    frames = []
    for frame in range(48):
        canvas = scene.copy()
        dots = ImageDraw.Draw(canvas, "RGBA")
        for index, (rx, ry) in enumerate(tracks):
            angle = 2 * pi * (frame / 48 + index * 0.29)
            for trail in range(6, 0, -1):
                previous = angle - trail * 0.045
                x, y = cx + rx * cos(previous), cy + ry * sin(previous)
                dots.ellipse((x - 3, y - 3, x + 3, y + 3), fill=(210, 167, 240, 110 - trail * 12))
            x, y = cx + rx * cos(angle), cy + ry * sin(angle)
            radius = 8 + (len(tracks) - index) * 0.7
            dots.ellipse((x - radius - 4, y - radius - 4, x + radius + 4, y + radius + 4), outline=(213, 164, 251, 100), width=2)
            dots.ellipse((x - radius, y - radius, x + radius, y + radius), fill=COLORS[index])
        frames.append(canvas)

    frames[0].save(ASSETS / "orbit.webp", format="WEBP", quality=92)
    frames[0].save(
        ASSETS / "orbit-motion.webp",
        format="WEBP",
        save_all=True,
        append_images=frames[1:],
        duration=170,
        loop=0,
        quality=85,
    )


def write_activity(days):
    image = panel(532)
    draw = ImageDraw.Draw(image)
    counts = [day["count"] for day in days]
    dates = [date.fromisoformat(day["date"]) for day in days]
    peak = max(counts)
    draw.text((43, 27), "90-day activity", font=TITLE, fill=TEXT)
    draw.text((45, 83), f"{dates[0]:%b %d, %Y} - {dates[-1]:%b %d, %Y} (UTC)", font=SMALL, fill=MUTED)
    draw.text((1055, 38), str(sum(counts)), font=TITLE, fill=VIOLET, anchor="rt")
    draw.text((1055, 83), "contributions", font=SMALL, fill=MUTED, anchor="rt")

    left, right, top, bottom = 96, 1054, 139, 281
    for y, value in ((top, peak), (bottom, 0)):
        draw.line((left, y, right, y), width=2, fill="#3a2b47")
        if y == bottom or peak:
            draw.text((77, y - 2), str(value), font=SMALL, fill=MUTED, anchor="rm")
    points = [
        (left + index * (right - left) / (len(counts) - 1), bottom - count * (bottom - top) / max(peak, 1))
        for index, count in enumerate(counts)
    ]
    draw.polygon([*points, (right, bottom), (left, bottom)], fill="#352345")
    draw.line(points, fill=VIOLET, width=4, joint="curve")

    draw.text((45, 315), "Daily contribution grid", font=LABEL, fill=TEXT)
    offset = dates[0].weekday()
    for index, count in enumerate(counts):
        column, row = divmod(index + offset, 7)
        x, y = 46 + column * 48, 362 + row * 20
        level = min(4, (count * 4 + peak - 1) // max(peak, 1)) if count else 0
        draw.rounded_rectangle((x, y, x + 42, y + 15), radius=3, fill=LEVELS[level])

    draw.text((779, 361), f"{sum(count > 0 for count in counts)} active days", font=LABEL, fill=TEXT)
    draw.text((779, 405), f"{peak} peak daily count", font=SMALL, fill=MUTED)
    for index, color in enumerate(LEVELS):
        x = 779 + index * 28
        draw.rounded_rectangle((x, 468, x + 22, 483), radius=3, fill=color)
    draw.text((933, 466), "Less to more", font=SMALL, fill=MUTED)
    image.save(ASSETS / "activity.webp", format="WEBP", quality=93)


if __name__ == "__main__":
    data = json.loads((ASSETS / "orbit-data.json").read_text(encoding="utf-8"))
    write_orbits(data)
    write_activity(data["activity"])
    print("Rendered the animated orbit and 90-day activity cards.")
