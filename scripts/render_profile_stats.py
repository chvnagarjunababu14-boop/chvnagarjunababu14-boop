"""Render ice-blue charts from the public GitHub snapshot."""

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from render_showcase import ART


ASSETS = Path(__file__).resolve().parents[1] / "assets" / "starlord"
WIDTH = 1100
TEXT = "#f0f6f9"
ICE = "#80d9f4"
LABEL = ImageFont.load_default(size=25)


def panel(height):
    image = Image.new("RGB", (WIDTH, height), "#0b1015")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((1, 1, WIDTH - 2, height - 2), radius=22, fill="#10171d", outline="#43525e", width=2)
    return image


def write_languages(data):
    languages = data["languages"]
    image = panel(31 + len(languages) * 46)
    draw = ImageDraw.Draw(image)
    for index, language in enumerate(languages):
        share = language["bytes"] / data["languageBytes"]
        y = 23 + index * 46
        draw.text((46, y), language["name"], fill=TEXT, font=LABEL)
        draw.text((1050, y), f"{share:.1%}", fill=TEXT, font=LABEL, anchor="rt")
        draw.rounded_rectangle((272, y + 7, 950, y + 20), radius=7, fill="#303b45")
        width = round((950 - 272) * share)
        if width:
            draw.rounded_rectangle((272, y + 7, 272 + width, y + 20), radius=7, fill=ICE)
    image.save(ART / "languages.webp", format="WEBP", quality=93)


if __name__ == "__main__":
    data = json.loads((ASSETS / "orbit-data.json").read_text(encoding="utf-8"))
    write_languages(data)
