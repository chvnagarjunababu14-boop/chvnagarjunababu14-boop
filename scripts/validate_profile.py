#!/usr/bin/env python3
"""Validate the generated GitHub profile README and every embedded local image."""
from __future__ import annotations

import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
import xml.etree.ElementTree as ET
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
README = ROOT / "README.md"
DATA = ROOT / "assets" / "solar-data.json"


class ReadmeParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.images: list[dict[str, str]] = []
        self.links: list[str] = []
        self.sources: list[dict[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = {key: value or "" for key, value in attrs}
        if tag.lower() == "img":
            self.images.append(values)
        elif tag.lower() == "source":
            self.sources.append(values)
        elif tag.lower() == "a" and values.get("href"):
            self.links.append(values["href"])


def fail(message: str) -> None:
    print(f"PROFILE VALIDATION FAILED: {message}", file=sys.stderr)
    raise SystemExit(1)


if not README.is_file():
    fail("README.md is missing.")
if not DATA.is_file():
    fail("assets/solar-data.json is missing.")

readme = README.read_text(encoding="utf-8")
parser = ReadmeParser()
parser.feed(readme)
parser.close()

if not parser.images:
    fail("No images were found in README.md.")
hero_path = ROOT / "assets" / "cedar-grove.webp"
motion_path = ROOT / "assets" / "cedar-grove-motion.webp"
if not hero_path.is_file() or not motion_path.is_file():
    fail("The cedar grove still or animation is missing.")
if not any(
    source.get("srcset") == "./assets/cedar-grove-motion.webp"
    and source.get("media") == "(prefers-reduced-motion: no-preference)"
    for source in parser.sources
):
    fail("The cedar grove animation must respect reduced motion.")
with Image.open(hero_path) as still, Image.open(motion_path) as motion:
    if still.is_animated or still.size != motion.size:
        fail("The forest banner and static fallback must have the same dimensions.")
    if not motion.is_animated or motion.n_frames < 20 or motion.info.get("loop") != 0:
        fail("Expected a looping forest animation.")
    first_frame = motion.convert("RGB").tobytes()
    motion.seek(motion.n_frames // 2)
    if first_frame == motion.convert("RGB").tobytes():
        fail("The forest animation has identical beginning and midpoint frames.")

if "Venkata Nagarjuna Babu Chitturi" not in readme:
    fail("The personal introduction section is missing or incomplete.")
if "StarLord" not in readme:
    fail("The StarLord brand identity is missing from the README.")
for anchor in ("about", "snapshot", "toolkit", "selected-work"):
    if f'id="{anchor}"' not in readme or f'href="#{anchor}"' not in readme:
        fail(f"Profile navigation is missing the {anchor} section anchor.")

# Optimised structure: About should appear before Selected Work.
about_pos = readme.find('id="about"')
work_pos = readme.find('id="selected-work"')
toolkit_pos = readme.find('id="toolkit"')
snapshot_pos = readme.find('id="snapshot"')
if not (0 <= about_pos < work_pos < toolkit_pos < snapshot_pos):
    fail("README section order must be About → Selected Work → Toolkit → Snapshot.")

checked: list[Path] = []
for index, image in enumerate(parser.images, start=1):
    src = image.get("src", "").strip()
    alt = image.get("alt", "").strip()

    if not src:
        fail(f"Image #{index} has no src attribute.")
    if not alt:
        fail(f"Image #{index} has no alt text.")
    if not src.startswith("./assets/"):
        fail(f"Image #{index} is not stored locally: {src}")

    target = (ROOT / src[2:]).resolve()
    if ROOT.resolve() not in target.parents:
        fail(f"Image path escapes the repository: {src}")
    if not target.is_file():
        fail(f"Referenced image does not exist: {src}")

    suffix = target.suffix.lower()
    if suffix == ".svg":
        try:
            tree = ET.parse(target)
        except ET.ParseError as exc:
            fail(f"Invalid SVG/XML in {src}: {exc}")
        if not tree.getroot().tag.endswith("svg"):
            fail(f"Referenced SVG has the wrong root element: {src}")
        # Featured cards use classic Cedar 2-column artwork (~900px).
        if src.startswith("./assets/projects/") and "featured" in alt.lower():
            root = tree.getroot()
            width = root.attrib.get("width", "")
            if width and width.isdigit() and int(width) < 800:
                fail(f"Featured project card artwork looks too narrow: {src}")
    elif suffix == ".gif":
        with target.open("rb") as stream:
            signature = stream.read(6)
        if signature not in (b"GIF87a", b"GIF89a"):
            fail(f"Invalid GIF signature: {src}")
        with Image.open(target) as animation:
            if not getattr(animation, "is_animated", False) or animation.n_frames < 20:
                fail(f"Expected an animated hero GIF with at least 20 frames: {src}")
    elif suffix not in (".png", ".jpg", ".jpeg", ".webp"):
        fail(f"Unsupported image format in README: {src}")

    checked.append(target)

try:
    data = json.loads(DATA.read_text(encoding="utf-8"))
except (json.JSONDecodeError, UnicodeDecodeError) as exc:
    fail(f"assets/solar-data.json is invalid: {exc}")

repositories = data.get("publicRepositories")
featured = data.get("featuredRepositories")
if not isinstance(repositories, list):
    fail("solar-data.json has no publicRepositories array.")
if not isinstance(featured, list) or not featured:
    fail("solar-data.json has no featuredRepositories array.")
if len(featured) > 4:
    fail("Featured work should stay curated to at most 4 projects.")

featured_urls = {item.get("url", "") for item in featured if item.get("url")}
project_images = [
    image["src"] for image in parser.images
    if image.get("src", "").startswith("./assets/projects/")
]
featured_images = [
    image for image in parser.images
    if image.get("src", "").startswith("./assets/projects/") and "featured" in image.get("alt", "").lower()
]
if len(featured_images) != len(featured):
    fail(
        f"README shows {len(featured_images)} featured project images, "
        f"but solar-data.json contains {len(featured)} featured projects."
    )
if len(project_images) < len(featured):
    fail("README is missing project artwork for the featured set.")

hrefs = set(parser.links)
missing_links = [
    item.get("url", "")
    for item in repositories
    if item.get("url") and item["url"] not in hrefs
]
if missing_links:
    fail("A public project is missing its repository link: " + ", ".join(missing_links))

missing_featured_links = sorted(url for url in featured_urls if url and url not in hrefs)
if missing_featured_links:
    fail("A featured project is missing its repository link: " + ", ".join(missing_featured_links))

count_match = re.search(
    r"(\d+)\s+featured\s*[·•]\s*(\d+)\s+public projects",
    readme,
    re.IGNORECASE,
)
if (
    not count_match
    or int(count_match.group(1)) != len(featured)
    or int(count_match.group(2)) != len(repositories)
):
    fail("The README featured/public project counts do not match solar-data.json.")

required_assets = {
    "./assets/cedar-grove.webp",
    "./assets/profile-metrics.svg",
    "./assets/tech-stack-v2.svg",
    "./assets/about-header.svg",
    "./assets/work-header.svg",
    "./assets/portfolio-footer.svg",
    "./assets/nav-about.svg",
    "./assets/nav-snapshot.svg",
    "./assets/nav-toolkit.svg",
    "./assets/nav-selected-work.svg",
}
actual_sources = {image.get("src", "") for image in parser.images}
missing_required = sorted(required_assets - actual_sources)
if missing_required:
    fail("Required profile artwork is not embedded: " + ", ".join(missing_required))

if re.search(r"koi|github-readme-stats|github-readme-activity-graph", readme, re.IGNORECASE):
    fail("A removed koi or external analytics reference remains in the README.")

print(
    "PROFILE VALIDATION PASSED: "
    f"{len(parser.images)} images checked, "
    f"{len(checked)} local assets found, "
    f"{len(featured)} featured / {len(repositories)} public project links verified."
)
