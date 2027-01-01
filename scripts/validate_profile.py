#!/usr/bin/env python3
"""Validate the generated README and its animated and reduced-motion artwork."""

import json
import re
from datetime import date, timedelta
from html.parser import HTMLParser
from pathlib import Path

from PIL import Image, ImageChops


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "starlord"


class ProfileMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.pictures = []
        self.picture = None
        self.stills = []

    def handle_starttag(self, tag, attrs):
        if tag == "picture":
            self.picture = {}
            self.pictures.append(self.picture)
        elif tag in {"img", "source"}:
            if tag == "img" and self.picture is None:
                self.stills.append(dict(attrs))
                return
            if self.picture is None or tag in self.picture:
                raise ValueError("Each picture needs one motion source and one still image.")
            self.picture[tag] = dict(attrs)

    def handle_endtag(self, tag):
        if tag == "picture":
            self.picture = None


def validate_scene(picture, name):
    still = ASSETS / f"{name}.webp"
    motion = ASSETS / f"{name}-motion.webp"
    image_tag = picture.get("img", {})
    source_tag = picture.get("source", {})
    if image_tag.get("src") != f"./assets/starlord/{still.name}" or "alt" not in image_tag:
        raise ValueError(f"{name}: missing still fallback or alt attribute.")
    if name in {"hero", "orbit"} and not image_tag["alt"].strip():
        raise ValueError(f"{name}: descriptive alt text is required.")
    if source_tag.get("srcset") != f"./assets/starlord/{motion.name}" or (
        source_tag.get("media") != "(prefers-reduced-motion: no-preference)"
    ):
        raise ValueError(f"{name}: motion must be limited to readers who allow it.")

    with Image.open(still) as still_image, Image.open(motion) as animation:
        if still_image.is_animated or still_image.size != animation.size:
            raise ValueError(f"{name}: the still and animation must have the same dimensions.")
        if not animation.is_animated or animation.n_frames < 20 or animation.info.get("loop") != 0:
            raise ValueError(f"{name}: expected a looping animation with at least 20 frames.")
        first = animation.convert("RGB")
        animation.seek(animation.n_frames // 2)
        if ImageChops.difference(first, animation.convert("RGB")).getbbox() is None:
            raise ValueError(f"{name}: the animation frames show no visual change.")


def main():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    if re.findall(r"^## (.+)$", readme, re.MULTILINE) != ["About", "Toolkit", "GitHub activity"]:
        raise ValueError("Expected the About, Toolkit and GitHub activity sections.")
    parser = ProfileMarkup()
    parser.feed(readme)
    if len(parser.pictures) != 3:
        raise ValueError("Expected a hero, orbit artwork and footer.")
    for picture, name in zip(parser.pictures, ("hero", "orbit", "footer")):
        validate_scene(picture, name)
    if len(parser.stills) != 1 or parser.stills[0].get("src") != "./assets/starlord/activity.webp":
        raise ValueError("Expected the standalone activity chart.")
    with Image.open(ASSETS / "activity.webp") as chart:
        chart.verify()

    snapshot = json.loads((ASSETS / "orbit-data.json").read_text(encoding="utf-8"))
    activity = snapshot["activity"]
    start = date.fromisoformat(activity[0]["date"])
    expected = [(start + timedelta(days=index)).isoformat() for index in range(90)]
    if [day["date"] for day in activity] != expected or any(day["count"] < 0 for day in activity):
        raise ValueError("Expected 90 consecutive days of contribution counts.")
    total = sum(day["count"] for day in activity)
    if f"**{total} contributions**" not in readme:
        raise ValueError("The README summary differs from the chart data.")
    print("Profile validation passed: three animated scenes with still fallbacks and 90 activity days.")


if __name__ == "__main__":
    main()
