from .base import Adapter, Page, clean, relative_date, require_count, require_list


class Workday(Adapter):
    total_on_first_page_only = True

    def request(self, config, offset):
        url, _ = super().request(config, offset)
        body = {"appliedFacets": {}, "limit": config.page_size, "offset": offset,
                "searchText": config.search_term or ""}
        return url, body

    def parse(self, data):
        items = require_list(data, "jobPostings")
        return Page(items, require_count(data.get("total"), "total"))

    def fields(self, item, params, captured_at):
        path = clean(item.get("externalPath"))
        # The suffix after the last "_" identifies the posting and survives title edits.
        last = path.rsplit("/", 1)[-1]
        source_id = last.rsplit("_", 1)[1] if "_" in last else path
        posted = relative_date(item.get("postedOn"), captured_at)
        return source_id, {"path": path}, {
            "title": clean(item.get("title")),
            "location": clean(item.get("locationsText")),
            "department": "",
            "posted_date": posted,
            "posted_relative": True,
        }
