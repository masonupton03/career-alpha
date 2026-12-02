// Every statistic shown on the site. Pure functions of history rows; no DOM.

export const DAY_MS = 86400000;

/** Whole-day number of a YYYY-MM-DD date, or null. */
export function dayNumber(date) {
  const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(date || "");
  if (!m) return null;
  const time = Date.UTC(+m[1], +m[2] - 1, +m[3]);
  return new Date(time).toISOString().slice(0, 10) === date ? time / DAY_MS : null;
}

export const dateOf = (number) => new Date(number * DAY_MS).toISOString().slice(0, 10);

export const daysBetween = (from, to) => {
  const a = dayNumber(from);
  const b = dayNumber(to);
  return a === null || b === null ? null : b - a;
};

export function median(values) {
  if (!values.length) return null;
  const sorted = [...values].sort((a, b) => a - b);
  const mid = Math.floor(sorted.length / 2);
  return sorted.length % 2 ? sorted[mid] : (sorted[mid - 1] + sorted[mid]) / 2;
}

const latest = (dates) => dates.reduce((a, b) => (dayNumber(b) !== null && b > a ? b : a), "");

/** Date of the last run, as recorded in the history itself. */
export const lastRunDate = (rows) => latest(rows.flatMap((r) => [r.last_seen, r.removed_date]));

export const firstRunDate = (rows) =>
  rows.reduce((a, r) => (dayNumber(r.first_seen) !== null && (!a || r.first_seen < a) ? r.first_seen : a), "");

/**
 * Calendar days from the first collection to the last, each marked:
 *   baseline  the first collection; nothing can be new or removed yet
 *   collected a collection happened, so zero is a real zero
 *   missed    no collection happened
 *   unknown   the history cannot say whether a collection happened
 * The history records a quiet day only indirectly, so `daysWithSuccess` from
 * status.json is used to decide between the last three.
 */
export function calendar(rows, daysWithSuccess) {
  const first = firstRunDate(rows);
  const last = lastRunDate(rows);
  if (!first || !last) return [];
  const evidence = new Set(rows.flatMap((r) => [r.first_seen, r.last_seen, r.removed_date]).filter(Boolean));
  const dates = [];
  for (let n = dayNumber(first); n <= dayNumber(last); n++) dates.push(dateOf(n));
  const silent = dates.filter((d) => !evidence.has(d)).length;
  const unexplained = Number.isInteger(daysWithSuccess) ? daysWithSuccess - (dates.length - silent) : null;
  const silentState = unexplained === 0 ? "missed" : unexplained === silent ? "collected" : "unknown";
  return dates.map((date, i) => ({ date, state: i === 0 ? "baseline" : evidence.has(date) ? "collected" : silentState }));
}

function perDay(rows, days, dateField, eligible) {
  const all = new Map();
  const role = new Map();
  for (const r of rows) {
    if (!r[dateField] || !eligible(r)) continue;
    all.set(r[dateField], (all.get(r[dateField]) || 0) + 1);
    if (r.in_role) role.set(r[dateField], (role.get(r[dateField]) || 0) + 1);
  }
  return days.map(({ date, state }) => {
    const known = state === "collected";
    return { date, state, all: known ? all.get(date) || 0 : null, role: known ? role.get(date) || 0 : null };
  });
}

/** Section 1: postings first seen on each day, leaving out first-run postings. */
export const newPerDay = (rows, days) => perDay(rows, days, "first_seen", (r) => !r.first_run);

/** Section 2: postings with a removed date on each day. */
export const removedPerDay = (rows, days) => perDay(rows, days, "removed_date", () => true);

function countBy(rows, keys) {
  const groups = new Map();
  for (const r of rows) {
    for (const key of keys(r)) {
      const g = groups.get(key) || { label: key, all: 0, role: 0 };
      g.all++;
      if (r.in_role) g.role++;
      groups.set(key, g);
    }
  }
  return [...groups.values()];
}

const ranked = (field) => (a, b) => b[field] - a[field] || b.all - a.all || (a.label < b.label ? -1 : a.label > b.label ? 1 : 0);

/** Section 3: open postings per employer as of the last run. */
export const openByEmployer = (rows, rank = "all") =>
  countBy(rows.filter((r) => r.status === "open"), (r) => [r.employer]).sort(ranked(rank));

/** Section 4: removed date minus first-seen date, for removed postings that are not first-run. */
export function daysOpen(rows) {
  const values = [];
  const role = [];
  for (const r of rows) {
    if (r.first_run || !r.removed_date) continue;
    const days = daysBetween(r.first_seen, r.removed_date);
    if (days === null || days < 0) continue;
    values.push(days);
    if (r.in_role) role.push(days);
  }
  return { values, count: values.length, median: median(values), roleCount: role.length, roleMedian: median(role) };
}

/**
 * Section 5: among postings that are not first-run and were first seen at least
 * seven days before the last run (open or removed), the share whose removed date
 * minus first-seen date is seven days or less.
 */
export function removedWithinSeven(rows, lastRun, onlyRole = false) {
  let eligible = 0;
  let removed = 0;
  for (const r of rows) {
    if (r.first_run || (onlyRole && !r.in_role)) continue;
    const age = daysBetween(r.first_seen, lastRun);
    if (age === null || age < 7) continue;
    eligible++;
    const open = r.removed_date ? daysBetween(r.first_seen, r.removed_date) : null;
    if (open !== null && open <= 7) removed++;
  }
  return { eligible, removed, share: eligible ? removed / eligible : null };
}

/**
 * Section 6: locations among open postings. By default the location text is
 * counted as published; with `split`, a posting listing several locations
 * (separated by "; ") counts once under each.
 */
export function topLocations(rows, { split = false, rank = "all", limit = 15 } = {}) {
  const open = rows.filter((r) => r.status === "open");
  const keys = (r) => (split ? [...new Set(r.location.split("; "))] : [r.location]).filter(Boolean);
  const groups = countBy(open, keys).filter((g) => g[rank] > 0).sort(ranked(rank));
  return { open: open.length, without: open.filter((r) => !r.location).length, distinct: groups.length, top: groups.slice(0, limit) };
}

export function todaySummary(rows, runDate) {
  const open = rows.filter((r) => r.status === "open");
  const role = open.filter((r) => r.in_role).length;
  return {
    open: open.length,
    openRole: role,
    roleShare: open.length ? role / open.length : null,
    added: rows.filter((r) => r.first_seen === runDate && !r.first_run),
    removed: rows.filter((r) => r.removed_date === runDate),
    employersWithOpen: new Set(open.map((r) => r.employer)).size,
  };
}
