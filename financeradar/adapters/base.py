"""Common adapter behaviour.

An adapter turns configuration into requests, and raw JSON into postings.
`parse` and `normalize` are used both while collecting and when rebuilding
history, so they may depend only on their arguments.
"""

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from urllib.parse import quote


class SchemaError(ValueError):
    """The response does not look like this ATS's postings."""


@dataclass
class Page:
    items: list
    total: int | None


@dataclass
class Posting:
    source_id: str
    title: str = ""
    location: str = ""
    department: str = ""
    posted_date: str = ""
    url: str = ""
    # True when posted_date was derived from a relative phrase such as "Posted Today".
    posted_relative: bool = False


def clean(value):
    """Collapse whitespace; missing values become ''."""
    if value is None:
        return ""
    return " ".join(str(value).split())


def join(values):
    seen = []
    for value in values:
        value = clean(value)
        if value and value not in seen:
            seen.append(value)
    return "; ".join(seen)


def iso_date(value):
    """UTC date of an ISO 8601 date or timestamp; '' if unreadable."""
    if not isinstance(value, str) or not value.strip():
        return ""
    text = value.strip()
    try:
        if len(text) == 10:
            return datetime.strptime(text, "%Y-%m-%d").date().isoformat()
        moment = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return ""
    if moment.tzinfo is not None:
        moment = moment.astimezone(timezone.utc)
    return moment.date().isoformat()


def epoch_date(value, divisor=1):
    if not isinstance(value, (int, float)) or isinstance(value, bool) or value <= 0:
        return ""
    try:
        return datetime.fromtimestamp(value / divisor, timezone.utc).date().isoformat()
    except (OverflowError, OSError, ValueError):
        return ""


def relative_date(text, captured_at):
    """Resolve Workday phrases against the capture time. Open-ended phrases give ''."""
    phrase = clean(text).lower()
    if phrase == "posted today":
        days = 0
    elif phrase == "posted yesterday":
        days = 1
    else:
        match = re.fullmatch(r"posted (\d+) days? ago", phrase)
        if not match:
            return ""
        days = int(match.group(1))
    captured = iso_date(captured_at)
    if not captured:
        return ""
    return (datetime.strptime(captured, "%Y-%m-%d").date() - timedelta(days=days)).isoformat()


def require_list(container, key):
    if not isinstance(container, dict) or not isinstance(container.get(key), list):
        raise SchemaError(f"expected a list under {key!r}")
    return container[key]


def require_count(value, name):
    if not isinstance(value, int) or isinstance(value, bool) or value < 0:
        raise SchemaError(f"expected a non-negative integer for {name}")
    return value


class Adapter:
    # Some APIs report the total only on the first page.
    total_on_first_page_only = False

    def supplement_url(self, config, endpoint):
        return endpoint.format(**{k: quote(str(v), safe=".-_") for k, v in config.params.items()})

    def request(self, config, offset):
        """Return (url, json_body_or_None). `config` is a Source."""
        values = {**{k: quote(str(v), safe=".-_") for k, v in config.params.items()},
                  "offset": offset, "limit": config.page_size,
                  "end": offset + (config.page_size or 0),
                  "keyword": self.keyword(config.search_term)}
        return config.endpoint.format(**values), None

    def keyword(self, term):
        return ""

    def parse(self, data):
        raise NotImplementedError

    def apply_supplements(self, postings, supplements):
        """Fill fields from secondary responses. `supplements` maps name to parsed JSON."""
        if supplements:
            raise SchemaError(f"unexpected supplementary responses: {sorted(supplements)}")

    def fields(self, item, params, captured_at):
        """Return (source_id, extra_url_fields, Posting keyword arguments)."""
        raise NotImplementedError

    def normalize(self, item, params, url_template, captured_at):
        if not isinstance(item, dict):
            raise SchemaError("posting is not an object")
        source_id, url_fields, values = self.fields(item, params, captured_at)
        source_id = clean(source_id)
        if not source_id:
            raise SchemaError("posting has no identifier")
        url = ""
        # A template field that is missing or empty means there is no URL to offer.
        needed = re.findall(r"{(\w+)}", url_template)
        available = {**params, "source_id": source_id, **url_fields}
        if all(available.get(name) for name in needed):
            url = url_template.format(**available)
        if url and not url.startswith(("https://", "http://")):
            url = ""
        return Posting(source_id=source_id, url=url, **values)
