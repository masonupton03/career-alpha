from .base import Adapter, Page, SchemaError, clean, epoch_date, join, require_count, require_list


class Eightfold(Adapter):
    def parse(self, data):
        if not isinstance(data, dict) or not isinstance(data.get("data"), dict):
            raise SchemaError("expected a data object")
        inner = data["data"]
        return Page(require_list(inner, "positions"), require_count(inner.get("count"), "data.count"))

    def fields(self, item, params, captured_at):
        return item.get("id"), {"path": clean(item.get("positionUrl"))}, {
            "title": clean(item.get("name")),
            "location": join(item.get("locations") or []),
            "department": clean(item.get("department")),
            "posted_date": epoch_date(item.get("postedTs")),
        }
