/* Exports & Uploads — the Jobs window (desktop: its own BrowserWindow; browser: the Studio's pop-out).
   Polls GET /live/jobs-window (the expanded rows also get their log tail) and updates each row in place: a row is
   built once per job and only the parts that changed are written, so a busy list never re-renders. */
(function () {
  "use strict";
  const $ = (s, el) => (el || document).querySelector(s);
  const $$ = (s, el) => Array.from((el || document).querySelectorAll(s));
  const desk = window.khordegirJobs || null;          // desktop bridge (preload-jobs.js), absent in a browser
  const LS = "khordegir_jobs_window";
  const st = Object.assign({ density: "compact", filter: "all", expanded: [] }, (() => { try { return JSON.parse(localStorage.getItem(LS) || "{}"); } catch (_) { return {}; } })());
  const expanded = new Set(st.expanded || []);
  const save = () => { try { localStorage.setItem(LS, JSON.stringify({ density: st.density, filter: st.filter, expanded: [...expanded].slice(-60) })); } catch (_) {} };
  const rows = new Map();     // id → {el, data, sig}
  let last = null, polling = null, failures = 0, firstLoad = true;

  const ICON = {
    export: '<svg viewBox="0 0 16 16"><rect x="1.5" y="3" width="13" height="10" rx="2" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M6.5 6v4l3.5-2z" fill="currentColor"/></svg>',
    upload: '<svg viewBox="0 0 16 16"><path d="M4.5 12.5h7.2a3 3 0 0 0 .3-6 4 4 0 0 0-7.7-1A3.3 3.3 0 0 0 4.5 12.5z" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8 11V7.2M6.3 8.7L8 7l1.7 1.7" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/></svg>',
  };
  const STATE = { running: "running", queued: "queued", waiting: "waiting", paused: "paused", done: "done", failed: "failed", stopped: "stopped", cancelled: "cancelled" };
  const FILTERS = ["all", "running", "queued", "paused", "done", "failed"];
  // a job waiting for the charger (Export when plugged in) is listed under Queued
  const group = (s) => (s === "stopped" || s === "cancelled" ? "failed" : s === "waiting" ? "queued" : s);

  // ---------------------------------------------------------------- formatting
  function fmtDur(sec) {
    if (sec == null || !isFinite(sec)) return "";
    sec = Math.max(0, Math.round(sec));
    const h = Math.floor(sec / 3600), m = Math.floor((sec % 3600) / 60), s = sec % 60;
    return h ? `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}` : `${m}:${String(s).padStart(2, "0")}`;
  }
  function fmtBytes(b) {
    if (b == null || !isFinite(b)) return "";
    const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0; b = Number(b);
    while (b >= 1024 && i < u.length - 1) { b /= 1024; i += 1; }
    return `${b.toFixed(b >= 100 || i === 0 ? 0 : 1)} ${u[i]}`;
  }
  function fmtSpeed(sp) {
    if (!sp || !sp.rate) return "";
    if (/B\/s/.test(sp.unit || "")) return fmtBytes(sp.rate) + "/s";
    if (sp.unit === "fps") return `${sp.rate.toFixed(sp.rate >= 10 ? 0 : 1)} fps`;
    return `${Number(sp.rate).toFixed(1)} ${sp.unit || ""}`.trim();
  }
  const when = (t) => (t ? new Date(t * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : "");
  const base = (p) => String(p || "").split(/[\\/]/).pop();

  // ---------------------------------------------------------------- server
  async function api(url, body) {
    const r = await fetch(url, body ? { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) } : {});
    const j = await r.json().catch(() => ({}));
    if (!r.ok || j.error) throw new Error(j.error || `HTTP ${r.status}`);
    return j;
  }
  async function poll() {
    clearTimeout(polling);
    try {
      const det = [...expanded].filter((id) => rows.has(id) || firstLoad).join(",");
      const d = await api(`/live/jobs-window?detail=${encodeURIComponent(det)}`);
      failures = 0; firstLoad = false;
      $("#conn").classList.remove("off"); $("#conn").title = "Connected to the Studio server";
      render(d);
      if (desk && desk.report) desk.report(d);  // the app: inhibitor, tray tooltip, auto-open (also polled by main)
    } catch (e) {
      failures += 1;
      $("#conn").classList.add("off"); $("#conn").title = "The Studio server does not answer: " + e.message;
      $("#sub").textContent = failures > 2 ? "The Studio server does not answer — jobs in the background workers keep going; reconnecting…" : $("#sub").textContent;
    }
    polling = setTimeout(poll, document.hidden ? 3000 : (last && last.active ? 1000 : 2000));
  }
  document.addEventListener("visibilitychange", () => { if (!document.hidden) poll(); });

  // ---------------------------------------------------------------- render
  function render(d) {
    last = d;
    const jobs = d.jobs || [];
    const c = d.counts || {};
    for (const k of ["running", "queued", "waiting", "paused", "done", "failed"]) setText($(`#summary [data-k="${k}"] b`), String(c[k] || 0));
    $('#summary [data-k="paused"]').hidden = !(c.paused > 0);
    $('#summary [data-k="waiting"]').hidden = !(c.waiting > 0);
    const pw = d.power || {};
    setText($("#power"), pw.state === "battery" ? `🔋 On battery${pw.battery != null ? " " + pw.battery + "%" : ""}` : pw.state === "ac" ? "🔌 Plugged in" : "");
    $("#power").hidden = !(pw.state === "battery" || (pw.state === "ac" && c.waiting > 0));
    $("#pauseAll").hidden = !d.active;
    $("#resumeAll").hidden = !(c.paused > 0);
    setText($("#totalEta"), d.eta ? `≈ ${fmtDur(d.eta)} left` : (d.active ? "working…" : "idle"));
    const counts = { all: jobs.length, running: c.running || 0, queued: (c.queued || 0) + (c.waiting || 0), paused: c.paused || 0, done: c.done || 0, failed: c.failed || 0 };
    for (const b of $$("#tabs button")) setText($("i", b), String(counts[b.dataset.f] || 0));
    setText($("#sub"), d.active ? `${d.active} job${d.active > 1 ? "s" : ""} in progress — safe to close the Studio window; exports and uploads run in the background workers`
      : c.waiting ? `${c.waiting} waiting for power — ${c.waiting > 1 ? "they start" : "it starts"} by itself when the charger is connected (also after closing the app)`
      : c.paused ? `${c.paused} paused — press Resume any time (also after a restart): it continues from where it stopped`
      : jobs.length ? "Nothing running. Finished jobs stay here until you dismiss them." : "Nothing running.");
    document.title = d.active ? `${headline(jobs)} — Exports & Uploads` : "Exports & Uploads — Khordegir Studio";
    const seen = new Set();
    const list = $("#list");
    jobs.forEach((j, i) => {
      seen.add(j.id);
      let r = rows.get(j.id);
      if (!r) { r = { el: makeRow(j), sig: {} }; rows.set(j.id, r); }
      if (list.children[i] !== r.el) list.insertBefore(r.el, list.children[i] || null);
      update(r, j);
    });
    for (const [id, r] of rows) if (!seen.has(id)) { r.el.remove(); rows.delete(id); }
    applyFilter();
    renderAfter(d.afterJobs);
  }
  function headline(jobs) {
    const r = jobs.find((j) => j.state === "running") || jobs.find((j) => j.state === "queued");
    if (!r) return "Idle";
    return `${r.kind === "upload" ? "Uploading" : "Exporting"} ${r.out || r.title} — ${Math.floor(r.pct || 0)}%`;
  }
  const setText = (el, t) => { if (el && el.textContent !== t) el.textContent = t; };
  const setAttr = (el, k, v) => { if (el && el.getAttribute(k) !== v) el.setAttribute(k, v); };

  function makeRow(j) {
    const el = $("#rowTpl").content.firstElementChild.cloneNode(true);
    el.dataset.id = j.id;
    el.addEventListener("click", (e) => {
      if (e.target.closest("button:not(.chev), a, pre, select, input")) return;
      if (e.target.closest(".job-more") && !e.target.closest(".chev")) return;
      toggle(j.id);
    });
    $(".q-stop", el).addEventListener("click", () => act(rows.get(j.id).data, "stop"));
    $(".q-retry", el).addEventListener("click", () => act(rows.get(j.id).data, "retry"));
    $(".q-pause", el).addEventListener("click", () => act(rows.get(j.id).data, "pause"));
    $(".q-resume", el).addEventListener("click", () => act(rows.get(j.id).data, "resume"));
    $(".q-now", el).addEventListener("click", () => act(rows.get(j.id).data, "start-now"));
    $(".q-cancel", el).addEventListener("click", () => act(rows.get(j.id).data, "cancel"));
    if (expanded.has(j.id)) el.setAttribute("aria-expanded", "true");
    return el;
  }

  function update(r, j) {
    const el = r.el, s = r.sig;
    r.data = j;
    const state = STATE[j.state] || "running";
    setAttr(el, "data-state", state);
    setAttr(el, "data-kind", j.kind);
    if (s.kind !== j.kind) { $(".kind", el).innerHTML = ICON[j.kind] || ICON.export; s.kind = j.kind; }
    setText($(".title", el), j.out || j.title || j.id);
    const meta = [j.out && j.title ? j.title : "", j.projectTitle || j.project, j.started ? `started ${when(j.started)}` : ""].filter(Boolean).join(" · ");
    setText($(".meta", el), meta);
    setAttr(el, "data-pausing", j.pausing ? "1" : "0");
    const step = j.state === "waiting" ? "Waiting for power — starts when the charger is connected" : j.state === "paused" ? `Paused${j.stepsTotal > 1 ? ` at ${j.stepNo}/${j.stepsTotal}` : ""}${j.step ? " · " + j.step : ""}`
      : j.state === "queued" ? (j.step || "Waiting in the queue")
      : `${j.stepsTotal > 1 ? `${j.stepNo}/${j.stepsTotal} · ` : ""}${j.step || (j.state === "done" ? "Finished" : "")}`;
    setText($(".step", el), step);
    const pct = j.state === "done" ? 100 : Math.max(0, Math.min(100, Number(j.pct) || 0));
    const bar = $(".bar i", el);
    const scale = `scaleX(${(pct / 100).toFixed(4)})`;
    if (bar.style.transform !== scale) bar.style.transform = scale;
    setAttr(el, "data-indet", j.state === "running" && !j.pct ? "1" : "0");
    setText($(".pct", el), j.state === "paused" ? (pct ? `${Math.floor(pct)}%` : "") : j.state === "queued" || (!pct && j.state !== "running") ? "" : `${Math.floor(pct)}%`);
    setText($(".eta", el), j.state === "running" && j.eta != null ? fmtDur(j.eta) + " left" : j.state === "done" && j.elapsed ? fmtDur(j.elapsed) : "");
    setText($(".speed", el), j.state === "running" ? fmtSpeed(j.speed) : "");
    const chip = $(".chip", el);
    setText(chip, j.pausing ? "pausing" : j.state === "queued" && j.position ? `queued #${j.position}` : j.state === "waiting" ? "waiting for power" : state);
    chip.classList.toggle("bg", !!j.background && (j.state === "running" || j.state === "queued"));
    chip.title = j.background ? "Runs in the background worker: closing, restarting or updating the Studio does not stop it" : "Runs inside the Studio server";
    const live = j.state === "running" || j.state === "queued";
    const waiting = j.state === "waiting";
    $(".q-now", el).hidden = !waiting;
    $(".q-cancel", el).hidden = !waiting;
    $(".q-pause", el).hidden = !live || !!j.pausing;
    $(".q-resume", el).hidden = j.state !== "paused" && !j.pausing;
    $(".q-stop", el).hidden = !live;
    $(".q-retry", el).hidden = live || waiting || j.state === "done" || j.state === "paused";
    setAttr(el, "aria-label", `${j.kind === "upload" ? "Upload" : "Export"} ${j.out || j.title}: ${state}${live ? `, ${Math.floor(pct)} percent` : ""}`);
    // second line (Detailed): the steps as segments + the note of the current step
    const steps = (j.inner && j.inner.length ? j.inner : j.chain) || [];
    const segSig = steps.map((x) => x.status).join(",");
    if (s.segs !== segSig) {
      $(".segs", el).innerHTML = steps.map((x) => `<i class="${esc(x.status || "pending")}" title="${esc(x.label || x.name || "")}: ${esc(x.status || "")}"></i>`).join("");
      s.segs = segSig;
    }
    const cur = steps.find((x) => x.status === "running");
    setText($(".note", el), waiting ? `On battery${j.waitingSince ? " since " + when(j.waitingSince) : ""} — it starts by itself when you plug in the charger; Start now anyway exports on battery`
      : j.pausing ? "Pausing — finishing the current beat / chunk, then it stops (nothing is lost)"
      : j.state === "paused" ? `Paused${j.paused ? " since " + when(j.paused) : ""}${j.bytes && j.bytes.size ? ` · ${fmtBytes(j.bytes.sent)} of ${fmtBytes(j.bytes.size)} kept` : ""} — Resume continues from here`
      : j.error ? j.error : cur && cur.note ? cur.note : j.bytes && j.bytes.size ? `${fmtBytes(j.bytes.sent)} of ${fmtBytes(j.bytes.size)}` : "");
    if (el.getAttribute("aria-expanded") === "true") updateMore(r, j);
  }

  function esc(t) { return String(t == null ? "" : t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]); }

  function updateMore(r, j) {
    const el = r.el, s = r.sig;
    // timeline: chain steps, and under the running / failed one its inner steps
    const tl = [];
    const chain = j.chain && j.chain.length ? j.chain : [{ label: j.step || j.title, status: j.state }];
    chain.forEach((c, i) => {
      const res = (j.results || []).find((x) => x.label === c.label);
      tl.push(`<li class="${esc(c.status)}"><span class="dot">${c.status === "done" ? "✓" : c.status === "failed" ? "!" : ""}</span><span class="lbl">${esc(c.label)}${res && res.kept ? "<small>kept from an earlier run</small>" : ""}</span><span class="dur">${esc(c.status)}</span></li>`);
      if (j.inner && j.inner.length && (c.status === "running" || c.status === "failed" || (j.inner[0] && j.stepNo === i + 1))) {
        for (const x of j.inner) {
          const d = x.seconds != null ? fmtDur(x.seconds) : x.status === "running" && x.pct != null ? `${Math.floor(x.pct)}%` : "";
          const sub = x.status === "failed" ? (x.error || "") + (x.hint ? ` — fix: ${x.hint}` : "") : x.note || (x.skipped ? "kept" : "");
          tl.push(`<li class="sub ${esc(x.status)}"><span class="dot"></span><span class="lbl">${esc(x.label || x.name)}${sub ? `<small>${esc(sub)}</small>` : ""}</span><span class="dur">${esc(d)}</span></li>`);
        }
      }
    });
    const tlHtml = tl.join("");
    if (s.tl !== tlHtml) { $(".timeline", el).innerHTML = tlHtml; s.tl = tlHtml; }
    // facts
    const facts = [];
    if (j.outPath) facts.push(["File", esc(j.outPath)]);
    if (j.recording) facts.push(["From", esc(j.recording)]);
    if (j.project) facts.push(["Project", esc(j.projectTitle || j.project)]);
    if (j.bytes && j.bytes.size) facts.push([j.kind === "upload" ? "Uploaded" : "Progress", `${esc(fmtBytes(j.bytes.sent))} of ${esc(fmtBytes(j.bytes.size))}`]);
    if (j.speed && j.state === "running") facts.push(["Speed", esc(fmtSpeed(j.speed))]);
    if (j.started) facts.push(["Started", esc(new Date(j.started * 1000).toLocaleString())]);
    if (j.finished) facts.push(["Ended", esc(new Date(j.finished * 1000).toLocaleString())]);
    if (j.elapsed) facts.push(["Elapsed", esc(fmtDur(j.elapsed))]);
    facts.push(["Runs in", j.background ? `the background ${j.workerKind === "export" || j.queueKind === "export" ? "exporter" : "uploader"} (${esc(j.workerId || j.id)})` : "the Studio server"]);
    if (j.url) facts.push(["YouTube", `<a href="${esc(j.url)}" target="_blank" rel="noopener">${esc(j.url)}</a>`]);
    if (j.state === "paused" && j.paused) facts.push(["Paused", esc(new Date(j.paused * 1000).toLocaleString())]);
    if (j.error) facts.push(["Note", esc(j.error)]);
    const fHtml = facts.map(([k, v]) => `<dt>${k}</dt><dd>${v}</dd>`).join("");
    if (s.facts !== fHtml) { $(".facts dl", el).innerHTML = fHtml; s.facts = fHtml; }
    const hist = (j.history || []).slice(-8).reverse();
    const hHtml = hist.map((h) => `<li><b>Run ${esc(h.run)}</b> · ${esc(h.outcome)}${h.code != null ? ` (code ${esc(h.code)})` : ""} · ${esc(when(h.ended))}${h.reason ? ` — ${esc(h.reason)}` : ""}</li>`).join("");
    if (s.hist !== hHtml) { $(".hist", el).innerHTML = hHtml; $(".hist", el).hidden = $(".hist-h", el).hidden = !hHtml; s.hist = hHtml; }
    // log tail: append-only feel, stays scrolled to the end unless the reader scrolled up
    if (typeof j.log === "string" && s.log !== j.log) {
      const pre = $(".log", el);
      const atEnd = pre.scrollTop + pre.clientHeight >= pre.scrollHeight - 8;
      pre.textContent = j.log || "(no output yet)";
      if (atEnd) pre.scrollTop = pre.scrollHeight;
      s.log = j.log;
    }
    // actions
    const a = [];
    const live = j.state === "running" || j.state === "queued";
    if (live && !j.pausing) a.push(["pause", "Pause", "Stops at the next safe point (a finished beat or upload chunk); Resume continues from there any time later", "primary"]);
    if (j.state === "paused" || j.pausing) a.push(["resume", "Resume", "Continues from where it paused", "primary"]);
    if (live) a.push(["stop", "Stop", "Stops cleanly; Resume continues from this step"], ["cancel", "Cancel", ""]);
    if (j.state === "paused") a.push(["cancel", "Cancel", "Ends the paused job"]);
    if (j.state === "waiting") a.push(["start-now", "Start now anyway", "Export now, on battery", "primary"], ["cancel", "Cancel", "Do not export it"]);
    if (!live && !waiting && j.state !== "done" && j.state !== "paused") a.push(["retry", "Resume from failed step", "", "primary"]);
    if (j.outPath && (j.state === "done" || j.kind === "upload")) a.push(["open", "Open file", ""], ["folder", "Show in folder", ""]);
    if (j.url) a.push(["youtube", "Open on YouTube", ""]);
    a.push(["remove", "✕ Remove", live || waiting || j.state === "paused" ? "Cancel this job and remove it from the list (asks first)" : "Remove it from the list (its files stay)", "remove"]);
    const aSig = a.map((x) => x[0]).join(",") + (j.pausing ? ":p" : "");
    if (s.act !== aSig) {
      const box = $(".actions", el);
      box.innerHTML = "";
      for (const [k, label, title, cls] of a) {
        const b = document.createElement("button");
        b.textContent = label; if (title) b.title = title; if (cls) b.className = cls;
        b.addEventListener("click", () => act(rows.get(j.id).data, k));
        box.appendChild(b);
      }
      s.act = aSig;
    }
  }

  // ---------------------------------------------------------------- actions
  async function act(j, what) {
    if (!j) return;
    if (what === "remove" && (j.state === "running" || j.state === "queued" || j.state === "paused" || j.state === "waiting")
        && !confirm(`Remove “${j.title || j.out || "this job"}”? It is cancelled first. What it already finished stays on disk.`)) return;
    try {
      if (j.worker) {  // a background job no Studio chain follows
        const m = { stop: "cancel", cancel: "cancel", retry: "retry", restart: "retry", dismiss: "dismiss", remove: "remove", pause: "pause", resume: "resume", "start-now": "start-now" }[what];
        if (m) await api("/live/bg", { queue: j.queueKind, action: m, id: j.id });
      } else if (what === "start-now") await api("/live/queue", { action: "start-now", id: j.id });
      else if (what === "pause") await api("/live/queue", { action: "pause", id: j.id });
      else if (what === "resume") await api("/live/queue", { action: "resume", id: j.id });
      else if (what === "stop") await api("/live/queue", { action: "stop", id: j.id });
      else if (what === "cancel") await api("/live/queue", { action: "cancel", id: j.id });
      else if (what === "retry") await api(`/live/run/${encodeURIComponent(j.id)}/resume`, { mode: "resume" });
      else if (what === "restart") { if (!confirm("Start over? The finished steps of this job are done again.")) return; await api(`/live/run/${encodeURIComponent(j.id)}/resume`, { mode: "restart" }); }
      else if (what === "dismiss") await api("/live/queue", { action: "dismiss", id: j.id });
      else if (what === "remove") await api("/live/queue", { action: "remove", id: j.id });
      if (what === "open" || what === "folder") {
        if (desk) await desk[what === "open" ? "openFile" : "showInFolder"](j.outPath);
        else if (what === "open") window.open(`/recordings/${encodeURIComponent(base(j.outPath))}`, "_blank");
        else await api("/live/reveal", { what: "recordings" });
      }
      if (what === "youtube" && j.url) window.open(j.url, "_blank", "noopener");
    } catch (e) { flash(e.message); }
    poll();
  }
  function flash(msg) { setText($("#sub"), "⚠ " + msg); }
  async function all(what) {
    try { await api("/live/queue", { action: what === "pause" ? "pause-all" : "resume-all" }); } catch (e) { flash(e.message); }
    poll();
  }
  $("#pauseAll").addEventListener("click", () => all("pause"));
  $("#resumeAll").addEventListener("click", () => all("resume"));

  function toggle(id, force) {
    const r = rows.get(id); if (!r) return;
    const on = force == null ? r.el.getAttribute("aria-expanded") !== "true" : !!force;
    r.el.setAttribute("aria-expanded", on ? "true" : "false");
    $(".chev", r.el).setAttribute("aria-label", on ? "Collapse" : "Expand");
    if (on) { expanded.add(id); updateMore(r, r.data); } else expanded.delete(id);
    save();
    if (on && r.data && r.data.log == null) poll();  // fetch its log now
  }

  function applyFilter() {
    let shown = 0;
    for (const r of rows.values()) {
      const g = group(r.data.state);
      const vis = st.filter === "all" || g === st.filter;
      if (r.el.hidden === vis) r.el.hidden = !vis;
      if (vis) shown += 1;
    }
    $("#empty").hidden = shown > 0;
    setText($("#emptyWhat"), st.filter === "all" ? "yet" : st.filter);
  }

  // ---------------------------------------------------------------- after all jobs: sleep / shut down
  function renderAfter(a) {
    if (!a) return;
    const sel = $("#afterSel");
    for (const o of sel.options) o.disabled = !(a.available || ["none"]).includes(o.value);
    if (document.activeElement !== sel && sel.value !== a.action) sel.value = a.action;
    $("#afterAlways").checked = !!a.permanent;
    $("#after").classList.toggle("armed", a.action !== "none");
    setText($("#afterNote"), a.action !== "none" && !a.countdown ? `${a.label} once every export and upload has finished${(last && last.active) ? "" : " (waits for the next batch)"}` : "");
    const cd = a.countdown;
    $("#countdown").hidden = !cd;
    if (cd) {
      const left = Math.ceil(cd.left);
      setText($("#cdNum"), String(left));
      setText($("#cdTitle"), `${cd.label === "Shut down" ? "Shutting down" : cd.label === "Sleep" ? "Going to sleep" : "Hibernating"} in ${left} s`);
      setText($("#cdNote"), `Every export and upload has finished${cd.failed && cd.failed.length ? ` — ${cd.failed.length} failed: ${cd.failed.join(", ")}` : ""}.`);
      $("#cdArc").style.strokeDashoffset = String(97.4 * (1 - Math.max(0, Math.min(1, cd.left / 60))));
    }
    const l = a.last;
    $("#last").hidden = !l;
    if (l) setText($("#lastText"), `Last time: ${l.label} after the jobs → ${l.outcome}${l.note ? " · " + l.note : ""}${l.detail && l.outcome !== "done" ? " · " + l.detail : ""} (${new Date(l.at * 1000).toLocaleString()})`);
  }
  $("#afterSel").addEventListener("change", async (e) => {
    try { renderAfter(await api("/live/after-jobs", { action: e.target.value, permanent: $("#afterAlways").checked })); } catch (err) { flash(err.message); }
  });
  $("#afterAlways").addEventListener("change", async (e) => {
    try { renderAfter(await api("/live/after-jobs", { action: $("#afterSel").value, permanent: e.target.checked })); } catch (err) { flash(err.message); }
  });
  $("#cdCancel").addEventListener("click", async () => { try { renderAfter(await api("/live/after-jobs", { cancel: true })); } catch (err) { flash(err.message); } });
  $("#lastOk").addEventListener("click", async () => { try { renderAfter(await api("/live/after-jobs", { ack: true })); } catch (err) { flash(err.message); } });

  // ---------------------------------------------------------------- toolbar + keyboard
  function setDensity(d) {
    st.density = d; document.body.dataset.density = d;
    for (const b of $$("#density button")) b.setAttribute("aria-checked", String(b.dataset.d === d));
    save();
  }
  function setFilter(f) {
    st.filter = f;
    for (const b of $$("#tabs button")) b.setAttribute("aria-selected", String(b.dataset.f === f));
    save(); if (last) applyFilter();
  }
  $("#density").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) setDensity(b.dataset.d); });
  $("#tabs").addEventListener("click", (e) => { const b = e.target.closest("button"); if (b) setFilter(b.dataset.f); });
  $("#expandAll").addEventListener("click", () => { for (const [id, r] of rows) if (!r.el.hidden) toggle(id, true); });
  $("#collapseAll").addEventListener("click", () => { for (const id of rows.keys()) toggle(id, false); });
  const visibleRows = () => $$(".job", $("#list")).filter((e) => !e.hidden);
  document.addEventListener("keydown", (e) => {
    if (e.target.closest("select, input, textarea") || e.ctrlKey || e.metaKey || e.altKey) return;
    const vis = visibleRows();
    const cur = document.activeElement && document.activeElement.closest && document.activeElement.closest(".job");
    const i = cur ? vis.indexOf(cur) : -1;
    const k = e.key;
    if (k === "ArrowDown" || k === "j") { (vis[Math.min(vis.length - 1, i + 1)] || vis[0])?.focus(); e.preventDefault(); }
    else if (k === "ArrowUp" || k === "k") { (vis[Math.max(0, i - 1)] || vis[0])?.focus(); e.preventDefault(); }
    else if (k === "Home") { vis[0]?.focus(); e.preventDefault(); }
    else if (k === "End") { vis[vis.length - 1]?.focus(); e.preventDefault(); }
    else if (cur && (k === "Enter" || k === " ") && e.target === cur) { toggle(cur.dataset.id); e.preventDefault(); }
    else if (cur && k === "ArrowRight") toggle(cur.dataset.id, true);
    else if (cur && k === "ArrowLeft") toggle(cur.dataset.id, false);
    else if (cur && (k === "p" || k === "P")) act(rows.get(cur.dataset.id).data, "pause");
    else if (cur && (k === "u" || k === "U")) act(rows.get(cur.dataset.id).data, "resume");
    else if (cur && (k === "s" || k === "S")) act(rows.get(cur.dataset.id).data, "stop");
    else if (cur && (k === "r" || k === "R")) act(rows.get(cur.dataset.id).data, "retry");
    else if (k === "e" || k === "E") $("#expandAll").click();
    else if (k === "c" || k === "C") $("#collapseAll").click();
    else if (/^[1-6]$/.test(k)) setFilter(FILTERS[Number(k) - 1]);
  });

  setDensity(st.density === "detailed" ? "detailed" : "compact");
  setFilter(FILTERS.includes(st.filter) ? st.filter : "all");
  window.khordegirJobsView = { render, poll, rows, toggle, pauseAll: () => all("pause"), resumeAll: () => all("resume") };  // tests
  poll();
})();
