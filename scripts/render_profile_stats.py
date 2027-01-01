"""Render ice-blue charts from the public GitHub snapshot."""

import json
from datetime import date
from math import pi, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from render_showcase import ART, FRAME_COUNT, write_motion


ASSETS = Path(__file__).resolve().parents[1] / "assets" / "starlord"
WIDTH = 1100
TEXT = "#f0f6f9"
MUTED = "#b1c2cc"
ICE = "#80d9f4"
LEVELS = ["#252f37", "#31505d", "#3d7b8c", "#60aabd", "#a3e6f6"]
SMALL = ImageFont.load_default(size=22)
LABEL = ImageFont.load_default(size=28)
TITLE = ImageFont.load_default(size=43)


def panel(height):
    image = Image.new("RGB", (WIDTH, height), "#0b1015")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, WIDTH - 2, height - 2), radius=22, fill="#10171d", outline="#43525e", width=2)
    return image


def write_activity(days):
    image = panel(532)
    draw = ImageDraw.Draw(image)
    counts = [day["count"] for day in days]
    dates = [date.fromisoformat(day["date"]) for day in days]
    peak = max(counts)
    draw.text((43, 27), "90-day activity", font=TITLE, fill=TEXT)
    draw.text((45, 83), f"{dates[0]:%b %d, %Y} - {dates[-1]:%b %d, %Y} (UTC)", font=SMALL, fill=MUTED)
    draw.text((1055, 38), str(sum(counts)), font=TITLE, fill=ICE, anchor="rt")
    draw.text((1055, 83), "contributions", font=SMALL, fill=MUTED, anchor="rt")

    left, right, top, bottom = 96, 1054, 139, 281
    for y, value in ((top, peak), (bottom, 0)):
        draw.line((left, y, right, y), width=2, fill="#303d48")
        if y == bottom or peak:
            draw.text((77, y - 2), str(value), font=SMALL, fill=MUTED, anchor="rm")
    points = [
        (left + index * (right - left) / (len(counts) - 1), bottom - count * (bottom - top) / max(peak, 1))
        for index, count in enumerate(counts)
    ]
    draw.polygon([*points, (right, bottom), (left, bottom)], fill="#16333e")
    draw.line(points, fill=ICE, width=4, joint="curve")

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
    image.save(ART / "activity.webp", format="WEBP", quality=93)
    frames = []
    for index in range(FRAME_COUNT):
        phase = index / FRAME_COUNT
        head = round(phase * (len(points) - 1))
        frame = image.copy()
        accent = ImageDraw.Draw(frame, "RGBA")
        opacity = round(220 * sin(pi * phase) ** 0.65)
        active = points[max(0, head - 7):head + 1]
        if len(active) > 1:
            accent.line(active, fill=(190, 243, 255, opacity), width=6, joint="curve")
        x, y = points[head]
        accent.ellipse((x - 5, y - 5, x + 5, y + 5), fill=(230, 251, 255, opacity))
        frames.append(frame)
    write_motion(ART / "activity-motion.webp", frames)


def write_languages(data):
    languages = data["languages"]
    image = panel(100 + len(languages) * 62)
    draw = ImageDraw.Draw(image)
    draw.text((46, 31), "Share of public code by bytes", fill=MUTED, font=LABEL)
    for index, language in enumerate(languages):
        share = language["bytes"] / data["languageBytes"]
        y = 93 + index * 62
        draw.text((46, y), language["name"], fill=TEXT, font=LABEL)
        draw.text((1050, y + 3), f"{share:.1%}", fill=TEXT, font=SMALL, anchor="rt")
        draw.rounded_rectangle((272, y + 9, 950, y + 25), radius=8, fill="#303b45")
        width = round((950 - 272) * share)
        if width:
            draw.rounded_rectangle((272, y + 9, 272 + width, y + 25), radius=8, fill=ICE)
    image.save(ART / "languages.webp", format="WEBP", quality=93)


if __name__ == "__main__":
    data = json.loads((ASSETS / "orbit-data.json").read_text(encoding="utf-8"))
    write_activity(data["activity"])
    write_languages(data)
