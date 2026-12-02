// Browse filtering and sorting. Rows are open postings with a `days` field.

function daysMatch(days, rule) {
  if (!rule) return true;
  if (days === null) return false;
  if (rule === "0") return days === 0;
  const limit = Number(rule.slice(3));
  return rule.startsWith("max") ? days <= limit : days >= limit;
}

export function filterRows(rows, state, shortlist) {
  const words = state.q.toLowerCase().split(/\s+/).filter(Boolean);
  const place = state.location.trim().toLowerCase();
  return rows.filter((r) =>
    (state.scope === "all" || r.in_role)
    && (!state.employer || r.employer === state.employer)
    && (!place || r.location.toLowerCase().includes(place))
    && (!words.length || words.every((w) => r.title.toLowerCase().includes(w)))
    && (!state.shortlist || shortlist.has(r.posting_id))
    && daysMatch(r.days, state.days));
}

const text = (a, b) => a.localeCompare(b, "en", { sensitivity: "base" });
const tie = (a, b) => text(a.employer, b.employer) || text(a.title, b.title) || text(a.posting_id, b.posting_id);
// Postings without the date being sorted on always come last.
const date = (field, direction) => (a, b) => {
  if (!a[field] || !b[field]) return (!a[field]) - (!b[field]);
  return direction * a[field].localeCompare(b[field]);
};

const ORDERS = {
  "first-new": [date("first_seen", -1), date("posted_date", -1)],
  "first-old": [date("first_seen", 1), date("posted_date", 1)],
  posted: [date("posted_date", -1)],
  "posted-old": [date("posted_date", 1)],
  days: [(a, b) => (b.days ?? -1) - (a.days ?? -1), date("posted_date", 1)],
  employer: [(a, b) => text(a.employer, b.employer)],
  title: [(a, b) => text(a.title, b.title)],
};

export function sortRows(rows, order) {
  const steps = [...(ORDERS[order] || ORDERS["first-new"]), tie];
  return [...rows].sort((a, b) => {
    for (const step of steps) {
      const result = step(a, b);
      if (result) return result;
    }
    return 0;
  });
}
