/* Best takes — Export → Best takes… (khordegir/best_take.py).

   A flagged session often has the same beat more than once (the part you flagged and the part that re-recorded it).
   This card scores every take of every beat (sound level, clipping, silence, restarts against the script when a
   transcript exists, face in frame, sharpness), shows the takes with their score and the reasons in plain words, and
   marks the automatic pick. Choose another take for any beat (your pick is kept by a new analysis; "Auto" goes back).
   "Use the best takes when finishing this session" (on after an analysis): Export → Finish session stitches the picks,
   beat by beat, instead of cutting the parts at their flags. Picks made before the session got new parts are out of
   date: the card says so and Finish session stitches at the flags until you analyse again.

   Browser: window.KhBestTake · Node: module.exports (the pure helpers). */
(function (root) {
  "use strict";
  const scoreClass = (s) => (s >= 75 ? "good" : s >= 45 ? "ok" : "bad");
  function fmtTime(sec) {
    const s = Math.max(0, +sec || 0), m = Math.floor(s / 60);
    return m + ":" + (s - m * 60).toFixed(1).padStart(4, "0");
  }
  const API = { scoreClass, fmtTime };
  if (typeof module !== "undefined" && module.exports) { module.exports = API; return; }

  const $ = (id) => document.getElementById(id);
  const S = () => root.studio || {};
  const esc = (t) => String(t == null ? "" : t).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const status = (t, bad) => { if (S().setStatus) S().setStatus(t, bad); };
  let cur = { session: "", picks: null, stale: false };

  function dlg() {
    let d = $("dlgBestTake"); if (d) return d;
    d = document.createElement("dialog"); d.id = "dlgBestTake"; d.className = "wide"; d.dataset.feature = "export.best_takes_dialog";
    d.innerHTML = `<form method="dialog"><h2>Best takes <small id="btSession"></small></h2>
      <p class="hint">Every take of every beat is scored: sound level, clipping, silence, restarts against the script (with a transcript), face in frame, sharpness. ▶ plays a take; choose another to override the pick.</p>
      <p id="btStale" class="hint" style="color:#e0a040" hidden>These picks are out of date — the session has new or changed parts. Analyse again; until then Finish session stitches at the flags.</p>
      <label class="check"><input type="checkbox" id="btUse"> Use the best takes when finishing this session (Export → Finish session)</label>
      <label class="check"><input type="checkbox" id="btAsr"> Check restarts against the script with speech recognition (faster-whisper, when installed)</label>
      <div id="btList" style="max-height:52vh;overflow:auto;margin:.6em 0"></div>
      <video id="btPlayer" controls preload="none" style="width:100%;max-height:28vh;display:none;background:#000"></video>
      <p class="hint" id="btSum"></p>
      <menu><button type="button" class="btn" id="btAnalyze">Analyse takes</button><button value="close" class="btn strong">Done</button></menu></form>`;
    document.body.appendChild(d);
    $("btUse").onchange = () => act({ action: "use", use: $("btUse").checked });
    $("btAnalyze").onclick = () => analyze();
    $("btList").addEventListener("change", (e) => {
      const r = e.target; if (r.type !== "radio") return;
      act({ action: "pick", beat: +r.dataset.beat, take: r.value });
    });
    $("btList").addEventListener("click", (e) => {
      const b = e.target.closest("button"); if (!b) return;
      e.preventDefault();
      if (b.classList.contains("bt-auto")) act({ action: "pick", beat: +b.dataset.beat, take: "auto" });
      if (b.classList.contains("bt-play")) play(b.dataset.part, +b.dataset.start, +b.dataset.dur);
    });
    return d;
  }
  function play(part, start, dur) {
    const v = $("btPlayer"); v.style.display = "";
    v.src = "/live/seekable?part=" + encodeURIComponent(part) + "#t=" + start.toFixed(2) + "," + (start + dur).toFixed(2);
    v.play().catch(() => {});
  }
  function render() {
    const p = cur.picks;
    $("btSession").textContent = cur.session ? "· " + cur.session.replace(/\.session\.json$/, "") : "";
    $("btStale").hidden = !cur.stale;
    $("btUse").checked = !!(p && p.use); $("btUse").disabled = !p;
    if (!p) { $("btList").innerHTML = `<p class="hint">No analysis yet — press <b>Analyse takes</b>.</p>`; $("btSum").textContent = ""; return; }
    $("btList").innerHTML = p.beats.map((b) => {
      const takes = b.takes.map((t, i) => `<label class="bt-take ${scoreClass(t.score)}" style="display:flex;gap:.5em;align-items:baseline">
          <input type="radio" name="bt-${b.beat}" value="${esc(t.id)}" data-beat="${b.beat}" ${t.id === b.pick ? "checked" : ""}>
          <span><b>Take ${i + 1}</b> · ${esc(t.part)} ${fmtTime(t.start)}–${fmtTime(t.start + t.dur)} · <b class="bt-score">${Math.round(t.score)}</b>/100${t.id === b.auto ? " · auto pick" : ""}
          <br><small>${esc((t.reasons && t.reasons.length ? t.reasons : ["clean"]).join(" · "))}</small></span>
          <button type="button" class="btn bt-play" data-part="${esc(t.part)}" data-start="${t.start}" data-dur="${t.dur}" title="Play this take">▶</button></label>`).join("");
      return `<fieldset class="bt-beat${b.override ? " override" : ""}" data-beat="${b.beat}"><legend>Beat ${b.beat}${b.say ? " — " + esc(b.say.slice(0, 80)) : ""}
        ${b.override ? ` <button type="button" class="btn bt-auto" data-beat="${b.beat}" title="Back to the automatic pick">Auto</button>` : ""}</legend>${takes}</fieldset>`;
    }).join("");
    const multi = p.beats.filter((b) => b.takes.length > 1).length, ov = p.beats.filter((b) => b.override).length;
    $("btSum").textContent = `${p.beats.length} beats · ${multi} with several takes · ${ov} your pick${ov === 1 ? "" : "s"} · ` +
      (p.use ? "Finish session uses these picks" : "off — Finish session stitches at the flags") + (p.transcript ? " · script checked from a transcript" : "");
  }
  async function load() {
    try {
      const r = await (await fetch("/live/besttake?session=" + encodeURIComponent(cur.session))).json();
      if (r.error) throw new Error(r.error);
      cur.picks = r.picks; cur.stale = !!r.stale;
    } catch (e) { cur.picks = null; status("Best takes: " + e.message, true); }
    render();
  }
  async function act(body) {
    try {
      const r = await (await fetch("/live/besttake", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(Object.assign({ session: cur.session }, body)) })).json();
      if (!r.ok) throw new Error(r.error || "failed");
      if (r.picks !== undefined) { cur.picks = r.picks; cur.stale = !!r.stale; render(); }
      return r;
    } catch (e) { status("Best takes: " + e.message, true); load(); return null; }
  }
  async function analyze() {
    const btn = $("btAnalyze"); btn.disabled = true; btn.textContent = "Analysing…";
    try {
      const r = await act({ action: "analyze", asr: $("btAsr").checked });
      if (!r || !r.job) return;
      if (root.JobPanel) root.JobPanel.track(r.job);
      for (;;) {
        await new Promise((res) => setTimeout(res, 600));
        const s = await (await fetch("/live/run/" + r.job)).json();
        if (s.status !== "running") { if (s.status !== "done") status("Best takes failed: " + String(s.output || "").trim().split("\n").pop(), true); break; }
      }
      await load();
      if (cur.picks) status("Best takes: " + cur.picks.beats.length + " beats scored — Finish session " + (cur.picks.use ? "uses the picks" : "stitches at the flags"));
    } finally { btn.disabled = false; btn.textContent = "Analyse takes"; }
  }
  async function open(name) {
    let n = name || (S().session && S().session.name ? S().session.name + ".session.json" : "");
    if (!n) {
      try { const r = await (await fetch("/live/session")).json(); if (r.session && r.session.name) n = r.session.name + ".session.json"; } catch (e) { /* none */ }
    }
    if (!n) { status("No session yet — record, press A to flag, R to continue; then Best takes picks each beat's best take", true); return null; }
    cur = { session: n.endsWith(".session.json") ? n : n + ".session.json", picks: null, stale: false };
    const d = dlg(); await load();
    if (!d.open) d.showModal();
    return d;
  }
  root.KhBestTake = Object.assign({}, API, { open, reload: load, current: () => cur });
})(typeof window !== "undefined" ? window : globalThis);
