"""Open a small sample of application links from data/history.csv.

    python scripts/check_links.py --out docs/link_check.json

A link is "confirmed" when the page returns 200 and its HTML contains the job
title. "reachable" means 200 without the title, typically because the page is
drawn by JavaScript, so it still needs a manual check. Hosts whose robots.txt
disallows the path are not requested.
"""

import argparse
import html
import json
import sys
import time
import urllib.robotparser
from pathlib import Path
from urllib.parse import urlsplit

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from financeradar.history import load_csv  # noqa: E402
from financeradar.http import USER_AGENT  # noqa: E402

DELAY = 2.0


def allowed(session, url, cache):
    parts = urlsplit(url)
    if parts.netloc not in cache:
        parser = urllib.robotparser.RobotFileParser()
        try:
            response = session.get(f"{parts.scheme}://{parts.netloc}/robots.txt", timeout=20)
            parser.parse(response.text.splitlines() if response.ok else [])
        except requests.RequestException:
            return False
        cache[parts.netloc] = parser
        time.sleep(DELAY)
    return cache[parts.netloc].can_fetch(USER_AGENT, url)


def check(session, row, cache):
    result = {"source": row["source"], "posting_id": row["posting_id"], "title": row["title"], "url": row["url"]}
    if not allowed(session, row["url"], cache):
        return {**result, "result": "not checked (robots.txt)"}
    try:
        response = session.get(row["url"], timeout=30)
    except requests.RequestException as exc:
        return {**result, "result": f"error: {type(exc).__name__}"}
    finally:
        time.sleep(DELAY)
    result.update(status=response.status_code, final_url=response.url)
    if response.status_code != 200:
        return {**result, "result": f"HTTP {response.status_code}"}
    body = " ".join(html.unescape(response.text).split())
    return {**result, "result": "confirmed" if row["title"] in body else "reachable"}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--per-source", type=int, default=2)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = [r for r in load_csv(Path(__file__).resolve().parents[1] / "data/history.csv")
            if r["status"] == "open" and r["url"]]
    rows.sort(key=lambda r: (r["in_role"] != "true", r["posting_id"]))
    sample, taken = [], {}
    for row in rows:
        if taken.get(row["source"], 0) < args.per_source:
            sample.append(row)
            taken[row["source"]] = taken.get(row["source"], 0) + 1
    session = requests.Session()
    session.headers["User-Agent"] = USER_AGENT
    cache, results = {}, []
    for row in sorted(sample, key=lambda r: r["posting_id"]):
        results.append(check(session, row, cache))
        print(f"{results[-1]['result']:26} {row['source']:16} {row['url']}", flush=True)
    args.out.write_text(json.dumps(results, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
