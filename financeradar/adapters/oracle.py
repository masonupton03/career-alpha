from urllib.parse import quote

from .base import Adapter, Page, SchemaError, clean, iso_date, join, require_count, require_list


class Oracle(Adapter):
    def keyword(self, term):
        return f",keyword={quote(term)}" if term else ""

    def parse(self, data):
        items = require_list(data, "items")
        if len(items) != 1:
            raise SchemaError("expected exactly one search result wrapper")
        total = require_count(items[0].get("TotalJobsCount"), "TotalJobsCount")
        return Page(require_list(items[0], "requisitionList"), total)

    def fields(self, item, params, captured_at):
        secondary = [s.get("Name") for s in item.get("secondaryLocations") or [] if isinstance(s, dict)]
        return item.get("Id"), {}, {
            "title": clean(item.get("Title")),
            "location": join([item.get("PrimaryLocation"), *secondary]),
            "department": clean(item.get("Department") or item.get("JobFamily") or item.get("JobFunction")),
            "posted_date": iso_date(item.get("PostedDate")),
        }
