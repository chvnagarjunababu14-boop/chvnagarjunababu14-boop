#!/usr/bin/env python3
"""Validate the generated README and its animated and reduced-motion artwork."""

import re
from html.parser import HTMLParser
from pathlib import Path

from PIL import Image, ImageChops


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets" / "starlord"


class ProfileMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.pictures = []

    def handle_starttag(self, tag, attrs):
        if tag == "picture":
            self.pictures.append({})
        elif tag in {"img", "source"}:
            if not self.pictures or tag in self.pictures[-1]:
                raise ValueError("Each picture needs one motion source and one still image.")
            self.pictures[-1][tag] = dict(attrs)


def validate_scene(picture, name):
    still = ASSETS / f"{name}.webp"
    motion = ASSETS / f"{name}-motion.webp"
    image_tag = picture.get("img", {})
    source_tag = picture.get("source", {})
    if image_tag.get("src") != f"./assets/starlord/{still.name}" or "alt" not in image_tag:
        raise ValueError(f"{name}: missing still fallback or alt attribute.")
    if name == "hero" and not image_tag["alt"].strip():
        raise ValueError("The hero needs descriptive alt text.")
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
    if re.findall(r"^## (.+)$", readme, re.MULTILINE) != ["About", "Toolkit"]:
        raise ValueError("Expected the approved About and Toolkit sections.")
    parser = ProfileMarkup()
    parser.feed(readme)
    if len(parser.pictures) != 2:
        raise ValueError("Expected a hero and a footer picture.")
    for picture, name in zip(parser.pictures, ("hero", "footer")):
        validate_scene(picture, name)
    print("Profile validation passed: two animated scenes with matching reduced-motion fallbacks.")


if __name__ == "__main__":
    main()
