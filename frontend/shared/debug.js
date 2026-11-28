// Debug panel: shows how this page was reached and what is stored where.
function renderDebugPanel(fromPageCache) {
  document.querySelector(".debug-panel")?.remove();

  const navType = performance.getEntriesByType("navigation")[0]?.type ?? "unknown";
  const rows = [
    ["Arrived by", fromPageCache ? "back_forward (restored from page cache)" : navType],
    ["URL", location.href],
    ["Query string", location.search || "(none)"],
    ["sessionStorage", JSON.stringify({ ...sessionStorage })],
    ["localStorage", JSON.stringify({ ...localStorage })],
    ["Cookies visible to JS", document.cookie || "(none)"],
    ["History entries in this tab", history.length],
  ];

  const panel = document.createElement("aside");
  panel.className = "debug-panel";
  const list = document.createElement("dl");
  for (const [label, value] of rows) {
    const term = document.createElement("dt");
    term.textContent = label;
    const detail = document.createElement("dd");
    detail.textContent = value;
    list.append(term, detail);
  }
  panel.append(list);
  document.body.append(panel);
}

window.addEventListener("pageshow", (event) => renderDebugPanel(event.persisted));
