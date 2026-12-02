import { columnChart, dataTable, rankedBars, shareBar } from "./charts.js";
import { loadData } from "./data.js";
import * as m from "./metrics.js";
import { $, age, dateTime, el, empty, isStale, num, pct, plural, replace, shortDate, start } from "./ui.js";

const demo = new URLSearchParams(location.search).get("demo") === "1";
const INSUFFICIENT = "Insufficient historical data";

function fill(id, { eyebrow, heading, explain, figure }) {
  const article = document.getElementById(id);
  $(".eyebrow", article).textContent = `${article.dataset.section} · ${eyebrow}`;
  $("h2", article).textContent = demo ? `Synthetic demo: ${heading}` : heading;
  $(".explain", article).textContent = explain;
  replace($(".figure", article), demo ? el("p", { class: "watermark", text: "SYNTHETIC DATA — not market observations" }) : null, figure);
}

function insufficient(id, detail) {
  const link = demo ? null : el("a", { class: "text-link", href: `market.html?demo=1#${id}`, text: "See this chart with synthetic demonstration data" });
  const node = empty(INSUFFICIENT, detail, link);
  node.dataset.insufficient = "1";
  return node;
}

function toggle(label, options, initial, onChange) {
  const box = el("div", { class: "toggle", role: "group", "aria-label": label });
  let current = initial;
  const draw = () => replace(box, ...options.map(([value, text]) =>
    el("button", { type: "button", class: "button small", "aria-pressed": String(current === value), "data-value": value, text,
      onclick: () => { current = value; draw(); onChange(value); box.querySelector(`[data-value="${value}"]`).focus(); } })));
  draw();
  return box;
}

const GAP = { baseline: "Baseline", missed: "No run", unknown: "Not known" };

/** A chart's frame with nothing plotted: every position is marked as without data, never zero. */
function emptyChart(groups, series, caption) {
  const chart = columnChart(groups.map((g) => ({ ...g, values: null })), series, `${caption}: no values yet`);
  chart.classList.add("chart-empty");
  return chart;
}

function daily(id, { eyebrow, days, values, series, noun, verbNone, headline, definition, pick }) {
  const measured = values.filter((v) => v.state === "collected");
  const missing = days.filter((d) => d.state === "missed").length;
  const unknown = days.filter((d) => d.state === "unknown").length;
  const gaps = [missing ? `${plural(missing, "day")} had no collection.` : "", unknown ? `For ${plural(unknown, "day")} the history cannot show whether a collection ran.` : ""].filter(Boolean).join(" ");
  if (!measured.length) {
    fill(id, { eyebrow, heading: `${noun} cannot be counted yet`,
      explain: `${definition} The first collection is only a starting point, so at least one later collection is needed. ${gaps}`,
      figure: el("div", {},
        insufficient(id, days.length > 1 ? "No date after the baseline can be shown to have had a collection." : "The history holds only the baseline date. This chart fills in from the next collection date."),
        emptyChart(days.map((d) => ({ label: shortDate(d.date), short: shortDate(d.date, false), gap: GAP[d.state] ?? "No data" })), series, `${eyebrow} by date`)) });
    return;
  }
  const total = measured.reduce((s, v) => s + v.all, 0);
  const role = measured.reduce((s, v) => s + v.role, 0);
  const peak = measured.reduce((a, b) => (b.all > a.all ? b : a));
  fill(id, {
    eyebrow,
    heading: total ? headline(total, role) : `${verbNone} on ${measured.length === 1 ? "the one day" : `any of the ${measured.length} days`} measured`,
    explain: `${definition} ${plural(measured.length, "day")} after the baseline can be measured, averaging ${(total / measured.length).toFixed(1)} per day`
      + `${total ? `; the busiest was ${shortDate(peak.date)} with ${num(peak.all)}` : ""}. ${gaps}`,
    figure: el("div", {},
      columnChart(days.map((d, i) => {
        const v = values[i];
        return { label: shortDate(d.date), short: shortDate(d.date, false), values: v.state === "collected" ? pick(v) : null, gap: GAP[v.state] };
      }), series, `${eyebrow} by date`),
      dataTable(eyebrow, ["Date", "All postings", "Finance-related"],
        values.map((v) => [v.date, v.state === "collected" ? num(v.all) : GAP[v.state], v.state === "collected" ? num(v.role) : GAP[v.state]]))),
  });
}

function employers(rows, rank) {
  const list = m.openByEmployer(rows, rank).filter((g) => g[rank] > 0);
  const total = list.reduce((s, g) => s + g[rank], 0);
  const what = rank === "role" ? "finance-related openings" : "open postings";
  if (!total) {
    return fill("employers", { eyebrow: "Open postings per employer", heading: `There are no ${what}`, explain: "Counted as of the last run.", figure: empty(`No ${what}`) });
  }
  const [first] = list;
  const topThree = list.slice(0, 3).reduce((s, g) => s + g[rank], 0);
  fill("employers", {
    eyebrow: "Open postings per employer",
    heading: `${first.label} has the most ${what}: ${num(first[rank])} of ${num(total)}`,
    explain: `Postings open as of the last run, by employer. ${first.label} accounts for ${pct(first[rank] / total)} and the three largest together for ${pct(topThree / total)}. `
      + "Board sizes reflect the employer and how it publishes jobs, not the strength of its hiring. A source that failed at the last run keeps its earlier postings.",
    figure: el("div", {},
      toggle("Rank employers by", [["all", "All postings"], ["role", "Finance-related"]], rank, (v) => employers(rows, v)),
      rankedBars(list, rank, "Open postings per employer"),
      dataTable("Open postings per employer", ["Employer", "All open", "Finance-related"], list.map((g) => [g.label, num(g.all), num(g.role)]))),
  });
}

