"""Greenhouse Job Board API, without job descriptions.

`/jobs` (no `content=true`) lists every posting with its identifier, title,
location, link and publication date. `/departments` supplies department names.
"""

from .base import Adapter, Page, SchemaError, clean, iso_date, join, require_count, require_list


class Greenhouse(Adapter):
    def parse(self, data):
        items = require_list(data, "jobs")
        meta = data.get("meta") or {}
        total = require_count(meta["total"], "meta.total") if "total" in meta else None
        return Page(items, total)

    def departments(self, data):
        """Map posting identifier to its department names."""
        names = {}
        for department in require_list(data, "departments"):
            if not isinstance(department, dict):
                raise SchemaError("department is not an object")
            for job in require_list(department, "jobs"):
                if not isinstance(job, dict):
                    raise SchemaError("department posting is not an object")
                names.setdefault(clean(job.get("id")), []).append(department.get("name"))
        return {key: join(values) for key, values in names.items()}

    def apply_supplements(self, postings, supplements):
        unknown = set(supplements) - {"departments"}
        if unknown:
            raise SchemaError(f"unexpected supplementary responses: {sorted(unknown)}")
        if "departments" not in supplements:
            return
        names = self.departments(supplements["departments"])
        covered = sum(source_id in names for source_id in postings)
        if covered * 2 < len(postings):
            raise SchemaError(f"department listing covers only {covered} of {len(postings)} postings")
        for source_id, posting in postings.items():
            posting.department = names.get(source_id, posting.department)

    def fields(self, item, params, captured_at):
        return item.get("id"), {"url": clean(item.get("absolute_url"))}, {
            "title": clean(item.get("title")),
            "location": clean((item.get("location") or {}).get("name")),
            "department": join(d.get("name") for d in item.get("departments") or []),
            "posted_date": iso_date(item.get("first_published")),
        }
