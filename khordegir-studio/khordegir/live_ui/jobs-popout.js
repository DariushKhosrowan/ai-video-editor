/* Exports & Uploads in a window of its own. In the desktop app the app opens it (desktop/lib/jobswindow.js); in a
   browser this opens /jobs as a pop-out (window.open) — Export → Exports & Uploads…, and by itself when an export or
   upload starts (when the browser allows a pop-up then; else a small chip offers it). The pop-out talks to the
   Studio server directly, so it keeps working when this tab is closed, as long as the Studio server runs. */
(function () {
  "use strict";
  const FEATURES = "popup=yes,width=820,height=640";
  let win = null, known = null, chip = null;
  function open(focus) {
    if (window.khordegirDesktop && window.khordegirDesktop.openJobsWindow) { window.khordegirDesktop.openJobsWindow(); return true; }
    try {
      if (win && !win.closed) { if (focus) win.focus(); return true; }
      win = window.open("/jobs", "khordegir-jobs", FEATURES);
      if (win) { if (chip) chip.remove(); chip = null; return true; }
    } catch (_) { win = null; }
    return false;
  }
  function offer() {
    if (chip) return;
    chip = document.createElement("button");
    chip.type = "button"; chip.className = "btn jobs-popout-chip";
    chip.textContent = "Exports & Uploads ↗";
    chip.title = "Open the Exports & Uploads window (keeps working when this tab is closed)";
    chip.style.cssText = "position:fixed;right:16px;bottom:16px;z-index:9000";
    chip.addEventListener("click", () => open(true));
    document.body.appendChild(chip);
  }
  // a new export / upload started: open it (the desktop app does this itself)
  async function watch() {
    try {
      const r = await fetch("/live/jobs-window");
      const d = await r.json();
      const act = (d.jobs || []).filter((j) => j.state === "running" || j.state === "queued").map((j) => j.id);
      if (known && act.some((id) => !known.has(id)) && !window.khordegirDesktop) { if (!open(false)) offer(); }
      known = new Set(act.concat(known ? [...known] : []));
    } catch (_) { /* the server restarts: try again */ }
    setTimeout(watch, document.hidden ? 6000 : 3000);
  }
  window.khordegirJobsPopout = { open };
  setTimeout(watch, 1500);
})();
