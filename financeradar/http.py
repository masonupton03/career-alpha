"""Polite JSON HTTP client: paced, bounded retries, and it stops when refused."""

import json
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

import requests

USER_AGENT = "FinanceRadar/0.2 (university project)"
BACKOFF_BASE = 2.0
CHALLENGE_MARKERS = ("Security Check", "cf-chl", "challenge-platform", "captcha")


class FetchError(Exception):
    """The source could not be fetched."""


class AccessRefused(FetchError):
    """The server refused access. Never retried or worked around."""


class MalformedResponse(FetchError):
    pass


def utcnow():
    return datetime.now(timezone.utc)


def stamp(moment):
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def retry_after_seconds(value, now):
    if value is None:
        return None
    value = value.strip()
    if value.isdigit():
        return float(value)
    try:
        return max(0.0, (parsedate_to_datetime(value) - now).total_seconds())
    except (TypeError, ValueError):
        return None


def looks_like_challenge(response):
    if response.headers.get("cf-mitigated"):
        return True
    if "html" not in response.headers.get("content-type", "").lower():
        return False
    body = response.text[:100_000].lower()
    return any(marker.lower() in body for marker in CHALLENGE_MARKERS)


class Client:
    def __init__(self, session=None, sleep=time.sleep, clock=utcnow, monotonic=time.monotonic):
        self.session = session or requests.Session()
        self.sleep = sleep
        self.clock = clock
        self.monotonic = monotonic
        self.request_count = 0
        self._last_request = None

    def _pace(self, seconds):
        if self._last_request is not None:
            wait = seconds - (self.monotonic() - self._last_request)
            if wait > 0:
                self.sleep(wait)

    def fetch(self, source, url, body=None):
        """Return (text, parsed_json, metadata) or raise FetchError."""
        attempt = 0
        while True:
            self._pace(source.pace_seconds)
            self.request_count += 1
            wait = BACKOFF_BASE * 2 ** attempt
            try:
                response = self.session.request(
                    source.method, url, json=body, timeout=source.timeout_seconds,
                    headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            except (requests.ConnectionError, requests.Timeout) as exc:
                self._last_request = self.monotonic()
                problem = f"{type(exc).__name__} for {url}"
            except requests.RequestException as exc:
                raise FetchError(f"{type(exc).__name__} for {url}") from exc
            else:
                self._last_request = self.monotonic()
                status = response.status_code
                retry_after = retry_after_seconds(response.headers.get("retry-after"), self.clock())
                if status in (401, 403) or (status != 200 and looks_like_challenge(response)):
                    raise AccessRefused(f"HTTP {status}: access refused for {url}")
                if status == 429:
                    if retry_after is None:
                        raise AccessRefused(f"HTTP 429 without Retry-After for {url}")
                    if retry_after > source.max_retry_after:
                        raise AccessRefused(f"HTTP 429 asking to wait {retry_after:.0f}s for {url}")
                    problem, wait = f"HTTP 429 for {url}", retry_after
                elif status >= 500:
                    if retry_after is not None:
                        if retry_after > source.max_retry_after:
                            raise FetchError(f"HTTP {status} asking to wait {retry_after:.0f}s for {url}")
                        wait = max(wait, retry_after)
                    problem = f"HTTP {status} for {url}"
                elif status != 200:
                    raise FetchError(f"HTTP {status} for {url}")
                else:
                    if looks_like_challenge(response):
                        raise AccessRefused(f"security check page returned for {url}")
                    try:
                        text = response.content.decode("utf-8")
                        parsed = json.loads(text)
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        raise MalformedResponse(f"response is not valid UTF-8 JSON: {url}") from exc
                    meta = {"request": {"method": source.method, "url": url, "body": body},
                            "status": status,
                            "content_type": response.headers.get("content-type"),
                            "fetched_at": stamp(self.clock())}
                    return text, parsed, meta
            if attempt >= source.max_retries:
                raise FetchError(f"{problem} (gave up after {attempt + 1} attempts)")
            attempt += 1
            self.sleep(wait)
