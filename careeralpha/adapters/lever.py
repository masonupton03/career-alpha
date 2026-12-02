from .base import Adapter, Page, SchemaError, clean, epoch_date, join


class Lever(Adapter):
    def parse(self, data):
        if not isinstance(data, list):
            raise SchemaError("expected a list of postings")
        return Page(data, None)

    def fields(self, item, params, captured_at):
        categories = item.get("categories") or {}
        url = clean(item.get("hostedUrl")) or clean(item.get("applyUrl"))
        return item.get("id"), {"url": url}, {
            "title": clean(item.get("text")),
            "location": join(categories.get("allLocations") or [categories.get("location")]),
            "department": clean(categories.get("department") or categories.get("team")),
            "posted_date": epoch_date(item.get("createdAt"), 1000),
        }
