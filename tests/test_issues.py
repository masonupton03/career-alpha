from financeradar import issues

from helpers import Response


def row(posting_id, **values):
    return {"posting_id": posting_id, "source": "acme", "employer": "Acme", "title": "Credit Analyst",
            "location": "Tulsa", "url": "https://example.com/1", "in_role": "true", "first_run": "false",
            "first_seen": "2026-01-02", "removed_date": "", **values}


def document(ok=True, date="2026-01-02"):
    return {"run_time": f"{date}T12:00:00Z", "open": 1, "sources": [{"name": "acme", "ok": ok, "count": 1}]}


def test_lists_new_and_removed_with_links():
    body, extra = issues.render(
        [row("a:1"), row("a:2", title="Old Role", first_seen="2026-01-01", removed_date="2026-01-02"),
         row("a:3", title="Baseline", first_run="true")], document())
    assert "## New postings (1)" in body and "## Removed postings (1)" in body
    assert "[Credit Analyst](https://example.com/1)" in body and "Old Role" in body
    assert "Baseline" not in body and extra == []


def test_quiet_day_and_failures():
    body, _ = issues.render([], document(ok=False), [{"source": "acme", "error": "HTTP 500"}])
    assert body.count("None.") == 2 and "HTTP 500" in body and issues.marker("2026-01-02") in body
    assert "Degraded coverage: 1 of 1 sources failed" in body


def test_third_party_text_cannot_mention_or_link():
    body, _ = issues.render([row("a:1", title="@team see #1 [x](http://evil)", url="")], document())
    assert "@team" not in body and "#1" not in body and "[x](" not in body


def test_long_reports_continue_in_comments():
    body, extra = issues.render([row(f"a:{i}", title="T" * 200) for i in range(600)], document())
    assert extra and all(len(part) <= issues.BODY_LIMIT for part in [body, *extra])
    assert sum(part.count("- **in role**") for part in [body, *extra]) == 600
    assert f"continues in {len(extra)} comment(s)" in body


class FakeGitHub:
    def __init__(self, existing=()):
        self.issues = [dict(i) for i in existing]
        self.comments = {}
        self.next_id = 100

    def ensure_label(self):
        pass

    def pages(self, path, **params):
        if path == "/issues":
            return list(self.issues)
        return list(self.comments.get(int(path.split("/")[2]), []))

    def call(self, method, path, json=None):
        parts = path.strip("/").split("/")
        if method == "POST" and path == "/issues":
            self.next_id += 1
            self.issues.append({"number": self.next_id, "state": "open", **json})
            return {"number": self.next_id}
        if method == "PATCH":
            next(i for i in self.issues if i["number"] == int(parts[1])).update(json)
        elif method == "POST":
            self.next_id += 1
            self.comments.setdefault(int(parts[1]), []).append({"id": self.next_id, **json})
        elif method == "DELETE":
            for group in self.comments.values():
                group[:] = [c for c in group if c["id"] != int(parts[2])]


def daily(number, date, state="open"):
    return {"number": number, "title": date, "state": state, "body": issues.marker(date)}


def test_creates_today_and_closes_only_previous_daily_issues():
    api = FakeGitHub([daily(1, "2026-01-01"),
                      {"number": 2, "title": "Bug report", "state": "open", "body": "x"},
                      {"number": 3, "title": "2025-12-25", "state": "open", "body": "written by a person"}])
    issues.sync(api, "2026-01-02", issues.marker("2026-01-02"), [])
    states = {i["number"]: i["state"] for i in api.issues}
    assert states == {1: "closed", 2: "open", 3: "open", 101: "open"}


def test_rerun_updates_instead_of_duplicating():
    api = FakeGitHub()
    part = issues.marker("2026-01-02", part=True)
    first = issues.sync(api, "2026-01-02", issues.marker("2026-01-02") + " v1", [part + " old"])
    api.comments[first].append({"id": 999, "body": "a human comment"})
    second = issues.sync(api, "2026-01-02", issues.marker("2026-01-02") + " v2", [part + " new"])
    assert first == second and len(api.issues) == 1 and api.issues[0]["body"].endswith("v2")
    assert [c["body"] for c in api.comments[first]] == ["a human comment", part + " new"]


def test_api_errors_are_raised():
    class Failing:
        def request(self, *args, **kwargs):
            response = Response(403)
            response.raise_for_status = lambda: (_ for _ in ()).throw(RuntimeError("403"))
            return response

    api = issues.GitHub("o/r", "t", Failing())
    try:
        api.ensure_label()
    except RuntimeError:
        return
    raise AssertionError("error was swallowed")


def test_very_large_change_lists_keep_every_link():
    rows = [row(f"a:{i}", url=f"https://example.com/{i}", location="Place; " * 3000,
                first_seen="2026-01-02" if i % 2 else "2026-01-01",
                removed_date="" if i % 2 else "2026-01-02") for i in range(2000)]
    body, extra = issues.render(rows, document())
    parts = [body, *extra]
    assert all(len(part) <= 65_536 for part in parts)
    text = "\n".join(parts)
    assert all(f"(https://example.com/{i})" in text for i in range(2000))
    assert "full list in history.csv" in text


def test_confirmed_decreases_are_noted():
    body, _ = issues.render([], document(), [{"source": "acme", "error": "", "note": "large decrease from 40 to 3"}])
    assert "## Confirmed large decreases" in body and "from 40 to 3" in body
