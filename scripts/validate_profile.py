#!/usr/bin/env python3
"""Validate the generated StarLord README, public project links and inline assets."""

import json
import re
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree as ET


ROOT = Path(__file__).resolve().parents[1]
SVG = "{http://www.w3.org/2000/svg}"


class ReadmeMarkup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = []
        self.sources = []

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            self.images.append(dict(attrs))
        elif tag == "source":
            self.sources.append(dict(attrs))


def local_svg(url):
    if not url.startswith("./assets/"):
        raise ValueError(f"An image is not stored locally: {url}")
    path = (ROOT / url[2:]).resolve()
    if ROOT / "assets" not in path.parents:
        raise ValueError(f"Image escaped the assets folder: {url}")
    root = ET.parse(path).getroot()
    if root.tag != SVG + "svg":
        raise ValueError(f"Invalid SVG image: {url}")
    return root


def main():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    snapshot = json.loads((ROOT / "assets" / "solar-data.json").read_text(encoding="utf-8"))
    headings = re.findall(r"^## (.+)$", readme, re.MULTILINE)
    if headings != ["What I do", "Tech stack", "Projects", "Focus areas", "GitHub snapshot"]:
        raise ValueError("Unexpected profile sections or order.")
    if "# Hi, I’m StarLord" not in readme:
        raise ValueError("Missing the StarLord profile heading.")

    markup = ReadmeMarkup()
    markup.feed(readme)
    images = {image["src"]: image for image in markup.images}
    if markup.sources or any(not url.startswith("./assets/stack/") for url in images):
        raise ValueError("The text-first README should only display the tech badges.")
    badges = {image["alt"] for url, image in images.items() if url.startswith("./assets/stack/")}
    expected_badges = {"Kotlin", "Jetpack Compose", "Rust", "Tauri", "TypeScript", "React", "Python", "PostgreSQL"}
    if badges != expected_badges:
        raise ValueError("The tech badges are incomplete.")
    icon_paths = json.loads((ROOT / "scripts" / "stack-icons.json").read_text(encoding="utf-8"))["paths"]
    for url in images:
        icon = local_svg(url).find(SVG + "path")
        if icon is None or icon.get("d") != icon_paths.get(Path(url).stem):
            raise ValueError(f"Missing the technology logo in {url}")
    for repo in snapshot["publicRepositories"]:
        if f']({repo["url"]})' not in readme:
            raise ValueError(f'Missing public repository link: {repo["name"]}')
    project_count = len(snapshot["publicRepositories"])
    if f"**{project_count}** public projects" not in readme:
        raise ValueError("The README snapshot does not match the repository data.")
    print(f"Profile validation passed: {len(badges)} badges and {project_count} project links.")


if __name__ == "__main__":
    main()
