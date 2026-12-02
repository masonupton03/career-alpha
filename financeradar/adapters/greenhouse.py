from .base import Adapter, Page, clean, iso_date, join, require_count, require_list


class Greenhouse(Adapter):
    def parse(self, data):
        items = require_list(data, "jobs")
        meta = data.get("meta") or {}
        total = require_count(meta["total"], "meta.total") if "total" in meta else None
        return Page(items, total)

    def fields(self, item, params, captured_at):
        return item.get("id"), {"url": clean(item.get("absolute_url"))}, {
            "title": clean(item.get("title")),
            "location": clean((item.get("location") or {}).get("name")),
            "department": join(d.get("name") for d in item.get("departments") or []),
            "posted_date": iso_date(item.get("first_published")),
        }
