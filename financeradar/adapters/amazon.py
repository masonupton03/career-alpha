import re
from urllib.parse import quote_plus

from .base import Adapter, Page, clean, iso_date, require_count, require_list

# Spelled out so parsing does not depend on the machine's locale.
MONTHS = {name: number for number, name in enumerate(
    ("january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"), start=1)}


def long_date(value):
    match = re.fullmatch(r"([A-Za-z]+) (\d{1,2}), (\d{4})", clean(value))
    if not match or match[1].lower() not in MONTHS:
        return ""
    return iso_date(f"{match[3]}-{MONTHS[match[1].lower()]:02d}-{int(match[2]):02d}")


class Amazon(Adapter):
    def keyword(self, term):
        return f"&base_query={quote_plus(term)}" if term else ""

    def parse(self, data):
        return Page(require_list(data, "jobs"), require_count(data.get("hits"), "hits"))

    def fields(self, item, params, captured_at):
        return item.get("id_icims") or item.get("id"), {"path": clean(item.get("job_path"))}, {
            "title": clean(item.get("title")),
            "location": clean(item.get("normalized_location") or item.get("location")),
            "department": clean(item.get("job_category")),
            "posted_date": long_date(item.get("posted_date")),
        }
