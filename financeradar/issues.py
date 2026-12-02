"""The daily GitHub Issue listing new and removed postings."""

import re

import requests

LABEL = "daily-report"
BODY_LIMIT = 60_000  # GitHub rejects bodies over 65,536 characters
LOCATION_LIMIT = 400
FOOTER_ROOM = 200
DATE_TITLE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def marker(date, part=False):
    return f"<!-- financeradar:{'part' if part else 'daily'}:{date} -->"


def escape(text):
    """Neutralise Markdown, mentions and issue references in third-party text."""
    text = re.sub(r"([\\`*_\[\]<>|~])", r"\\\1", text)
    return text.replace("@", "@​").replace("#", "#​")


def line(row):
    title = escape(row["title"] or "(untitled)")
    if row["url"]:
        url = row["url"].replace(" ", "%20").replace("(", "%28").replace(")", "%29")
        title = f"[{title}]({url})"
    location = row["location"]
    if len(location) > LOCATION_LIMIT:  # the full value stays in history.csv
        location = location[:LOCATION_LIMIT] + "… (full list in history.csv)"
    details = " · ".join(escape(v) for v in (row["employer"], location) if v)
    star = "**in role** · " if row["in_role"] == "true" else ""
    return f"- {star}{title} — {details}"


def render(rows, status, results=()):
    """Return (body, continuation_comments)."""
    date = status["run_time"][:10]
    new = [r for r in rows if r["first_seen"] == date and r["first_run"] == "false"]
    removed = [r for r in rows if r["removed_date"] == date]
    order = lambda r: (r["in_role"] != "true", r["employer"], r["title"], r["posting_id"])

    ok = sum(s["ok"] for s in status["sources"])
    lines = [
        f"Run time (UTC): {status['run_time']}",
        f"Sources succeeded: {ok} of {len(status['sources'])}",
        f"Open postings: {status['open']} · New: {len(new)} · Removed: {len(removed)}",
    ]
    failed = [s["name"] for s in status["sources"] if not s["ok"]]
    if failed:
        reasons = {r["source"]: r["error"] for r in results if r.get("error")}
        lines += ["", f"## Degraded coverage: {len(failed)} of {len(status['sources'])} sources failed",
                  "Their postings are left unchanged; new and removed lists do not cover them."]
        lines += [f"- {name}: {escape(reasons.get(name, 'no snapshot for this date'))[:300]}" for name in failed]
    notes = [r for r in results if r.get("note")]
    if notes:
        lines += ["", "## Confirmed large decreases"]
        lines += [f"- {r['source']}: {escape(r['note'])}" for r in notes]
    for heading, group in (("New postings", new), ("Removed postings", removed)):
        lines += ["", f"## {heading} ({len(group)})"]
        lines += [line(r) for r in sorted(group, key=order)] or ["None."]

    chunks, current, size = [], [marker(date)], len(marker(date))
    for text in lines:
        if size + len(text) + 1 > BODY_LIMIT - FOOTER_ROOM:
            chunks.append("\n".join(current))
            current, size = [marker(date, part=True)], len(marker(date, part=True))
        current.append(text)
        size += len(text) + 1
    chunks.append("\n".join(current))
    if len(chunks) > 1:
        chunks[0] += f"\n\n**The list continues in {len(chunks) - 1} comment(s) below.**"
    return chunks[0], chunks[1:]


class GitHub:
    def __init__(self, repository, token, session=None):
        self.base = f"https://api.github.com/repos/{repository}"
        self.session = session or requests.Session()
        self.headers = {"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                        "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "FinanceRadar"}

    def call(self, method, path, **kwargs):
        response = self.session.request(method, self.base + path, headers=self.headers, timeout=30, **kwargs)
        response.raise_for_status()
        return response.json() if response.content else None

    def pages(self, path, **params):
        page = 1
        while True:
            batch = self.call("GET", path, params={**params, "per_page": 100, "page": page})
            yield from batch
            if len(batch) < 100:
                return
            page += 1

    def ensure_label(self):
        if not any(label["name"] == LABEL for label in self.pages("/labels")):
            self.call("POST", "/labels", json={"name": LABEL, "color": "0e8a16",
                                               "description": "Automated FinanceRadar daily report"})


def is_daily_issue(issue):
    """True only for issues this tool created."""
    title = issue.get("title") or ""
    return ("pull_request" not in issue and bool(DATE_TITLE.match(title))
            and marker(title) in (issue.get("body") or ""))


def sync(api, date, body, comments):
    """Create or update the issue for `date`, then close earlier daily issues."""
    api.ensure_label()
    ours = [i for i in api.pages("/issues", labels=LABEL, state="all") if is_daily_issue(i)]
    today = sorted((i for i in ours if i["title"] == date), key=lambda i: i["number"])
    if today:
        number = today[0]["number"]
        api.call("PATCH", f"/issues/{number}", json={"body": body, "state": "open"})
        stale = [c["id"] for c in api.pages(f"/issues/{number}/comments")
                 if (c.get("body") or "").startswith(marker(date, part=True))]
        for comment_id in stale:
            api.call("DELETE", f"/issues/comments/{comment_id}")
    else:
        number = api.call("POST", "/issues", json={"title": date, "body": body, "labels": [LABEL]})["number"]
    for comment in comments:
        api.call("POST", f"/issues/{number}/comments", json={"body": comment})
    for issue in ours:
        if issue["number"] != number and issue["state"] == "open" and issue["title"] <= date:
            api.call("PATCH", f"/issues/{issue['number']}", json={"state": "closed"})
    return number
