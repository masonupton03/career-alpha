// SYNTHETIC demonstration fixture for market.html?demo=1 only.
// Generated in memory; never written to data/, never counted as a collection.

export function syntheticData() {
  let seed = 7;
  const random = () => (seed = (seed * 48271) % 2147483647) / 2147483647;
  const pick = (list) => list[Math.floor(random() ** 1.6 * list.length)];
  const employers = ["Demo Employer A", "Demo Employer B", "Demo Employer C", "Demo Employer D", "Demo Employer E", "Demo Employer F"];
  const places = ["Demo City North", "Demo City South", "Demo City East", "Demo City West", "Demo Remote", "Demo Harbor", "Demo Hills"];
  const date = (n) => new Date(Date.UTC(2000, 0, 1) + n * 86400000).toISOString().slice(0, 10);
  const days = 28;
  const rows = [];
  const add = (first) => {
    const lasts = 1 + Math.floor(random() ** 2 * 30);
    const removed = first + lasts < days && random() < 0.85 ? first + lasts : null;
    rows.push({
      posting_id: `demo:${rows.length}`, source: "demo", employer: pick(employers), title: `Synthetic posting ${rows.length}`,
      location: pick(places), department: "", posted_date: "", url: "", in_role: random() < 0.22, first_run: first === 0,
      first_seen: date(first), last_seen: date(removed === null ? days - 1 : removed - 1),
      status: removed === null ? "open" : "removed", removed_date: removed === null ? "" : date(removed),
    });
  };
  for (let i = 0; i < 240; i++) add(0);
  for (let day = 1; day < days; day++) {
    const count = 6 + Math.floor(random() * 14);
    for (let i = 0; i < count; i++) add(day);
  }
  return { rows, warnings: [], saved: false, status: { run_time: `${date(days - 1)}T12:00:00Z`, first_run_date: date(0), days_with_success: days, sources: [] } };
}
