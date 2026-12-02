// Small accessible bar charts in plain HTML. Every mark can be hovered or
// focused for a tooltip, and every chart has a table of the same numbers.
import { el, num } from "./ui.js";

const isDemo = () => document.body.classList.contains("demo");

let tip;
function tooltip() {
  if (!tip) {
    tip = el("div", { class: "tooltip", role: "tooltip", id: "chart-tooltip", hidden: true });
    document.body.append(tip);
    const hide = () => { tip.hidden = true; };
    window.addEventListener("scroll", hide, { passive: true });
    document.addEventListener("keydown", (e) => { if (e.key === "Escape") hide(); });
  }
  return tip;
}

/** Make `mark` focusable and show `lines` in a tooltip on hover, focus or tap. */
export function hint(mark, name, lines) {
  const title = isDemo() ? `Synthetic · ${name}` : name;
  mark.tabIndex = 0;
  mark.setAttribute("role", "img");
  mark.setAttribute("aria-label", `${title}: ${lines.join(", ")}`);
  const show = (x, y) => {
    const box = tooltip();
    box.replaceChildren(el("strong", { text: title }), ...lines.map((l) => el("span", { text: l })));
    box.hidden = false;
    const width = box.offsetWidth;
    box.style.left = `${Math.max(8, Math.min(x - width / 2, document.documentElement.clientWidth - width - 8))}px`;
    box.style.top = `${Math.max(8, y - box.offsetHeight - 10)}px`;
  };
  const above = () => { const r = mark.getBoundingClientRect(); show(r.left + r.width / 2, r.top); };
  mark.addEventListener("pointermove", (e) => show(e.clientX, e.clientY));
  mark.addEventListener("pointerleave", () => { tooltip().hidden = true; });
  mark.addEventListener("focus", above);
  mark.addEventListener("click", above);
  mark.addEventListener("blur", () => { tooltip().hidden = true; });
  return mark;
}

export const legend = (items) => el("ul", { class: "legend" },
  ...items.map(([kind, label]) => el("li", {}, el("span", { class: `key ${kind}`, "aria-hidden": "true" }), label)));

export function dataTable(caption, header, rows) {
  const prefix = isDemo() ? "Synthetic: " : "";
  return el("details", { class: "data-table" }, el("summary", { text: isDemo() ? "View synthetic data table" : "View data table" }),
    el("div", { class: "table-wrap" }, el("table", { class: "table" },
      el("caption", { class: "visually-hidden", text: prefix + caption }),
      el("thead", {}, el("tr", {}, ...header.map((h, i) => el("th", { scope: "col", class: i ? "num" : "", text: h })))),
      el("tbody", {}, ...rows.map((r) => el("tr", {}, el("th", { scope: "row", text: r[0] }), ...r.slice(1).map((v) => el("td", { class: "num", text: v }))))))));
}

/** A round axis maximum and its tick values. */
export function scale(max) {
  if (max <= 0) return { top: 1, ticks: [0, 1] };
  const raw = max / 4;
  const power = 10 ** Math.floor(Math.log10(raw || 1));
  const step = Math.max(1, [1, 2, 5, 10].map((m) => m * power).find((s) => s >= raw));
  const top = Math.ceil(max / step) * step;
  return { top, ticks: Array.from({ length: top / step + 1 }, (_, i) => i * step) };
}

/**
 * Columns side by side per category. `groups` is [{label, short, values|null,
 * gap}] and `series` is [[kind, name]]. A group without values is drawn as an
 * explicit gap, never as zero.
 */
export function columnChart(groups, series, caption) {
  const { top, ticks } = scale(Math.max(0, ...groups.flatMap((g) => g.values ?? [])));
  const every = Math.ceil(groups.length / 8);
  const plot = el("div", { class: "plot" },
    el("div", { class: "grid", "aria-hidden": "true" }, ...ticks.map((t) => {
      const line = el("span", { class: "gridline" }, el("span", { class: "tick", text: num(t) }));
      line.style.bottom = `${(t / top) * 100}%`;
      return line;
    })),
    el("div", { class: "groups" }, ...groups.map((g, i) => {
      const area = el("div", { class: "bars" });
      if (!g.values) {
        area.classList.add("gap");
        area.append(el("span", { class: "gap-label", text: g.gap }));
        hint(area, g.label, [g.gap]);
      } else {
        area.append(...g.values.map((v, s) => {
          const bar = el("span", { class: `bar ${series[s][0]}` });
          bar.style.height = `${(v / top) * 100}%`;
          if (v === 0) bar.classList.add("zero");
          return bar;
        }));
        hint(area, g.label, g.values.map((v, s) => `${series[s][1]}: ${num(v)}`));
      }
      return el("div", { class: "group" }, area, el("span", { class: "x-label", "aria-hidden": "true", text: i % every === 0 ? g.short : "" }));
    })));
  const scroller = el("div", { class: "chart-scroll", role: "group", "aria-label": caption }, plot);
  plot.style.minWidth = `${groups.length * 22 + 48}px`;
  // On narrow screens a long series scrolls; start at the most recent dates.
  requestAnimationFrame(() => { scroller.scrollLeft = scroller.scrollWidth; });
  return el("div", { class: "chart" }, series.length > 1 ? legend(series) : null, scroller);
}

/** Horizontal bars split into finance-related and other postings. */
export function rankedBars(items, rank, caption) {
  const max = Math.max(1, ...items.map((i) => (rank === "role" ? i.role : i.all)));
  const list = el("ol", { class: "ranked", "aria-label": caption }, ...items.map((item) => {
    const track = el("span", { class: "track" });
    const parts = rank === "role" ? [["role", item.role]] : [["role", item.role], ["other", item.all - item.role]];
    for (const [kind, value] of parts) {
      if (!value) continue;
      const segment = el("span", { class: `segment ${kind}` });
      segment.style.width = `${(value / max) * 100}%`;
      track.append(segment);
    }
    const row = el("div", { class: "ranked-row" },
      el("span", { class: "ranked-label", text: item.label }), track,
      el("span", { class: "ranked-value num", text: num(rank === "role" ? item.role : item.all) }));
    hint(row, item.label, [`Open postings: ${num(item.all)}`, `Finance-related: ${num(item.role)}`]);
    return el("li", {}, row);
  }));
  return el("div", { class: "chart" }, rank === "role" ? null : legend([["role", "Finance-related"], ["other", "Other roles"]]), list);
}

/** One whole split into two labelled parts. */
export function shareBar(parts, caption) {
  const total = parts.reduce((sum, p) => sum + p.value, 0);
  const bar = el("div", { class: "split", role: "group", "aria-label": caption }, ...parts.filter((p) => p.value).map((p) => {
    const segment = el("span", { class: `segment ${p.kind}` });
    segment.style.flexGrow = String(p.value);
    return hint(segment, p.label, [`${num(p.value)} of ${num(total)} postings`, `${((p.value / total) * 100).toFixed(1)}%`]);
  }));
  return el("div", { class: "chart" }, legend(parts.map((p) => [p.kind, `${p.label}: ${num(p.value)}`])), bar);
}