function days(rows) {
  const d = m.daysOpen(rows);
  const excluded = rows.filter((r) => r.first_run && r.removed_date).length;
  const definition = "Days open is the removed date minus the first-seen date, for removed postings that were not already open when tracking began.";
  const left = excluded ? ` ${plural(excluded, "removed first-run posting")} ${excluded === 1 ? "is" : "are"} left out because the start date is unknown.` : "";
  const ranges = [["0–1", 0, 1], ["2–3", 2, 3], ["4–7", 4, 7], ["8–14", 8, 14], ["15–30", 15, 30], ["31+", 31, Infinity]];
  if (!d.count) {
    return fill("days-open", { eyebrow: "Days open", heading: "How long postings stay open cannot be measured yet",
      explain: `${definition}${left}`, figure: el("div", {}, insufficient("days-open", "No posting that appeared after the baseline has been removed yet."),
        emptyChart(ranges.map(([label]) => ({ label: `${label} days`, short: label, gap: "No data" })), [["other", "Removed postings"]], "Removed postings by days open")) });
  }
  const buckets = ranges
    .map(([label, low, high]) => [label, d.values.filter((v) => v >= low && v <= high).length]);
  fill("days-open", {
    eyebrow: "Days open",
    heading: `Removed postings stayed open a median of ${d.median} ${d.median === 1 ? "day" : "days"}`,
    explain: `${definition} The median covers ${plural(d.count, "posting")}${d.roleCount ? `; for the ${num(d.roleCount)} finance-related ones it is ${d.roleMedian} days` : "; none of them is finance-related"}.${left} `
      + "Postings still open are not in this figure, so early in the history it leans towards short-lived ones.",
    figure: el("div", {},
      el("p", { class: "hero" }, el("span", { class: "hero-value", id: "median-value", text: String(d.median) }), " median days open"),
      columnChart(buckets.map(([label, n]) => ({ label: `${label} days`, short: label, values: [n] })), [["other", "Removed postings"]], "Removed postings by days open"),
      dataTable("Removed postings by days open", ["Days open", "Postings"], buckets.map(([label, n]) => [label, num(n)]))),
  });
}

function seven(rows, lastRun, firstRun) {
  const all = m.removedWithinSeven(rows, lastRun);
  const role = m.removedWithinSeven(rows, lastRun, true);
  const definition = "Eligible postings are those not already open when tracking began and first seen at least seven days before the last run, whether still open or removed. The share is those removed seven days or less after first being seen.";
  if (!all.eligible) {
    const first = m.dayNumber(firstRun);
    return fill("seven-day", { eyebrow: "Removed within seven days", heading: "The seven-day removal share cannot be calculated yet", explain: definition,
      figure: el("div", {},
        insufficient("seven-day", first === null ? "No history yet." : `No posting is eligible yet. The earliest run that can have one is ${shortDate(m.dateOf(first + 8))}.`),
        el("div", { class: "chart chart-empty" }, el("div", { class: "split split-empty", role: "img", "aria-label": "Share removed within seven days: no values yet" },
          el("span", { text: "Share removed within seven days: not yet calculable" })))) });
  }
  fill("seven-day", {
    eyebrow: "Removed within seven days",
    heading: `${pct(all.share)} of eligible postings were removed within seven days`,
    explain: `${definition} ${num(all.removed)} of ${num(all.eligible)} eligible postings qualify. ${role.eligible ? `Among finance-related postings: ${num(role.removed)} of ${num(role.eligible)} (${pct(role.share)}).` : "No finance-related posting is eligible yet."}`,
    figure: el("div", {},
      el("p", { class: "hero" }, el("span", { class: "hero-value", id: "seven-value", text: pct(all.share) }), " removed within seven days"),
      shareBar([{ kind: "role", label: "Removed within 7 days", value: all.removed }, { kind: "muted", label: "Open longer than 7 days", value: all.eligible - all.removed }], "Eligible postings by outcome"),
      dataTable("Seven-day removal", ["Group", "Eligible", "Removed within 7 days", "Share"],
        [["All postings", num(all.eligible), num(all.removed), pct(all.share)], ["Finance-related", num(role.eligible), num(role.removed), pct(role.share)]])),
  });
}

