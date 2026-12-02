from datetime import datetime

from .base import Adapter, Page, clean, require_count, require_list


def us_date(value):
    try:
        return datetime.strptime(clean(value), "%m/%d/%Y").date().isoformat()
    except ValueError:
        return ""


class BankOfAmerica(Adapter):
    def parse(self, data):
        items = require_list(data, "jobsList")
        return Page(items, require_count(data.get("totalMatches"), "totalMatches"))

    def fields(self, item, params, captured_at):
        return item.get("jobRequisitionId"), {"path": clean(item.get("jcrURL"))}, {
            "title": clean(item.get("postingTitle")),
            "location": clean(item.get("location")),
            "department": clean(item.get("family") or item.get("lob")),
            "posted_date": us_date(item.get("postedDate")),
        }
