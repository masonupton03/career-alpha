import { toCSV } from "./csv.js";
import { loadData } from "./data.js";
import { filterRows, sortRows } from "./filters.js";
import { daysBetween, lastRunDate } from "./metrics.js";
import { $, el, empty, jobLink, num, plural, replace, shortDate, start, tag } from "./ui.js";

const PAGE_SIZE = 50;
const STORE = "financeradar.shortlist.v1";
const DEFAULTS = { scope: "role", q: "", employer: "", location: "", days: "", shortlist: false, sort: "first-new" };

function loadShortlist() {
  try {
    const value = JSON.parse(localStorage.getItem(STORE) || "[]");
    return new Set(Array.isArray(value) ? value.filter((v) => typeof v === "string") : []);
  } catch {
    return new Set();
  }
}

function render({ rows, status }) {
  const form = $("#filters");
  const lastRun = lastRunDate(rows);
  const open = rows.filter((r) => r.status === "open").map((r) => ({ ...r, days: daysBetween(r.first_seen, lastRun) }));
  const failed = new Set((status?.sources ?? []).filter((s) => !s.ok).map((s) => s.name));
  const shortlist = loadShortlist();
  let canStore = true;
  let page = 1;
  let visible = [];

  const employers = [...new Set(open.map((r) => r.employer))].sort((a, b) => a.localeCompare(b));
  replace(form.employer, el("option", { value: "", text: "All employers" }), ...employers.map((e) => el("option", { value: e, text: e })));
  const places = [...new Set(open.flatMap((r) => r.location.split("; ")).filter(Boolean))].sort((a, b) => a.localeCompare(b));
  replace($("#location-list"), ...places.map((p) => el("option", { value: p })));

  // Filters live in the address, so a view can be bookmarked and links can preselect one.
  const params = new URLSearchParams(location.search);
  const state = { ...DEFAULTS };
  for (const key of Object.keys(DEFAULTS)) {
    if (!params.has(key)) continue;
    state[key] = key === "shortlist" ? params.get(key) === "1" : params.get(key);
  }
  if (state.employer && !employers.includes(state.employer)) {
    form.employer.append(el("option", { value: state.employer, text: state.employer }));
  }
  const write = () => {
    form.scope.value = state.scope === "all" ? "all" : "role";
    for (const key of ["q", "employer", "location", "days"]) form[key].value = state[key];
    form.shortlist.checked = state.shortlist;
    $("#sort").value = state.sort;
    for (const [key, id] of [["days", form.days], ["sort", $("#sort")]]) {
      if (id.value !== state[key]) { state[key] = DEFAULTS[key]; id.value = DEFAULTS[key]; }
    }
  };

  function toggleStar(row, button) {
    if (shortlist.has(row.posting_id)) shortlist.delete(row.posting_id);
    else shortlist.add(row.posting_id);
    try { localStorage.setItem(STORE, JSON.stringify([...shortlist])); }
    catch { canStore = false; }
    if (state.shortlist) update(false);
    else { paintStar(button, row); counts(); }
  }

  function paintStar(button, row) {
    const on = shortlist.has(row.posting_id);
    button.setAttribute("aria-pressed", String(on));
    button.setAttribute("aria-label", `${on ? "Remove from" : "Add to"} shortlist: ${row.title} at ${row.employer}`);
    button.textContent = on ? "★" : "☆";
  }

  function card(row) {
    const star = el("button", { type: "button", class: "star" });
    star.addEventListener("click", () => toggleStar(row, star));
    paintStar(star, row);
    return el("li", { class: "result", data: { id: row.posting_id } },
      star,
      el("div", { class: "result-main" },
        el("h2", { class: "result-title" }, jobLink(row)),
        el("p", { class: "result-employer" }, el("strong", { text: row.employer }), row.location ? ` · ${row.location}` : " · Location not given"),
        el("p", { class: "result-tags" }, row.in_role ? tag("Finance", "role") : null, row.department ? tag(row.department) : null,
          failed.has(row.source) ? tag("Not re-checked at last run", "warn") : null)),
      el("dl", { class: "result-dates" },
        el("div", {}, el("dt", { text: "Posted" }), el("dd", { text: row.posted_date ? shortDate(row.posted_date) : "Not given" })),
        el("div", {}, el("dt", { text: "First seen" }), el("dd", { text: shortDate(row.first_seen) })),
        el("div", {}, el("dt", { text: "Days open" }), el("dd", { text: row.first_run ? `${num(row.days)}+` : num(row.days) }))),
      row.url ? el("a", { class: "button apply", href: row.url, target: "_blank", rel: "noopener noreferrer", "aria-label": `Apply: ${row.title} at ${row.employer} (opens in a new tab)`, text: "Apply ↗" }) : el("span", { class: "meta", text: "No link" }));
  }

  function counts() {
    $("#shortlist-count").textContent = num(open.filter((r) => shortlist.has(r.posting_id)).length);
    const gone = rows.filter((r) => r.status !== "open" && shortlist.has(r.posting_id)).length;
    $("#tracking-note").textContent = [
      "“Days open” counts from first seen to the last run. A + marks postings already open when tracking began, so they are older than shown.",
      gone ? `${plural(gone, "shortlisted posting")} ${gone === 1 ? "has" : "have"} since been removed.` : "",
      canStore ? "" : "This browser is blocking storage, so the shortlist will not be kept.",
    ].filter(Boolean).join(" ");
  }

  function chips() {
    const active = [];
    if (state.scope === "all") active.push(["scope", "All postings"]);
    if (state.q) active.push(["q", `Title: “${state.q}”`]);
    if (state.employer) active.push(["employer", state.employer]);
    if (state.location) active.push(["location", `Location: “${state.location}”`]);
    if (state.days) active.push(["days", `Days open: ${form.days.selectedOptions[0].textContent}`]);
    if (state.shortlist) active.push(["shortlist", "Shortlist only"]);
    replace($("#chips"),
      state.scope === "role" ? el("li", {}, el("span", { class: "chip fixed", text: "Finance-related (default)" })) : null,
      ...active.map(([key, label]) => el("li", {}, el("button", { type: "button", class: "chip", "aria-label": `Remove filter ${label}`, onclick: () => { state[key] = DEFAULTS[key]; write(); update(); } }, label, el("span", { "aria-hidden": "true", text: " ×" })))));
  }

  function pager(pages) {
    const go = (n) => { page = n; draw(); $(".results").scrollIntoView({ block: "start" }); };
    replace($("#pager"), pages > 1 ? [
      el("button", { type: "button", class: "button", disabled: page === 1, onclick: () => go(page - 1), text: "← Previous" }),
      el("span", { class: "meta", text: `Page ${num(page)} of ${num(pages)}` }),
      el("button", { type: "button", class: "button", disabled: page === pages, onclick: () => go(page + 1), text: "Next →" }),
    ] : []);
  }

  function draw() {
    const pages = Math.max(1, Math.ceil(visible.length / PAGE_SIZE));
    page = Math.min(page, pages);
    const from = (page - 1) * PAGE_SIZE;
    replace($("#list"), visible.length
      ? el("ul", { class: "result-list" }, ...visible.slice(from, from + PAGE_SIZE).map(card))
      : state.shortlist && !shortlist.size
        ? empty("Your shortlist is empty", "Use the star beside a posting to keep it here. The list is saved in this browser only.")
        : empty("No postings match these filters", "Remove a filter or reset them all."));
    const total = state.scope === "all" ? open.length : open.filter((r) => r.in_role).length;
    $("#result-count").textContent = `${num(visible.length)} of ${num(total)} open ${state.scope === "all" ? "postings" : "finance-related postings"}`
      + (visible.length > PAGE_SIZE ? ` · showing ${num(from + 1)}–${num(Math.min(from + PAGE_SIZE, visible.length))}` : "");
    pager(pages);
    $("#export").disabled = !visible.length;
  }

  function update(resetPage = true) {
    if (resetPage) page = 1;
    visible = sortRows(filterRows(open, state, shortlist), state.sort);
    const query = new URLSearchParams();
    for (const [key, value] of Object.entries(state)) {
      if (value !== DEFAULTS[key]) query.set(key, key === "shortlist" ? "1" : value);
    }
    history.replaceState(null, "", query.size ? `?${query}` : location.pathname);
    chips();
    counts();
    draw();
  }

  const read = () => {
    state.scope = form.scope.value;
    for (const key of ["q", "employer", "location", "days"]) state[key] = form[key].value;
    state.shortlist = form.shortlist.checked;
    state.sort = $("#sort").value;
    update();
  };
  // "input" covers every control. Also listening for "change" would redraw the
  // chips when the search box loses focus, swallowing the click that moved it.
  form.addEventListener("input", read);
  form.addEventListener("submit", (event) => event.preventDefault());
  $("#sort").addEventListener("change", read);
  $("#reset").addEventListener("click", () => { Object.assign(state, DEFAULTS); write(); update(); });
  $("#export").addEventListener("click", () => {
    const header = ["employer", "title", "location", "department", "posted_date", "first_seen", "days_open", "in_role", "url"];
    const csv = toCSV(header, visible.map((r) => [r.employer, r.title, r.location, r.department, r.posted_date, r.first_seen, r.days, r.in_role, r.url]));
    const link = el("a", { href: URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" })), download: `financeradar-${lastRun}.csv` });
    link.click();
    setTimeout(() => URL.revokeObjectURL(link.href), 1000);
  });

  if (window.matchMedia("(max-width: 860px)").matches) $("#filter-panel").open = false;
  write();
  $("#content").hidden = false;
  update();
}

start(loadData, render);
