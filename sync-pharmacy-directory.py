"""Refresh both official pharmacy feeds and verify the published day's archive."""
import json
import time
from collections import Counter
from datetime import datetime
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo


def load(path):
    request = Request("https://ondutymap.gr/api/" + path,
                      headers={"User-Agent": "OnDutyMap-directory-verification/1.0"})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def verify(date, pharmacies, directory):
    day = next((day for day in pharmacies["days"] if day["date"] == date), None)
    expected = {"attica", "piraeus"}
    if not day or not day["ok"] or {s["id"] for s in day["sources"] if s["ok"]} != expected:
        raise ValueError(f"Official pharmacy feeds incomplete for {date}")
    if directory["date"] != date:
        raise ValueError(f"Directory date changed while verifying {date}")
    counts = Counter(entry["sourceId"] for entry in day["entries"])
    archived = {row["feed"]: row["entries"] for row in directory["publications"]}
    for feed in sorted(expected):
        if archived.get(feed) != counts[feed]:
            raise ValueError(f"{date} {feed}: {counts[feed]} site records, {archived.get(feed)} archived")
        print(f"{date} {feed}: {counts[feed]} pharmacy duty records verified")


def main():
    for attempt in range(3):
        try:
            date = datetime.now(ZoneInfo("Europe/Athens")).date().isoformat()
            pharmacies = load("pharmacies?date=" + date)
            verify(date, pharmacies, load("directory-status"))
            return
        except (OSError, ValueError) as exc:
            if attempt == 2:
                raise
            print(f"Retrying directory check after {exc}", flush=True)
            time.sleep(3)


if __name__ == "__main__":
    main()
