"""Collect language byte totals from StarLord's public repositories."""

import json
import os
from collections import Counter
from pathlib import Path
from urllib.request import Request, urlopen


USERNAME = "chvnagarjunababu14-boop"
SNAPSHOT = Path(__file__).resolve().parents[1] / "assets" / "starlord" / "orbit-data.json"
API = "https://api.github.com"


def fetch(url):
    headers = {"User-Agent": "StarLord-Profile-Builder", "Accept": "application/vnd.github+json"}
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request(url, headers=headers), timeout=20) as response:
        return response.read().decode("utf-8")


def public_languages():
    totals = Counter()
    page = 1
    while True:
        repositories = json.loads(fetch(f"{API}/users/{USERNAME}/repos?type=owner&per_page=100&page={page}"))
        for repo in repositories:
            if repo["private"] or repo["fork"] or repo["archived"] or repo["name"].lower() == USERNAME:
                continue
            url = f"{API}/repos/{USERNAME}/{repo['name']}/languages"
            totals.update(json.loads(fetch(url)))
        if len(repositories) < 100:
            break
        page += 1
    return totals


def main():
    languages = public_languages()
    total = languages.total()
    if total <= 0:
        raise ValueError("GitHub did not return any language bytes")
    snapshot = {
        "languageBytes": total,
        "languages": [{"name": name, "bytes": count} for name, count in languages.most_common(5)],
    }
    SNAPSHOT.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Fetched {len(snapshot['languages'])} languages.")


if __name__ == "__main__":
    main()
