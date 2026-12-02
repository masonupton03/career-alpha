from .base import Adapter, Page, clean, iso_date, join, require_list

# Some boards put every posting in a catch-all department and use `team` instead.
PLACEHOLDER_DEPARTMENTS = {"all departments"}


class Ashby(Adapter):
    def parse(self, data):
        return Page(require_list(data, "jobs"), None)

    def fields(self, item, params, captured_at):
        department = clean(item.get("department"))
        if not department or department.lower() in PLACEHOLDER_DEPARTMENTS:
            department = clean(item.get("team"))
        secondary = [s.get("location") for s in item.get("secondaryLocations") or [] if isinstance(s, dict)]
        url = clean(item.get("jobUrl")) or clean(item.get("applyUrl"))
        return item.get("id"), {"url": url}, {
            "title": clean(item.get("title")),
            "location": join([item.get("location"), *secondary]),
            "department": department,
            "posted_date": iso_date(item.get("publishedAt")),
        }
