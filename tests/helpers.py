"""Synthetic sources, responses and a fake network for tests."""

import dataclasses
import json
from datetime import datetime, timezone
from pathlib import Path

from financeradar.config import Config, build_source
from financeradar.http import Client

FIXTURES = Path(__file__).parent / "fixtures"

BASE = {"pace_seconds": 0, "timeout_seconds": 5, "max_retries": 2, "max_retry_after": 60,
        "max_passes": 3, "max_postings": 5000, "large_drop_ratio": 0.5, "large_drop_floor": 20,
        "empty_confirm_floor": 1, "confirm_attempts": 2, "confirm_delay_seconds": 0}


def fixture(name):
    return json.loads((FIXTURES / f"{name}.json").read_text(encoding="utf-8"))


def greenhouse(source_id="acme", **overrides):
    raw = {"id": source_id, "employer": source_id.title(), "ats": "greenhouse", "enabled": True,
           "access": "documented_api", "method": "GET", "pagination": "none",
           "endpoint": "https://api.test/{token}", "url_template": "{url}",
           "params": {"token": source_id}, **overrides}
    return build_source(raw, BASE, {})


def paged(source_id="paged", page_size=2, **overrides):
    """An Eightfold-shaped source with small pages."""
    raw = {"id": source_id, "employer": source_id.title(), "ats": "eightfold", "enabled": True,
           "access": "documented_api", "method": "GET", "pagination": "offset", "page_size": page_size,
           "endpoint": "https://api.test/{domain}?start={offset}", "url_template": "https://{host}{path}",
           "params": {"host": "jobs.test", "domain": source_id}, **overrides}
    return build_source(raw, BASE, {})


def with_changes(source, **changes):
    return dataclasses.replace(source, **changes)


def board(*jobs):
    """A Greenhouse response. Each job is an id or an (id, title) pair."""
    items = []
    for job in jobs:
        job_id, title = job if isinstance(job, tuple) else (job, f"Job {job}")
        items.append({"id": job_id, "title": title, "absolute_url": f"https://example.com/{job_id}",
                      "location": {"name": "Tulsa, OK"}, "departments": [],
                      "first_published": "2026-01-01T00:00:00Z"})
    return {"jobs": items, "meta": {"total": len(items)}}


def departments(**groups):
    """A Greenhouse department listing: departments(Finance=[1, 2], Risk=[3])."""
    return {"departments": [{"id": n, "name": name, "jobs": [{"id": i} for i in ids]}
                            for n, (name, ids) in enumerate(groups.items())]}


def page(total, *ids):
    return {"data": {"count": total, "positions": [{"id": i, "name": f"Job {i}", "positionUrl": f"/j/{i}"}
                                                   for i in ids]}}


class Response:
    def __init__(self, status=200, body=None, headers=None):
        self.status_code = status
        if isinstance(body, (dict, list)):
            self.content = json.dumps(body).encode()
            self.headers = {"content-type": "application/json", **(headers or {})}
        else:
            self.content = (body or "").encode()
            self.headers = {"content-type": "text/html", **(headers or {})}
        self.headers = {k.lower(): v for k, v in self.headers.items()}

    @property
    def text(self):
        return self.content.decode()


class Session:
    """Answers each URL from a queue; the last answer repeats."""

    def __init__(self, routes):
        self.routes = {url: list(v) if isinstance(v, list) else [v] for url, v in routes.items()}
        self.calls = []

    def request(self, method, url, **kwargs):
        self.calls.append((method, url, kwargs))
        queue = self.routes[url]
        answer = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(answer, Exception):
            raise answer
        return answer if isinstance(answer, Response) else Response(body=answer)


def clock_at(day, time="12:00:00"):
    moment = datetime.fromisoformat(f"{day}T{time}+00:00").astimezone(timezone.utc)
    return lambda: moment


def make_client(routes, day="2026-01-01", sleeps=None, session=None):
    sleeps = [] if sleeps is None else sleeps
    return Client(session or Session(routes), sleep=sleeps.append, clock=clock_at(day))


def run(data_dir, day, sources, routes, time="12:00:00", **kwargs):
    from financeradar import collect

    session = Session(routes)
    clock = clock_at(day, time)
    return collect.collect(
        Config(tuple(sources)), data_dir, clock=clock, log=lambda _: None,
        client_factory=lambda: Client(session, sleep=lambda _: None, clock=clock), **kwargs)
