"""Collect language totals and daily activity from StarLord's public profile."""

import json
import os
import re
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import Request, urlopen


USERNAME = "chvnagarjunababu14-boop"
SNAPSHOT = Path(__file__).resolve().parents[1] / "assets" / "starlord" / "orbit-data.json"
API = "https://api.github.com"


def fetch(url, *, api=False):
    headers = {"User-Agent": "StarLord-Profile-Builder"}
    if api:
        headers["Accept"] = "application/vnd.github+json"
        if token := os.environ.get("GITHUB_TOKEN"):
            headers["Authorization"] = f"Bearer {token}"
    with urlopen(Request(url, headers=headers), timeout=20) as response:
        return response.read().decode("utf-8")


def public_languages():
    totals = Counter()
    page = 1
    while True:
        repositories = json.loads(fetch(f"{API}/users/{USERNAME}/repos?type=owner&per_page=100&page={page}", api=True))
        for repo in repositories:
            if repo["private"] or repo["fork"] or repo["archived"] or repo["name"].lower() == USERNAME:
                continue
            url = f"{API}/repos/{USERNAME}/{repo['name']}/languages"
            totals.update(json.loads(fetch(url, api=True)))
        if len(repositories) < 100:
            break
        page += 1
    return totals


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells = {}
        self.labels = {}
        self.active_label = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "td" and "data-date" in attrs and "ContributionCalendar-day" in attrs.get("class", "").split():
            self.cells[attrs["data-date"]] = attrs["id"]
        if tag == "tool-tip" and "for" in attrs:
            self.active_label = attrs["for"]

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.active_label = None

    def handle_data(self, data):
        if self.active_label:
            self.labels[self.active_label] = self.labels.get(self.active_label, "") + data

    def count(self, day):
        try:
            text = self.labels[self.cells[day.isoformat()]]
        except KeyError as error:
            raise ValueError(f"GitHub's public calendar did not supply {day}") from error
        text = text.strip()
        if text.startswith("No contributions"):
            return 0
        match = re.match(r"([\d,]+) contributions?\b", text)
        if not match:
            raise ValueError(f"Could not read GitHub's contribution count for {day}")
        return int(match[1].replace(",", ""))


def public_activity():
    end = datetime.now(timezone.utc).date() - timedelta(days=1)
    start = end - timedelta(days=89)
    calendars = {}
    for year in range(start.year, end.year + 1):
        lower = max(start, date(year, 1, 1))
        upper = min(end, date(year, 12, 31))
        calendar = Calendar()
        calendar.feed(fetch(f"https://github.com/users/{USERNAME}/contributions?from={lower}&to={upper}"))
        calendars[year] = calendar

    days = [start + timedelta(days=offset) for offset in range(90)]
    return [{"date": day.isoformat(), "count": calendars[day.year].count(day)} for day in days]


def main():
    languages = public_languages()
    total = languages.total()
    if total <= 0:
        raise ValueError("GitHub did not return any language bytes")
    snapshot = {
        "languageBytes": total,
        "languages": [{"name": name, "bytes": count} for name, count in languages.most_common(5)],
        "activity": public_activity(),
    }
    SNAPSHOT.write_text(json.dumps(snapshot, indent=2) + "\n", encoding="utf-8", newline="\n")
    print(f"Fetched {len(snapshot['languages'])} languages and {len(snapshot['activity'])} contribution days.")


if __name__ == "__main__":
    main()
