/* Floating panels — Export… (with its Upload + schedule step and its running job) floats over the Studio instead of
 * blocking it: no backdrop, dragged by its title bar, resized from its corner, kept on top of the page while every
 * click and key still reaches the rest of the Studio (record, flag, next slide, menus).
 *
 *   KhFloat.make(dialog, {key, handle, minButton, load, save, reopen, owns, label})  → a panel controller
 *     .show()      open it as a floating, non-modal panel (where it was last, its last size)
 *     .minimize()  collapse it to a chip in the bottom-left dock (live step, %, ETA; green/red when done/failed)
 *     .restore()   back from the chip (or reopen it after Close: the job kept running)
 *   Position, size and minimised state are kept in the prefs (``load`` / ``save``), so they survive a reopen and a
 *   Studio restart.
 *
 *   KhFloat.keyOwner(ev) → who gets a key pressed while focus is inside a floating panel: "dialog" for a text field /
 *     select, Tab / Escape, and Space / Enter / arrows on a control reached with the KEYBOARD (focus-visible);
 *     "app" for everything else — a button or checkbox you just CLICKED must not swallow Space / R / K (studio.js blurs
 *     it and runs the shortcut); null when focus is not in a floating panel.
 *
 * The dock (#floatDock) shows one chip per export / finish / upload job (job-panel.js fires "kh-job" on each update):
 * the step, %, ETA; it flashes green / red when a job ends while its panel is minimised or closed, and the desktop app
 * gets a system notification + the progress on its taskbar icon (khordegirDesktop.jobProgress / notify).
 * Pure helpers (clampRect, chipModel, progressSummary, keyOwner) are exported for node tests.
 */
