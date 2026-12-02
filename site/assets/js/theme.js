// Runs before first paint so the chosen theme never flashes.
(function () {
  // Move anything saved under the project's earlier name, once.
  try {
    [["financeradar.theme", "careeralpha.theme"], ["financeradar.shortlist.v1", "careeralpha.shortlist.v1"]].forEach(function (pair) {
      var old = localStorage.getItem(pair[0]);
      if (old === null || localStorage.getItem(pair[1]) !== null) return;
      localStorage.setItem(pair[1], old);
      localStorage.removeItem(pair[0]);
    });
  } catch (e) { /* storage blocked */ }
  var saved = null;
  try { saved = localStorage.getItem("careeralpha.theme"); } catch (e) { /* storage blocked */ }
  var dark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.dataset.theme = saved === "light" || saved === "dark" ? saved : dark ? "dark" : "light";
})();
