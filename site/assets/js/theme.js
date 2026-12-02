// Runs before first paint so the chosen theme never flashes.
(function () {
  var saved = null;
  try { saved = localStorage.getItem("financeradar.theme"); } catch (e) { /* storage blocked */ }
  var dark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.dataset.theme = saved === "light" || saved === "dark" ? saved : dark ? "dark" : "light";
})();