(function (root) {
  "use strict";
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const TOP = 40;  // the menu bar stays reachable: a panel's title bar never goes under it

  function fmtTime(sec) {
    if (sec == null || !isFinite(sec)) return "";
    sec = Math.max(0, Math.round(sec));
    const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    return h ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}` : `${m}:${String(s).padStart(2, "0")}`;
  }

  /** A saved rectangle made to fit the window: never bigger than it, title bar always on screen. */
  function clampRect(r, vw, vh, min) {
    min = min || { w: 380, h: 220 };
    const out = {};
    const w = r && +r.w > 0 ? Math.max(Math.min(min.w, vw), Math.min(+r.w, vw)) : 0;
    const h = r && +r.h > 0 ? Math.max(Math.min(min.h, vh - TOP), Math.min(+r.h, vh - TOP)) : 0;
    // first time: a panel at the right that leaves the stage / prompter on the left in view; its height follows
    // its content until you resize it
    const ww = Math.round(w || Math.min(vw, Math.min(820, Math.max(min.w, vw * 0.6))));
    out.w = ww;
    if (h) out.h = Math.round(h);
    const x = r && isFinite(+r.x) && r.x !== null && r.x !== "" ? +r.x : vw - ww - 20;
    const y = r && isFinite(+r.y) && r.y !== null && r.y !== "" ? +r.y : TOP + 12;
    out.x = Math.round(Math.max(0, Math.min(x, vw - Math.min(ww, 160))));
    out.y = Math.round(Math.max(TOP, Math.min(y, vh - 48)));
    return out;
  }

  /** What a chip shows for a job ({job, m} from job-panel.js: m = JobPanel.model(job)). */
  function chipModel(job, m) {
    const run = (m.steps || []).find((s) => s.status === "running");
    const failed = (m.steps || []).find((s) => s.status === "failed");
    const ex = job.export || {};
    const name = ex.outName ? ex.outName : (job.title || "Job");
    const pub = !!ex.publish;
    const kind = pub ? "Export + upload" : ex.outName ? "Export" : "Job";
    const status = job.status === "done" ? "done" : job.status === "failed" ? "failed" : "running";
    const q = job.queue || {};
    const queued = status === "running" && !!(job.waiting || q.queued);
    const step = queued ? (q.position ? `Queued #${q.position}` : "Queued") : status === "done" ? "Done" : status === "failed" ? (job.stopped ? "Stopped" : "Failed") + (failed ? ": " + failed.label : "")
      : run ? run.label : "Starting…";
    const pct = Math.floor(m.overall || 0);
    const eta = status === "running" && m.eta != null ? fmtTime(m.eta) : "";
    const text = [kind + " " + name, step, status === "running" && !queued ? pct + "%" : "", eta && !queued ? "ETA " + eta : ""].filter(Boolean).join(" · ");
    // background: the upload runs in the background uploader — it does not hold back a restart / an update
    const background = status === "running" && !!q.background;
    return { id: job.id, kind, name, step, pct, eta: queued ? "" : eta, status, queued, text, background };
  }

  /** The taskbar: the running jobs' mean progress (0..1) and one line, or -1 when none runs. */
  function progressSummary(chips) {
    const run = chips.filter((c) => c.status === "running");
    if (!run.length) return { value: -1, text: "" };
    const v = run.reduce((a, c) => a + (c.pct || 0), 0) / run.length / 100;
    const text = run.length === 1 ? run[0].text : `${run.length} jobs · ${Math.floor(v * 100)}%`;
    return { value: Math.max(0, Math.min(1, v)), text };
  }

  const TYPING = (t) => {
    const tag = (t && t.tagName) || "";
    return (tag === "INPUT" && !/^(checkbox|radio|button|submit|reset|file)$/i.test(t.type || "")) || tag === "TEXTAREA" || tag === "SELECT" || !!(t && t.isContentEditable);
  };
  // was the focused control reached with the keyboard (Tab) or clicked? (:focus-visible is not reliable for a clicked
  // checkbox in every Chromium: tracked here — a pointer press marks "clicked" until the next Tab)
  let viaPointer = true;
  if (root.addEventListener) {
    root.addEventListener("pointerdown", () => { viaPointer = true; }, true);
    root.addEventListener("keydown", (ev) => { if (ev.key === "Tab") viaPointer = false; }, true);
  }
  function keyboardFocused(t) { return !!t && !viaPointer; }

  function keyOwner(ev) {
    const t = ev && ev.target;
    const dlg = t && t.closest ? t.closest("dialog.floating[open]") : null;
    if (!dlg || dlg.classList.contains("minimized")) return null;
    if (ev.key === "Tab" || ev.key === "Escape") return "dialog";
    if (TYPING(t)) return "dialog";
    if (ev.ctrlKey || ev.metaKey || ev.altKey) return "app";
    // the panel itself, its title, a label …: nothing there uses a key
    const ctl = /^(BUTTON|INPUT|SUMMARY|A)$/.test(t.tagName || "");
    const own = ev.key === " " || ev.key === "Enter" || (/^Arrow/.test(ev.key) && /^radio$/i.test(t.type || ""));
    return ctl && own && keyboardFocused(t) ? "dialog" : "app";
  }

  /** The key goes to the Studio: the control loses focus, and the click Space / Enter would still fire on it (a
   *  checkbox toggling, a button pressing) is swallowed. */
  function handOver(ev) {
    const t = ev && ev.target;
    if (!t || !t.blur) return;
    if ((ev.key === " " || ev.key === "Enter") && /^(BUTTON|INPUT|SUMMARY|A)$/.test(t.tagName || "")) {
      const stop = (e) => { if (e.target === t || (t.contains && t.contains(e.target))) { e.preventDefault(); e.stopImmediatePropagation(); } };
      const done = () => { root.removeEventListener("click", stop, true); root.removeEventListener("keyup", up, true); };
      const up = (e) => { if (e.key === ev.key) setTimeout(done, 0); };
      root.addEventListener("click", stop, true);
      root.addEventListener("keyup", up, true);
      setTimeout(done, 3000);
    }
    t.blur();
  }

  // ---------------------------------------------------------------- the dock + chips
  const panels = [];
  const jobs = new Map();  // job id -> {job, m, chip, dismissed, flash}
  let dock = null, lastProgress = null;
  const desk = () => root.khordegirDesktop || null;

  let items = null, fold = null;
  function ensureDock() {
    if (dock || typeof document === "undefined") return dock;
    dock = document.createElement("div");
    dock.id = "floatDock"; dock.className = "fl-dock"; dock.setAttribute("aria-label", "Minimised panels and running exports");
    dock.setAttribute("data-feature", "export.floating_chips");
    // a grip to drag the whole dock anywhere (double-click: back to its corner) and a fold that shrinks it to one dot
    dock.innerHTML = '<span class="fl-grip" title="Drag to move · double-click to put it back in the corner" aria-hidden="true">⠿</span>'
      + '<button type="button" class="fl-fold" title="Fold away / show again" aria-expanded="true">–</button><div class="fl-items"></div>';
    document.body.appendChild(dock);
    items = dock.querySelector(".fl-items"); fold = dock.querySelector(".fl-fold");
    let folded = false; try { folded = localStorage.getItem("kh.floatDock.folded") === "1"; } catch (_) {}
    const setFold = (on) => {
      dock.classList.toggle("folded", on); fold.setAttribute("aria-expanded", String(!on));
      const n = items.children.length; fold.textContent = on ? "▸ " + n : "–";
      try { localStorage.setItem("kh.floatDock.folded", on ? "1" : ""); } catch (_) {}
    };
    fold.onclick = () => setFold(!dock.classList.contains("folded"));
    dock._setFold = setFold; setFold(folded);
    movable(dock, "floatDock", dock.querySelector(".fl-grip"));
    return dock;
  }

  // ---------------------------------------------------------------- docks that move (also when folded / collapsed)
  /** Drag ``el`` (a fixed dock) by ``handle`` anywhere on screen; the place is remembered (localStorage kh.dock.<key>),
   *  kept on screen when the window or the dock changes size; double-click the handle: back to its own corner. */
  function movable(el, key, handle) {
    if (!el || !handle || el._movable) return;
    el._movable = true;
    const LSK = "kh.dock." + key;
    let pos = null;
    try { pos = JSON.parse(localStorage.getItem(LSK) || "null"); } catch (_) { pos = null; }
    const save = () => { try { if (pos) localStorage.setItem(LSK, JSON.stringify(pos)); else localStorage.removeItem(LSK); } catch (_) {} };
    function apply() {
      if (!pos) { el.style.left = el.style.top = el.style.right = el.style.bottom = ""; el.classList.remove("moved"); return; }
      const vw = root.innerWidth || 1280, vh = root.innerHeight || 800, w = el.offsetWidth || 160, h = el.offsetHeight || 40;
      const x = Math.max(0, Math.min(+pos.x || 0, vw - Math.min(w, vw)));
      const y = Math.max(TOP, Math.min(+pos.y || 0, vh - Math.min(h, vh - TOP) - 4));
      el.style.left = x + "px"; el.style.top = y + "px"; el.style.right = "auto"; el.style.bottom = "auto";
      el.classList.add("moved");
    }
    let drag = null;
    handle.addEventListener("pointerdown", (ev) => {
      if (ev.button !== 0 || (ev.target !== handle && ev.target.closest && ev.target.closest("button, input, select, a"))) return;
      const r = el.getBoundingClientRect();
      drag = { dx: ev.clientX - r.left, dy: ev.clientY - r.top, id: ev.pointerId, moved: false };
      try { handle.setPointerCapture(ev.pointerId); } catch (_) {}
      ev.preventDefault();
    });
    handle.addEventListener("pointermove", (ev) => {
      if (!drag || ev.pointerId !== drag.id) return;
      pos = { x: Math.round(ev.clientX - drag.dx), y: Math.round(ev.clientY - drag.dy) };
      drag.moved = true; el.classList.add("dragging"); apply();
    });
    const end = (ev) => { if (!drag || (ev && ev.pointerId !== drag.id)) return; const m = drag.moved; drag = null; el.classList.remove("dragging"); if (m) save(); };
    handle.addEventListener("pointerup", end); handle.addEventListener("pointercancel", end);
    handle.addEventListener("dblclick", (ev) => { if (ev.target.closest && ev.target.closest("button") && ev.target !== handle) return; pos = null; save(); apply(); });
    root.addEventListener("resize", apply);
    if (root.ResizeObserver) new root.ResizeObserver(() => { if (pos) apply(); }).observe(el);
    el._dockPlace = { apply, reset: () => { pos = null; save(); apply(); }, get: () => pos && Object.assign({}, pos) };
    apply();
  }

  // the Jobs dock (job-panel.js, bottom right) already shows every job's progress: while it is on screen the job chips
  // here would only repeat it (and cover the Studio's buttons), so they show only once you close it
  function jobDockOn() {
    const jd = typeof document !== "undefined" && document.getElementById("jobDock");
    return !!(jd && (!jd.hidden || jd.classList.contains("kh-yield")));
  }

  // the panels that show a job (the Export panel for the job it started last, the job's own window); the open one first
  function ownersOf(job) { return panels.filter((p) => p.opts.owns && p.opts.owns(job)).sort((a, b) => (b.dialog.open ? 1 : 0) - (a.dialog.open ? 1 : 0)); }
  function ownerOf(job) { return ownersOf(job)[0] || null; }
  const shown = (job) => ownersOf(job).some((p) => p.expanded());
  const important = (job) => !!(job && (job.export || (job.spec && job.spec.steps)));

  function renderDock() {
    if (!ensureDock()) return;
    const html = [];
    const jd = jobDockOn();
    panels.forEach((p) => {
      // a minimised panel gets its own chip unless one of its job chips stands for it (none while the Jobs dock shows)
      const mine = jd ? [] : [...jobs.values()].filter((x) => !x.dismissed && ownerOf(x.job) === p);
      if (p.minimized() && !mine.length) {
        html.push(`<button type="button" class="fl-chip panel" data-panel="${esc(p.key)}" title="Show ${esc(p.opts.label)} again">▣ ${esc(p.opts.label)}</button>`);
      }
    });
    const live = [...jobs.values()].filter((x) => !x.dismissed);
    const qp = panels.find((p) => p.key === "queue");
    if (root.KhJobs && live.length && !(qp && qp.dialog.open)) {
      const n = live.filter((x) => x.chip.status === "running").length, nq = live.filter((x) => x.chip.queued).length;
      html.push(`<button type="button" class="fl-chip panel fl-queue" data-queue="1" title="Every export / upload, its queue place — reorder, start now, pause, cancel, resume">☰ Jobs &amp; queue${n ? ` · ${n} running` : ""}${nq ? ` (${nq} queued)` : ""}</button>`);
    }
    const qOpen = !!(qp && qp.expanded());
    jobs.forEach((x) => {
      if (x.dismissed) return;
      if (qOpen && !ownersOf(x.job).some((p) => p.minimized())) return;  // the Jobs panel lists it (a minimised window keeps its chip)
      if (shown(x.job)) return;  // its panel shows it
      if (jd) return;            // the Jobs dock shows it
      const c = x.chip;
      html.push(`<span class="fl-chip job ${esc(c.status)}${x.flash ? " flash" : ""}" data-job="${esc(c.id)}">` +
        `<button type="button" class="fl-open" title="${esc(c.text)} — click to show" aria-label="${esc(c.text)}">` +
        `<b class="fl-ico">${c.status === "done" ? "✓" : c.status === "failed" ? "✗" : '<i class="fl-spin"></i>'}</b>` +
        `<span class="fl-name">${esc(c.kind)} ${esc(c.name)}</span><span class="fl-step">${esc(c.step)}</span>` +
        (c.status === "running" ? `<span class="fl-pct">${c.pct}%</span>` : "") + (c.eta ? `<span class="fl-eta">ETA ${esc(c.eta)}</span>` : "") +
        `<span class="fl-bar"><i style="width:${c.status === "running" ? c.pct : 100}%"></i></span></button>` +
        (c.status !== "running" ? '<button type="button" class="fl-x" title="Dismiss" aria-label="Dismiss">×</button>' : "") + "</span>");
    });
    const out = html.join("");
    dock.hidden = !html.length;
    // the same chips as last time (a job ticks once a second): no rebuild — a click that started on a chip must land
    // on that same chip (a rebuilt chip under the pointer swallowed the click: "Jobs & queue does nothing")
    if (items.__khHtml === out && items.childElementCount) { avoidSoon(); taskbar(); return; }
    items.__khHtml = out;
    items.innerHTML = out;
    if (dock._setFold) dock._setFold(dock.classList.contains("folded"));
    dock.querySelectorAll("[data-queue]").forEach((b) => { b.onclick = () => root.KhJobs && root.KhJobs.openQueue(); });
    dock.querySelectorAll("[data-panel]").forEach((b) => { b.onclick = () => { const p = panels.find((q) => q.key === b.dataset.panel); if (p) p.restore(); }; });
    dock.querySelectorAll("[data-job]").forEach((el) => {
      const x = jobs.get(el.dataset.job);
      el.querySelector(".fl-open").onclick = () => {
        if (x) x.flash = false;
        const own = x && ownerOf(x.job);
        if (own) own.restore(x.job);
        else if (root.KhJobs) root.KhJobs.open(x.job.id);
        else { const d = document.getElementById("jobDock"); if (d) { d.hidden = false; d.classList.remove("collapsed"); } }
        if (x && x.chip.status !== "running") x.dismissed = true;
        renderDock();
      };
      const xb = el.querySelector(".fl-x"); if (xb) xb.onclick = () => { if (x) x.dismissed = true; renderDock(); };
    });
    avoidSoon();
    taskbar();
  }

  function taskbar() {
    const s = progressSummary([...jobs.values()].map((x) => x.chip));
    const key = s.value.toFixed(3) + s.text;
    if (key === lastProgress) return;
    lastProgress = key;
    const d = desk();
    if (d && typeof d.jobProgress === "function") { try { d.jobProgress(s.value, s.text); } catch (_) {} }
  }

  function onJob(job, m) {
    if (!job || !job.id || !important(job)) return;
    const prev = jobs.get(job.id);
    const chip = chipModel(job, m);
    const x = prev || { dismissed: false, flash: false };
    const ended = prev && prev.chip.status === "running" && chip.status !== "running";
    if (prev && prev.chip.status !== "running" && chip.status === "running") x.dismissed = false;  // resumed
    x.job = job; x.m = m; x.chip = chip;
    if (ended) {
      if (!shown(job)) { x.flash = true; x.dismissed = false; }
    }
    jobs.set(job.id, x);
    renderDock();
  }

  /** Should a job's end raise a system notification? Yes when its panel is minimised / closed (or the page hidden). */
  function wantsNotice(job) {
    if (typeof document !== "undefined" && document.hidden) return true;
    return !shown(job);
  }

  function running() { return [...jobs.values()].filter((x) => x.chip.status === "running").map((x) => x.chip); }
  // the running jobs a restart / an update would cut off (not the uploads of the background uploader)
  function blocking() { return running().filter((c) => !c.background); }

  // ---------------------------------------------------------------- never on top of a panel's content
  /** Do two rectangles ({x, y, w, h}) overlap (by more than ``pad`` px)? Pure. */
  function overlaps(a, b, pad) {
    pad = pad || 0;
    return !!a && !!b && a.x < b.x + b.w - pad && b.x < a.x + a.w - pad && a.y < b.y + b.h - pad && b.y < a.y + a.h - pad;
  }
  /** Where a dock of size w×h goes so it covers none of ``rects`` (the open panels) and none of ``taken``: its own
   *  place first, then the four corners (bottom-left, bottom-right, top-right, top-left, under the menu bar). null when
   *  every spot is covered. Pure (node-tested). */
  function freeSpot(own, w, h, rects, vw, vh, taken) {
    const M = 16, all = (rects || []).concat(taken || []);
    const spots = [own, { x: M, y: vh - h - M }, { x: vw - w - M, y: vh - h - M }, { x: vw - w - M, y: TOP + 8 }, { x: M, y: TOP + 8 }];
    for (const s of spots) {
      if (!s) continue;
      const r = { x: Math.max(0, s.x), y: Math.max(TOP, s.y), w, h };
      if (!all.some((o) => overlaps(r, o, 2))) return r;
    }
    return null;
  }
  const rectOf = (el) => { const b = el.getBoundingClientRect(); return { x: b.left, y: b.top, w: b.width, h: b.height }; };
  /** The docks (the pill / chips bottom left, the Jobs dock bottom right, the pop-out chip) step out of the way of every
   *  open panel: to a free corner, or — the Jobs dock — down to its mini bar; when nothing is free they stay UNDER the
   *  panel (panels are above the docks), never on top of its fields. The Jobs dock steps aside completely while the
   *  Jobs panel is open (it would only repeat it) and folds to its mini bar while a panel is open. */
  let avoidTimer = 0;
  function avoidSoon() { if (typeof document === "undefined") return; clearTimeout(avoidTimer); avoidTimer = setTimeout(avoid, 30); }
  function avoid() {
    if (typeof document === "undefined") return;
    const vw = root.innerWidth || 1280, vh = root.innerHeight || 800;
    const open = panels.filter((p) => p.expanded());
    const rects = open.map((p) => rectOf(p.dialog)).filter((r) => r.w && r.h);
    const qp = panels.find((p) => p.key === "queue");
    const jd = document.getElementById("jobDock");
    if (jd) {
      jd.classList.toggle("kh-yield", !!(qp && qp.expanded()));
      // a panel is open: the Jobs dock shows only its mini bar (the panel has the details); back as it was after
      if (!open.length) delete jd.dataset.khUserOpen;   // you opened it with ▴ while a panel was open: stays open until they close
      jd.classList.toggle("kh-auto-mini", open.length > 0 && !jd.classList.contains("collapsed") && !jd.dataset.khUserOpen);
      const tg = jd.querySelector(".jp-toggle");
      if (tg) tg.textContent = jd.classList.contains("collapsed") || jd.classList.contains("kh-auto-mini") ? "▴" : "▾";
    }
    const taken = [];
    [document.getElementById("floatDock"), jd, document.querySelector(".jobs-popout-chip")].forEach((el) => {
      if (!el || el.hidden || el.classList.contains("kh-yield") || el.classList.contains("dragging")) return;
      // back to its own place first (its corner, or where you dragged it), then measure
      if (el.classList.contains("kh-avoid")) {
        el.classList.remove("kh-avoid");
        el.style.left = el.style.top = el.style.right = el.style.bottom = "";
        if (el._dockPlace) el._dockPlace.apply();
        else if (el.__khStyle != null) el.style.cssText = el.__khStyle;
      }
      const own = rectOf(el);
      if (!own.w) return;
      const hit = rects.some((r) => overlaps(own, r, 2)) || taken.some((r) => overlaps(own, r, 2));
      if (!hit) { taken.push(own); return; }
      const spot = freeSpot(null, own.w, own.h, rects, vw, vh, taken);
      if (!spot) return;  // nowhere free: it stays under the panel (the panel is above it)
      if (el.__khStyle == null && !el._dockPlace) el.__khStyle = el.style.cssText;
      el.classList.add("kh-avoid");
      el.style.left = spot.x + "px"; el.style.top = spot.y + "px"; el.style.right = "auto"; el.style.bottom = "auto";
      taken.push(spot);
    });
  }
  if (root.addEventListener) root.addEventListener("resize", avoidSoon);

  // the panel you touch comes to the front (Export over Jobs and back); at most 5 levels, all under the menus
  let stackN = 0;
  function front(p) {
    if (p._front === stackN && stackN) return;
    p._front = ++stackN;
    panels.slice().sort((a, b) => (a._front || 0) - (b._front || 0)).forEach((q, i, arr) => {
      q.dialog.style.setProperty("--fl-z", String(Math.max(0, 4 - (arr.length - 1 - i))));
    });
  }

  // docked to a side: the Studio (stage, prompter, controls) makes room for it instead of going under it
  function applyDockRoom() {
    if (typeof document === "undefined" || !document.body) return;
    const sides = { left: 0, right: 0 };
    panels.forEach((p) => { const d = p.docked(); if (d && p.expanded()) sides[d] = Math.max(sides[d], p.dialog.offsetWidth || 0); });
    const b = document.body, before = b.dataset.khDock || "";
    b.classList.toggle("kh-dock-r", !!sides.right); b.classList.toggle("kh-dock-l", !!sides.left);
    b.style.setProperty("--kh-dock-r", sides.right + "px"); b.style.setProperty("--kh-dock-l", sides.left + "px");
    const now = sides.left + ":" + sides.right;
    b.dataset.khDock = now;
    // the stage scales itself on a window resize: tell it the room changed
    if (now !== before) { try { root.dispatchEvent(new Event("kh-dock-room")); root.dispatchEvent(new Event("resize")); } catch (_) {} }
  }

  // ---------------------------------------------------------------- a panel
  function make(dlg, opts) {
    opts = Object.assign({ key: dlg.id, label: "Panel", load: () => ({}), save: () => {} }, opts || {});
    dlg.classList.add("floating");
    const handle = opts.handle || dlg.querySelector("header") || dlg;
    let st = Object.assign({}, opts.load() || {});
    const vw = () => root.innerWidth || 1280, vh = () => root.innerHeight || 800;
    const persist = () => { try { opts.save(Object.assign({}, st)); } catch (_) {} };

    function place() {
      if (st.dock === "left" || st.dock === "right") {  // docked: full height at one side, its own width
        const w = Math.round(Math.max(Math.min(360, vw()), Math.min(+st.dw || dockWidth(), vw() - 320)));
        dlg.style.left = (st.dock === "right" ? vw() - w : 0) + "px"; dlg.style.top = TOP + "px";
        dlg.style.width = w + "px"; dlg.style.height = vh() - TOP + "px"; dlg.style.maxHeight = vh() - TOP + "px";
        dlg.classList.add("docked"); dlg.classList.toggle("docked-left", st.dock === "left"); dlg.classList.toggle("docked-right", st.dock === "right");
      } else {
        dlg.classList.remove("docked", "docked-left", "docked-right");
        const r = clampRect(st, vw(), vh());
        dlg.style.left = r.x + "px"; dlg.style.top = r.y + "px";
        dlg.style.width = r.w ? r.w + "px" : ""; dlg.style.height = r.h ? r.h + "px" : "";
        dlg.style.maxHeight = Math.max(200, vh() - r.y - 8) + "px";  // its bottom edge (and resize corner) stays on screen
      }
      syncDockBtn();
      applyDockRoom(); avoidSoon();
    }
    const dockWidth = () => Math.round(Math.min(opts.dockWidth || 460, Math.max(360, vw() * 0.34)));
    // the ⇥ button: Float → Dock right → Dock left → Float (the Studio makes room for a docked panel)
    const NEXT = { "": "right", right: "left", left: "" };
    const wb = handle.querySelector(".ex-wbtns");
    let dockBtn = null;
    if (wb && opts.dockable !== false) {
      dockBtn = document.createElement("button");
      dockBtn.type = "button"; dockBtn.className = "ex-x fl-dockbtn";
      wb.insertBefore(dockBtn, wb.firstChild);
      dockBtn.onclick = () => p.dock(NEXT[st.dock || ""]);
    }
    function syncDockBtn() {
      if (!dockBtn) return;
      const nx = NEXT[st.dock || ""];
      dockBtn.textContent = st.dock === "right" ? "⇤" : st.dock === "left" ? "❐" : "⇥";
      const t = nx === "right" ? "Dock to the right side — the stage makes room, nothing is covered" : nx === "left" ? "Dock to the left side" : "Float again (drag it anywhere)";
      dockBtn.title = t; dockBtn.setAttribute("aria-label", t); dockBtn.dataset.next = nx || "float";
    }
    const p = {
      key: opts.key, opts, dialog: dlg,
      minimized: () => dlg.open && dlg.classList.contains("minimized"),
      expanded: () => dlg.open && !dlg.classList.contains("minimized"),
      state: () => Object.assign({}, st),
      docked: () => (st.dock === "left" || st.dock === "right" ? st.dock : ""),
      /** Dock it to a side ("left" / "right") or float it again ("" / null); remembered like its place. */
      dock(side) {
        side = side === "left" || side === "right" ? side : "";
        if (side && !st.dock && dlg.offsetWidth) st.fw = dlg.offsetWidth;   // its floating width, for later
        st.dock = side;
        if (!side && st.fw) st.w = st.fw;
        persist();
        if (dlg.open) place();
        applyDockRoom();
      },
      front: () => front(p),
      /** On top of every other open panel? (J / Jobs ↗ bring a covered panel forward instead of closing it) */
      isFront: () => !panels.some((q) => q !== p && q.expanded() && (q._front || 0) > (p._front || 0)),
      show() {
        const was = p.expanded();
        if (!dlg.open) dlg.show();
        dlg.classList.remove("minimized");
        place();
        // show() would focus its first button (Minimise): Space would then press it. The panel itself takes the focus
        // (Tab goes on into it); every Studio key still works until you click or Tab into a control.
        if (!was) { dlg.tabIndex = -1; try { dlg.focus({ preventScroll: true }); } catch (_) {} }
        if (st.min) { st.min = false; persist(); }
        front(p);
        renderDock(); applyDockRoom(); avoidSoon();
      },
      minimize() {
        if (!dlg.open) return;
        if (dlg.contains(document.activeElement)) document.activeElement.blur();  // keys go back to the Studio
        dlg.classList.add("minimized");
        st.min = true; persist();
        jobs.forEach((x) => { if (ownersOf(x.job).includes(p)) x.dismissed = false; });
        renderDock(); applyDockRoom(); avoidSoon();
        if (opts.onMinimize) opts.onMinimize();
      },
      restore(job) {
        if (!dlg.open) { if (opts.reopen) opts.reopen(job); else p.show(); }
        else p.show();
        if (opts.onRestore) opts.onRestore(job);
      },
      reset() { st = {}; persist(); if (dlg.open) place(); },
    };
    panels.push(p);

    if (opts.minButton) opts.minButton.onclick = () => p.minimize();
    dlg.addEventListener("close", () => { dlg.classList.remove("minimized"); if (st.min) { st.min = false; persist(); } renderDock(); applyDockRoom(); avoidSoon(); });
    // Esc inside the panel closes THIS panel (a non-modal dialog does not do that by itself) — never the job, which
    // keeps running; an open <details> / menu inside it is not a reason to keep it (one Esc, one panel)
    dlg.addEventListener("keydown", (ev) => { if (ev.key === "Escape" && !ev.defaultPrevented) { ev.preventDefault(); ev.stopPropagation(); dlg.close(); } });
    // docked: drag its inner edge to make it wider / narrower
    const edge = document.createElement("div");
    edge.className = "fl-edge"; edge.title = "Drag to make it wider or narrower"; edge.setAttribute("aria-hidden", "true");
    dlg.appendChild(edge);
    let ed = null;
    edge.addEventListener("pointerdown", (ev) => { if (!st.dock || ev.button !== 0) return; ed = { id: ev.pointerId }; try { edge.setPointerCapture(ev.pointerId); } catch (_) {} ev.preventDefault(); });
    edge.addEventListener("pointermove", (ev) => {
      if (!ed || ev.pointerId !== ed.id) return;
      st.dw = Math.round(st.dock === "right" ? vw() - ev.clientX : ev.clientX);
      place();
    });
    const edEnd = (ev) => { if (!ed || ev.pointerId !== ed.id) return; ed = null; persist(); };
    edge.addEventListener("pointerup", edEnd); edge.addEventListener("pointercancel", edEnd);
    // the panel you click / Tab into comes to the front
    dlg.addEventListener("pointerdown", () => front(p), true);
    dlg.addEventListener("focusin", () => front(p));

    // drag by the title bar
    let drag = null;
    handle.addEventListener("pointerdown", (ev) => {
      if (ev.button !== 0 || (ev.target.closest && ev.target.closest("button, input, select, textarea, a"))) return;
      const r = dlg.getBoundingClientRect();
      drag = { dx: ev.clientX - r.left, dy: ev.clientY - r.top, id: ev.pointerId, docked: !!st.dock, sx: ev.clientX, sy: ev.clientY };
      try { handle.setPointerCapture(ev.pointerId); } catch (_) {}
      // preventDefault below keeps the focus where it was: the panel takes it, so Esc closes THIS panel
      if (!dlg.contains(document.activeElement)) { dlg.tabIndex = -1; try { dlg.focus({ preventScroll: true }); } catch (_) {} }
      handle.classList.add("dragging");
      ev.preventDefault();
    });
    handle.addEventListener("pointermove", (ev) => {
      if (!drag || ev.pointerId !== drag.id) return;
      if (drag.docked) {  // pulled off its side: it floats again, at its floating size, under the pointer
        if (Math.abs(ev.clientX - drag.sx) + Math.abs(ev.clientY - drag.sy) < 12) return;
        drag.docked = false;
        const fw = st.fw || Math.min(820, dlg.offsetWidth);
        st.dock = ""; st.w = fw; st.h = Math.min(st.h || vh() * 0.8, vh() - TOP - 20);
        drag.dx = Math.min(drag.dx, fw - 60);
        place(); applyDockRoom();
      }
      const r = clampRect({ x: ev.clientX - drag.dx, y: ev.clientY - drag.dy, w: dlg.offsetWidth, h: st.h }, vw(), vh());
      dlg.style.left = r.x + "px"; dlg.style.top = r.y + "px";
      st.x = r.x; st.y = r.y;
      dlg.style.maxHeight = Math.max(200, vh() - r.y - 8) + "px";
      avoidSoon();
    });
    const endDrag = (ev) => {
      if (!drag || (ev && ev.pointerId !== drag.id)) return;
      drag = null; handle.classList.remove("dragging"); persist();
    };
    handle.addEventListener("pointerup", endDrag); handle.addEventListener("pointercancel", endDrag);
    handle.addEventListener("dblclick", (ev) => { if (!(ev.target.closest && ev.target.closest("button"))) p.minimize(); });

    // resize from the corner (CSS resize): remembered only when YOU resized it, never the content growing
    let sizing = false;
    dlg.addEventListener("pointerdown", (ev) => {
      const r = dlg.getBoundingClientRect();
      sizing = ev.clientX > r.right - 22 && ev.clientY > r.bottom - 22;
    });
    let sizeTimer = 0;
    const keepSize = () => {
      if (!dlg.open || dlg.classList.contains("minimized") || !dlg.offsetWidth) return;
      if (st.dock) {  // docked: only its width is yours; the Studio makes room for it
        if (st.dw === dlg.offsetWidth) return;
        st.dw = dlg.offsetWidth; persist(); place(); return;
      }
      if (st.w === dlg.offsetWidth && st.h === dlg.offsetHeight) return;
      st.w = dlg.offsetWidth; st.h = dlg.offsetHeight; persist(); avoidSoon();
    };
    // the browser's own resizer may keep the pointer up to itself: the size is also taken while it changes
    if (root.ResizeObserver) new root.ResizeObserver(() => { if (sizing) { clearTimeout(sizeTimer); sizeTimer = setTimeout(keepSize, 250); } }).observe(dlg);
    root.addEventListener("pointerup", () => { if (sizing) { sizing = false; keepSize(); } });
    root.addEventListener("resize", () => { if (dlg.open) place(); });
    return p;
  }

  const api = { make, movable, jobDockOn, overlaps, freeSpot, avoid, front, keyOwner, handOver, _setPointer: (v) => { viaPointer = !!v; }, clampRect, chipModel, progressSummary, fmtTime, onJob, wantsNotice, running, blocking, renderDock, panels, jobs };
  root.KhFloat = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  if (typeof document !== "undefined" && document.addEventListener) {
    document.addEventListener("kh-job", (ev) => { const d = ev.detail || {}; onJob(d.job, d.model); });
    const init = () => { if (ensureDock()) dock.hidden = true; };  // there from the start (empty, hidden)
    if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
  }
})(typeof window !== "undefined" ? window : globalThis);
