// Shared page furniture: DOM helpers, formatting, theme, connectivity, banners.

/** Build an element. Text is only ever added as text nodes, never parsed as HTML. */
export function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (value === null || value === undefined || value === false) continue;
    if (key === "class") node.className = value;
    else if (key === "text") node.textContent = value;
    else if (key.startsWith("on")) node.addEventListener(key.slice(2), value);
    else if (key === "data") Object.assign(node.dataset, value);
    else node.setAttribute(key, value === true ? "" : value);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false));
  return node;
}

export const $ = (selector, root = document) => root.querySelector(selector);
export const replace = (node, ...children) => node.replaceChildren(...children.flat().filter(Boolean));

const integer = new Intl.NumberFormat("en-US");
export const num = (value) => (value === null || value === undefined ? "—" : integer.format(value));
export const pct = (value, digits = 1) => (value === null ? "—" : `${(value * 100).toFixed(digits)}%`);
export const plural = (n, word, many = `${word}s`) => `${num(n)} ${n === 1 ? word : many}`;

export function shortDate(date, withYear = true) {
  const time = Date.parse(`${date}T00:00:00Z`);
  if (Number.isNaN(time)) return "Unknown";
  return new Date(time).toLocaleDateString("en-US", { month: "short", day: "numeric", year: withYear ? "numeric" : undefined, timeZone: "UTC" });
}

export function dateTime(value) {
  const time = Date.parse(value);
  if (Number.isNaN(time)) return "Unknown";
  return `${new Date(time).toLocaleString("en-US", { month: "short", day: "numeric", year: "numeric", hour: "2-digit", minute: "2-digit", hour12: false, timeZone: "UTC" })} UTC`;
}

export function age(value, now = Date.now()) {
  const minutes = Math.max(0, Math.round((now - Date.parse(value)) / 60000));
  if (Number.isNaN(minutes)) return "";
  if (minutes < 60) return `${plural(minutes, "minute")} ago`;
  const hours = Math.round(minutes / 60);
  if (hours < 48) return `${plural(hours, "hour")} ago`;
  return `${plural(Math.round(hours / 24), "day")} ago`;
}

/** The daily run is scheduled every 24 hours; allow for GitHub's delays. */
export const STALE_HOURS = 36;
export const isStale = (runTime, now = Date.now()) => now - Date.parse(runTime) > STALE_HOURS * 3600000;

export function jobLink(row, className = "job-title") {
  const title = row.title || "(untitled posting)";
  if (!row.url) return el("span", { class: className, text: title });
  return el("a", { class: className, href: row.url, target: "_blank", rel: "noopener noreferrer" },
    title, el("span", { class: "visually-hidden", text: " (opens the application page in a new tab)" }));
}

export const tag = (text, kind = "") => el("span", { class: `tag ${kind}`.trim(), text });

export function empty(title, detail, ...extra) {
  return el("div", { class: "empty" }, el("p", { class: "empty-title", text: title }), detail ? el("p", { text: detail }) : null, ...extra);
}

export function banner(kind, message, ...extra) {
  return el("div", { class: `banner ${kind}`, role: kind === "error" ? "alert" : "status" }, el("span", { text: message }), ...extra);
}

function setupTheme() {
  const button = $("#theme-toggle");
  const label = () => {
    const dark = document.documentElement.dataset.theme === "dark";
    button.setAttribute("aria-label", dark ? "Switch to light theme" : "Switch to dark theme");
    button.setAttribute("aria-pressed", String(dark));
    $("meta[name=theme-color]")?.setAttribute("content", dark ? "#0b1220" : "#ffffff");
  };
  button.addEventListener("click", () => {
    const next = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("financeradar.theme", next); } catch { /* storage blocked */ }
    label();
  });
  label();
}

function setupConnectivity() {
  const pill = $("#offline-pill");
  const update = () => { pill.hidden = navigator.onLine && !document.body.dataset.saved; };
  window.addEventListener("online", () => { delete document.body.dataset.saved; update(); });
  window.addEventListener("offline", update);
  update();
  return update;
}

/**
 * Common start-up: theme, offline indicator, service worker, data loading with
 * loading, error and offline states. Calls render(data) on success.
 */
export async function start(load, render) {
  setupTheme();
  const updateConnectivity = setupConnectivity();
  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("sw.js").catch(() => { /* the site still works online */ });
  }
  const notices = $("#notices");
  const root = $("#app");
  const run = async () => {
    root.setAttribute("aria-busy", "true");
    try {
      const data = await load();
      if (data.saved) document.body.dataset.saved = "1";
      updateConnectivity();
      replace(notices,
        data.saved || !navigator.onLine
          ? banner("warn", `Offline: showing the copy saved from the run of ${data.status ? dateTime(data.status.run_time) : "an earlier visit"}.`,
              el("button", { type: "button", class: "button small", text: "Try again", onclick: () => location.reload() }))
          : null,
        ...data.warnings.map((w) => banner("warn", w)));
      render(data);
      document.body.dataset.ready = "1";
    } catch (error) {
      replace(notices, banner("error", `The job data could not be loaded. ${error.message}`,
        el("button", { type: "button", class: "button small", text: "Retry", onclick: run })));
      root.dataset.failed = "1";
      document.body.dataset.ready = "error";
    } finally {
      root.setAttribute("aria-busy", "false");
      root.querySelector(".loading")?.remove();
    }
  };
  await run();
}
