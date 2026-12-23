/* Khordegir Studio — background setup banner.
   The live server installs what is missing (Python packages, offline dictionary, read-aloud voice, Chromium for
   Finish) in a background thread on start (autosetup.py). This polls GET /live/setup/status and shows a small banner:
   "Setting up offline dictionary… 40%", then "Ready" — and fires `khordegir:setup-ready` so the dictionary popup and
   Read drop their "not installed" caches and work without a restart. Retry: POST /live/setup/start. */
(function () {
  "use strict";
  if (typeof window === "undefined" || typeof fetch !== "function") return;
  let el = null, timer = 0, lastReady = {}, hideT = 0;
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  function banner() {
    if (el) return el;
    el = document.createElement("div");
    el.id = "setupBanner"; el.className = "setup-banner"; el.hidden = true; el.setAttribute("role", "status");
    el.setAttribute("data-feature", "studio.setup");
    el.style.cssText = "position:fixed;right:14px;bottom:14px;z-index:9999;max-width:420px;padding:8px 12px;border-radius:10px;" +
      "background:var(--k-toast-bg,rgba(20,24,32,.94));color:var(--k-toast-text,#e8eef6);font:13px/1.4 system-ui,sans-serif;box-shadow:0 4px 18px var(--k-shadow,rgba(0,0,0,.4))";
    el.addEventListener("click", (ev) => {
      const b = ev.target.closest("button"); if (!b) return;
      if (b.dataset.do === "retry") fetch("/live/setup/start", { method: "POST" }).then(() => poll(300)).catch(() => {});
      if (b.dataset.do === "hide") { el.hidden = true; el.dataset.dismissed = "1"; }
    });
    document.body.appendChild(el);
    return el;
  }
  function render(s) {
    const b = banner();
    if (!s || !s.message || b.dataset.dismissed) { b.hidden = true; return; }
    const bad = s.finished && !s.ready;
    const items = (s.items || []).filter((i) => !i.ok && i.state === "failed");
    b.innerHTML = `<b>${s.running ? "⏳" : bad ? "⚠️" : "✓"} ${esc(s.message)}</b>` +
      (s.running ? `<div style="height:4px;margin-top:6px;background:var(--k-progress-track,#334);border-radius:2px"><div style="height:4px;width:${+s.percent || 0}%;background:var(--k-progress,#4fc3f7);border-radius:2px"></div></div>` : "") +
      (bad ? items.map((i) => `<div style="margin-top:4px;opacity:.85">✗ ${esc(i.label)}${i.hint ? `<br><code style="font-size:11px;user-select:all">${esc(i.hint)}</code>` : ""}</div>`).join("") +
        `<div style="margin-top:6px"><button type="button" data-do="retry">Retry</button> <button type="button" data-do="hide">Hide</button></div>` : "");
    b.hidden = false;
    clearTimeout(hideT);
    if (s.ready) hideT = setTimeout(() => { b.hidden = true; }, 5000);
  }
  function announce(s) {
    const now = {};
    (s.items || []).forEach((i) => { now[i.key] = !!i.ok; });
    const fresh = Object.keys(now).filter((k) => now[k] && lastReady[k] === false);
    lastReady = now;
    if (fresh.length) window.dispatchEvent(new CustomEvent("khordegir:setup-ready", { detail: { items: fresh, status: s } }));
  }
  function poll(ms) {
    clearTimeout(timer);
    timer = setTimeout(() => {
      fetch("/live/setup/status", { cache: "no-store" }).then((r) => r.json()).then((s) => {
        window.khordegirSetup = s;
        announce(s); render(s);
        if (s.running || !s.finished) poll(1500); // finished: stop until a retry or a feature asks again
      }).catch(() => poll(5000));
    }, ms);
  }
  const start = () => poll(200);
  window.khordegirSetupPoll = start; // a feature that got "installing" restarts a stopped poll
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