function places(rows, rank, split) {
  const t = m.topLocations(rows, { rank, split });
  const what = rank === "role" ? "finance-related postings" : "postings";
  const controls = el("div", { class: "controls" },
    toggle("Which postings to count", [["all", "All postings"], ["role", "Finance-related"]], rank, (v) => places(rows, v, split)),
    toggle("How to count locations", [["published", "As published"], ["split", "Split multi-location"]], split ? "split" : "published", (v) => places(rows, rank, v === "split")));
  if (!t.top.length) {
    return fill("locations", { eyebrow: "Top locations", heading: `No open ${what} give a location`, explain: "Counted among open postings.", figure: el("div", {}, controls, empty("No locations to show")) });
  }
  const [first] = t.top;
  fill("locations", {
    eyebrow: "Top locations",
    heading: `“${first.label}” is the most common location, with ${num(first[rank])} open ${what}`,
    explain: `The ${num(t.top.length)} most frequent of ${num(t.distinct)} location values among open ${what}. `
      + (split ? "A posting that lists several locations counts once under each, so totals exceed the number of postings. "
        : "Location text is counted exactly as employers publish it, so one city can appear under several spellings and a multi-location posting is its own value. ")
      + (t.without ? `${plural(t.without, "open posting")} give no location.` : ""),
    figure: el("div", {}, controls, rankedBars(t.top, rank, "Top locations among open postings"),
      dataTable("Top locations", ["Location", "All open", "Finance-related"], t.top.map((g) => [g.label, num(g.all), num(g.role)]))),
  });
}

function render({ rows, status }) {
  const lastRun = m.lastRunDate(rows);
  const firstRun = m.firstRunDate(rows);
  if (!rows.length) {
    replace($("#notices"), empty("No history yet", "The report appears after the first collection."));
    return;
  }
  const calendar = m.calendar(rows, status?.days_with_success);
  if (status) {
    const stale = !demo && isStale(status.run_time);
    replace($("#freshness"), el("span", { class: `pill ${demo || stale ? "warn" : "good"}`, text: demo ? "Synthetic demo" : stale ? "Out of date" : "Up to date" }),
      el("p", { text: demo ? "Invented data for illustration" : `Last successful collection ${dateTime(status.run_time)}` }),
      demo ? null : el("p", { class: "meta", text: age(status.run_time) }));
  }
  const firstRunRows = rows.filter((r) => r.first_run).length;
  $("#coverage-note").textContent = `${demo ? "Synthetic history" : "History"} from ${shortDate(firstRun)} to ${shortDate(lastRun)} (UTC dates): `
    + `${plural(rows.length, "posting")}, of which ${num(firstRunRows)} are “first-run” postings, already open when their source was first watched.`;

  daily("new", { eyebrow: "New postings per day", days: calendar, values: m.newPerDay(rows, calendar), noun: "New postings",
    verbNone: "No new postings appeared", series: [["other", "All postings"], ["role", "Finance-related"]], pick: (v) => [v.all, v.role],
    headline: (n, r) => `${plural(n, "new posting")} since the baseline, ${num(r)} finance-related`,
    definition: "Postings first seen on each day, leaving out first-run postings, for all postings and for finance-related roles." });
  daily("removed", { eyebrow: "Removed postings per day", days: calendar, values: m.removedPerDay(rows, calendar), noun: "Removed postings",
    verbNone: "No postings were removed", series: [["other", "All postings"], ["role", "Finance-related"]], pick: (v) => [v.all, v.role],
    headline: (n, r) => `${plural(n, "posting")} left the boards since the baseline, ${num(r)} finance-related`,
    definition: "Postings with a removed date on each day. Removal means a posting is no longer listed, not that the job was filled." });
  employers(rows, "all");
  days(rows);
  seven(rows, lastRun, firstRun);
  places(rows, "all", false);

  $("#content").hidden = false;
  if (!demo) invite();

  // The sections are built after load, so apply a linked anchor now.
  if (location.hash) document.getElementById(location.hash.slice(1))?.scrollIntoView();
}

/** The way into the synthetic demonstration, shown only on the live report. */
function invite() {
  const waiting = document.querySelectorAll("[data-insufficient]").length;
  replace($("#demo-slot"), el("aside", { class: "demo-invite card", "aria-labelledby": "invite-h" },
    el("div", {},
      el("h2", { id: "invite-h", text: waiting ? "The live history is still accumulating" : "How the report behaves with more history" }),
      el("p", { text: (waiting ? `${num(waiting)} of the six sections cannot be calculated from the observations collected so far. ` : "")
        + "The historical demonstration shows the same calculations and charts working on several weeks of invented data, generated in your browser. It is not market data and is never mixed with the live figures." })),
    el("a", { class: "button primary", href: "market.html?demo=1", text: "Explore Historical Demo" })));
}

async function loadDemo() {
  const { syntheticData } = await import("./demo-fixture.js");
  document.body.classList.add("demo");
  document.title = "Synthetic demo · Market · CareerAlpha";
  replace($("#demo-slot"), el("div", { class: "demo-banner", role: "note" },
    el("p", {}, el("strong", { text: "Demonstration with synthetic data. " }), "Every number and name below is invented to show how the report looks with several weeks of history. None of it describes the job market."),
    el("a", { class: "button", href: "market.html", text: "Return to live data" })));
  return syntheticData();
}

start(demo ? loadDemo : loadData, render);
