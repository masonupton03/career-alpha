import { loadData } from "./data.js";
import { lastRunDate, todaySummary } from "./metrics.js";
import { $, age, banner, dateTime, el, empty, isStale, jobLink, num, pct, plural, replace, shortDate, start, tag } from "./ui.js";

const PAGE = 15;

function postingList(rows, kind) {
  const list = el("ul", { class: "postings" });
  let shown = 0;
  const more = el("button", { type: "button", class: "button small" });
  const grow = () => {
    for (const row of rows.slice(shown, shown + PAGE)) {
      list.append(el("li", { class: "posting" },
        el("div", {}, jobLink(row),
          el("p", { class: "meta", text: [row.employer, row.location].filter(Boolean).join(" · ") })),
        el("div", { class: "posting-side" },
          row.in_role ? tag("Finance", "role") : null,
          el("span", { class: "meta", text: kind === "removed" ? `First seen ${shortDate(row.first_seen, false)}` : kind === "recent" ? (row.posted_date ? `Published ${shortDate(row.posted_date)}` : "No publication date") : (row.posted_date ? `Published ${shortDate(row.posted_date, false)}` : "") }))));
    }
    shown = Math.min(rows.length, shown + PAGE);
    more.hidden = shown >= rows.length;
    more.textContent = `Show more (${num(rows.length - shown)} left)`;
  };
  more.addEventListener("click", grow);
  grow();
  return [list, more];
}

const byRelevance = (a, b) => b.in_role - a.in_role || a.employer.localeCompare(b.employer) || a.title.localeCompare(b.title);

/** A new/removed list with a finance/all toggle. */
function changeSection(kind, rows, isBaseline) {
  const target = $(`#${kind}-list`);
  const scopeBox = $(`#${kind}-scope`);
  if (!rows.length) {
    replace(scopeBox);
    replace(target, isBaseline
      ? empty("Nothing to compare yet", kind === "new"
          ? "This is the first collection. Postings already open then are not counted as new; new ones appear from the next run."
          : "This is the first collection. A removal can only be detected by a later run.")
      : empty(`No ${kind} postings`, `The last run found no ${kind === "new" ? "new" : "removed"} postings. That is a measured zero for the sources that succeeded.`));
    return;
  }
  const role = rows.filter((r) => r.in_role);
  let onlyRole = false; // the whole list by default, finance-related first
  const draw = () => {
    const visible = (onlyRole ? role : rows).slice().sort(byRelevance);
    replace(target, visible.length ? postingList(visible, kind) : empty("No finance-related postings", "Switch to all postings to see the others."));
    replace(scopeBox, el("div", { class: "toggle", role: "group", "aria-label": `Which ${kind} postings to list` },
      ...[[false, `All (${num(rows.length)})`], [true, `Finance (${num(role.length)})`]].map(([value, label]) =>
        el("button", { type: "button", class: "button small", "aria-pressed": String(onlyRole === value), text: label,
          onclick: () => { onlyRole = value; draw(); } }))));
  };
  draw();
}

function kpi(key, label, value, detail) {
  return el("div", { class: "kpi", data: { kpi: key } }, el("dt", { text: label }), el("dd", { class: "kpi-value", text: value }), el("dd", { class: "kpi-detail", text: detail }));
}

