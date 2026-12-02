// Loads data/history.csv and data/status.json and validates both.
import { parseCSV } from "./csv.js";
import { dayNumber } from "./metrics.js";

const REQUIRED = ["posting_id", "source", "employer", "title", "location", "department", "posted_date",
  "url", "in_role", "first_run", "first_seen", "last_seen", "status", "removed_date"];
const HISTORY_URL = "data/history.csv";
const STATUS_URL = "data/status.json";

/** Only ordinary web links are ever rendered as links. */
export function safeUrl(value) {
  try {
    const url = new URL(value);
    return url.protocol === "https:" || url.protocol === "http:" ? url.href : "";
  } catch {
    return "";
  }
}

export function toRows(text) {
  const [header, ...records] = parseCSV(text);
  if (!header) throw new Error("history.csv is empty");
  const missing = REQUIRED.filter((name) => !header.includes(name));
  if (missing.length) throw new Error(`history.csv lacks columns: ${missing.join(", ")}`);
  const rows = [];
  let skipped = 0;
  const seen = new Set();
  for (const record of records) {
    const row = Object.fromEntries(header.map((name, i) => [name, record[i] ?? ""]));
    if (record.length !== header.length || !row.posting_id || seen.has(row.posting_id)
        || dayNumber(row.first_seen) === null || !["open", "removed"].includes(row.status)) {
      skipped++;
      continue;
    }
    seen.add(row.posting_id);
    row.in_role = row.in_role === "true";
    row.first_run = row.first_run === "true";
    row.url = safeUrl(row.url);
    rows.push(row);
  }
  return { rows, skipped };
}

export function toStatus(value) {
  if (!value || typeof value !== "object" || typeof value.run_time !== "string"
      || Number.isNaN(Date.parse(value.run_time)) || !Array.isArray(value.sources)) {
    throw new Error("status.json is not in the expected form");
  }
  return value;
}

async function get(url) {
  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
  return { text: await response.text(), saved: response.headers.get("x-financeradar-saved") === "1" };
}

/** Returns {rows, status, saved, warnings}. status is null if only it failed. */
export async function loadData() {
  const [history, status] = await Promise.allSettled([get(HISTORY_URL), get(STATUS_URL)]);
  if (history.status === "rejected") throw history.reason;
  const warnings = [];
  const { rows, skipped } = toRows(history.value.text);
  if (skipped) warnings.push(`${skipped} malformed row(s) in history.csv were skipped.`);
  let parsed = null;
  try {
    if (status.status === "rejected") throw status.reason;
    parsed = toStatus(JSON.parse(status.value.text));
  } catch (error) {
    warnings.push(`Run status is unavailable (${error.message}).`);
  }
  return { rows, status: parsed, warnings, saved: history.value.saved || (status.value?.saved ?? false) };
}