function render({ rows, status }) {
  const runDate = status ? status.run_time.slice(0, 10) : lastRunDate(rows);
  const summary = todaySummary(rows, runDate);
  const baseline = status ? status.first_run_date === runDate : false;
  const sources = status?.sources ?? [];
  const failed = sources.filter((s) => !s.ok);

  if (status) {
    const stale = isStale(status.run_time);
    replace($("#freshness"),
      el("span", { class: `pill ${stale ? "warn" : "good"}`, text: stale ? "Out of date" : "Up to date" }),
      el("p", {}, "Last successful collection ", el("time", { id: "run-time", datetime: status.run_time, text: dateTime(status.run_time) })),
      el("p", { class: "meta", text: `${age(status.run_time)}${stale ? " — a daily run was expected since" : ""}` }));
    const mismatches = [["open", summary.open], ["new_today", summary.added.length], ["removed_today", summary.removed.length]]
      .filter(([key, value]) => status[key] !== value);
    if (mismatches.length) {
      $("#notices").append(banner("warn", `status.json and history.csv disagree on ${mismatches.map(([k]) => k).join(", ")}; the four counts are shown as status.json records them, and the lists come from history.csv.`));
    }
    if (failed.length) {
      $("#notices").append(banner("warn", `${failed.length} of ${sources.length} sources failed at the last run. Their postings are unchanged and may be out of date.`));
    }
  } else {
    replace($("#freshness"), el("span", { class: "pill warn", text: "Run status unavailable" }));
  }

  // The four counts are the status file's own. History supplies them only if it cannot be read.
  const counts = status ?? { open: summary.open, new_today: summary.added.length, removed_today: summary.removed.length };
  const finance = (list) => `${num(list.filter((r) => r.in_role).length)} finance-related`;

  replace($("#kpis"),
    kpi("open", "Open postings", num(counts.open), `at ${plural(summary.employersWithOpen, "employer")}`),
    kpi("role", "Finance-related open", num(summary.openRole), `${pct(summary.roleShare)} of open postings`),
    kpi("new", "New today", num(counts.new_today),
      baseline ? "first collection: nothing can be new yet" : finance(summary.added)),
    kpi("removed", "Removed today", num(counts.removed_today),
      baseline ? "first collection: nothing can be removed yet" : finance(summary.removed)),
    kpi("days", "Days with a successful run", status ? num(status.days_with_success) : "—", status?.first_run_date ? `UTC dates with stored data, since ${shortDate(status.first_run_date)}` : "unavailable"),
    kpi("sources", "Sources succeeded", status ? `${sources.length - failed.length}/${sources.length}` : "—", status ? (failed.length ? "degraded coverage" : "full coverage") : "unavailable"));

  changeSection("new", summary.added, baseline);
  changeSection("removed", summary.removed, baseline);

  const recent = rows.filter((r) => r.status === "open" && r.in_role)
    .sort((a, b) => b.posted_date.localeCompare(a.posted_date) || byRelevance(a, b)).slice(0, 8);
  replace($("#recent-list"), recent.length ? postingList(recent, "recent") : empty("No finance-related postings are open"));

  // Employer names come from history; a source never collected is shown by its identifier.
  const names = new Map(rows.map((r) => [r.source, r.employer]));
  const open = new Map();
  for (const r of rows) {
    if (r.status !== "open") continue;
    const g = open.get(r.source) || { all: 0, role: 0 };
    g.all++;
    g.role += r.in_role ? 1 : 0;
    open.set(r.source, g);
  }
  const listed = sources.length ? sources : [...names.keys()].map((name) => ({ name, ok: true, count: open.get(name)?.all ?? 0 }));
  const withRole = listed.filter((s) => open.get(s.name)?.role).length;
  replace($("#coverage"),
    el("p", {}, `${plural(listed.length, "employer")} on the watch list. ${num(withRole)} ${withRole === 1 ? "has" : "have"} at least one finance-related posting open.`),
    summary.openRole ? concentration(open, names, summary.openRole) : null,
    el("p", { class: "note", text: "The watch list is limited to employers whose job platform offers a documented public feed, so it is not a sample of the whole finance job market." }));

  const health = [...listed].sort((a, b) => a.ok - b.ok || (names.get(a.name) ?? a.name).localeCompare(names.get(b.name) ?? b.name));
  replace($("#health"), el("div", { class: "table-wrap" }, el("table", { class: "table" },
    el("caption", { class: "visually-hidden", text: "Result of the last run for each employer" }),
    el("thead", {}, el("tr", {}, ...["Employer", "Last run", "Postings", "Finance"].map((h, i) => el("th", { scope: "col", class: i > 1 ? "num" : "", text: h })))),
    el("tbody", {}, ...health.map((s) => el("tr", { data: { source: s.name, ok: String(s.ok) } },
      el("th", { scope: "row" }, el("a", { href: `browse.html?scope=all&employer=${encodeURIComponent(names.get(s.name) ?? s.name)}`, text: names.get(s.name) ?? s.name })),
      el("td", {}, el("span", { class: `state ${s.ok ? "good" : "bad"}`, text: s.ok ? "✓ OK" : "✕ Failed" })),
      el("td", { class: "num", text: s.ok ? num(s.count) : "—" }),
      el("td", { class: "num", text: num(open.get(s.name)?.role ?? 0) })))))));

  $("#content").hidden = false;
}

function concentration(open, names, total) {
  const top = [...open].filter(([, g]) => g.role).sort((a, b) => b[1].role - a[1].role).slice(0, 3);
  return el("div", {},
    el("p", { class: "meta", text: "Largest sources of finance-related openings" }),
    el("ul", { class: "shares" }, ...top.map(([source, g]) => {
      const bar = el("span", { class: "share-fill" });
      bar.style.width = `${(g.role / total) * 100}%`;
      return el("li", {}, el("div", { class: "share-row" }, el("span", { text: names.get(source) ?? source }), el("span", { class: "num", text: `${num(g.role)} · ${pct(g.role / total, 0)}` })),
        el("span", { class: "share-track" }, bar));
    })));
}

start(loadData, render);
