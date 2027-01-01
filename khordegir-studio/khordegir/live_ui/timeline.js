/* Khordegir Studio — Timeline: choose a flag precisely, and edit the video (trim, split, cut, crop).
 *
 * Shows the session as it will be finished (every part up to its flag cut, then the next part — or, once you edit it,
 * the clips you kept), with a video preview, a waveform, the beats as labelled regions and every flag. Scrub, play,
 * step by frame, zoom, snap to beat starts, to pauses in your voice, to cuts, marks and the playhead, drag flags, and
 * "Record from here".
 *
 * Editing (non-destructive, stored as `session.edits`, see timeline-edits.js / docs/timeline-editing.md):
 *   drag a clip's edge in the Clips lane to trim it (the first clip's start / the last clip's end = the video's);
 *   S splits at the playhead; Delete removes the I–O range, else the selected clip, else the flag at the playhead
 *   (the gap closes: ripple); Q / W trim the clip under the playhead from its start / to its end; I / O mark a range,
 *   X cuts it; C crops (drag the frame or type left/top/right/bottom, 16:9 · 9:16 · 1:1 · 4:5 presets);
 *   Ctrl/Cmd+Z undo, Ctrl/Cmd+Shift+Z or Ctrl+Y redo. Finish (Export) writes exactly what the timeline plays.
 *
 * Talks to studio.js only through window.studio.api; the server gives /live/timeline (peaks + beat events per part)
 * and /live/seekable (the part remuxed with a seek index, served with byte ranges).
 *
 * Always the CURRENT project: every open rebuilds the timeline from scratch from the open project's session (the server
 * refuses parts recorded for another project — a shared recordings folder), beat labels come only from the open
 * project's beats and only for parts recorded for it, and a part without beat timings shows "no scene data" instead of
 * borrowing beat 1's text. Server caches are keyed by the part's full path + size + mtime.
 *
 * The preview video's URL carries the project and the part's stamp (/live/seekable?part=…&p=<project>&v=<stamp>):
 * take names repeat (take-…, <session>-p1), so a bare ?part= URL could be answered from the browser's media cache
 * or by a server that has another project open; with p= the server refuses (409) instead of playing the wrong video.
 */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const E = window.KhTimelineEdits;
  const FPS = 30, MIN_PPS = 4, MAX_PPS = 600;
  const RULER = 22, CLIPS = 22, BEATS = 30, WAVE = 96, FLAGS = 18, H = FLAGS + RULER + CLIPS + BEATS + WAVE + 8;
  const EDGE_PX = 7; // how close to a clip's edge a press grabs it for trimming
  const tl = {
    open: false, parts: [], total: 0, pps: 40, scroll: 0, head: 0, playing: false, partIdx: -1, clipIdx: -1,
    snapBeats: true, snapPauses: true, drag: null, hoverX: -1, loadedFor: "",
    edits: null, prog: [], sel: -1, markIn: null, markOut: null, hist: E ? new E.History() : null, cropOpen: false,
  };
  window.studio = window.studio || {};
  window.studio.timeline = tl;
  const api = () => window.studio.api;

  // ------------------------------------------------------------------ time helpers
  const tc = (t) => { // 01:02.35
    t = Math.max(0, t || 0);
    const m = Math.floor(t / 60), s = Math.floor(t % 60), c = Math.floor((t * 100) % 100);
    return `${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}.${String(c).padStart(2, "0")}`;
  };
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const partIndex = (name) => tl.parts.findIndex((p) => p.name === name);
  // program time → { i, t, c } (part index, seconds on that part's clock, clip index)
  function locate(abs) {
    abs = clamp(abs, 0, tl.total);
    const at = tl.edits ? E.locate(tl.edits, abs) : null;
    if (!at) return { i: 0, t: 0, c: -1 };
    return { i: Math.max(0, partIndex(at.part)), t: at.src, c: at.i };
  }
  // a moment of part i → program time (null when it was cut out)
  const absOf = (i, t) => (tl.parts[i] && tl.edits ? E.toProgram(tl.edits, tl.parts[i].name, t) : null);
  function beatAt(i, t) { // the beat (and blank) on screen at part-time t; beat 0 = no scene data for this part
    const ev = (tl.parts[i] && tl.parts[i].events) || [];
    let cur = ev[0] || { beat: 0, blank: false };
    for (const e of ev) { if (e.t <= t + 1e-6) cur = e; else break; }
    return { beat: cur.beat, blank: !!cur.blank };
  }

  // ------------------------------------------------------------------ data
  function reset() { // nothing of a previous open (another session, another project) may survive
    tl.parts = []; tl.total = 0; tl.head = 0; tl.scroll = 0; tl.partIdx = -1; tl.clipIdx = -1; tl.drag = null; tl.loadedFor = ""; tl.foreign = 0; tl.stale = false; tl.src = "";
    tl.edits = null; tl.prog = []; tl.sel = -1; tl.markIn = tl.markOut = null; if (tl.hist) tl.hist.clear(); setCropOpen(false);
    if (vid) { vid.pause(); vid.removeAttribute("src"); vid.load(); }
    $("tlSay").textContent = ""; $("tlWhere").textContent = ""; $("tlPicked").textContent = "";
    if (ctx) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, cv.width, cv.height); }
  }
  async function load() {
    const A = api(), sess = A.session(), project = A.project ? A.project() : "";
    reset();
    if (!sess || !sess.segments.length) return false;
    const key = project + "|" + sess.name + "|" + sess.segments.map((s) => s.name + ":" + s.keep).join(",");
    const parts = []; // filled off-screen, published at once by open() together with the playhead
    for (let i = 0; i < sess.segments.length; i += 1) {
      const sg = sess.segments[i];
      let info = { duration: sg.duration || 0, peaks: [], pps: 100, events: [] }, own = true;
      try {
        const r = await fetch(`/live/timeline?part=${encodeURIComponent(sg.name)}${project ? "&p=" + encodeURIComponent(project) : ""}`, { cache: "no-store" });
        if (r.ok) info = await r.json();
        else if (r.status === 409) { own = false; tl.stale = true; }
        else if (r.status === 404) { const e = await r.json().catch(() => ({})); if (/another project/.test(e.error || "")) { own = false; tl.foreign += 1; } }
      } catch (_) { /* waveform unavailable: the timeline still works from the session's own times */ }
      if (info.project && project && info.project !== project) own = false;
      const dur = info.duration || sg.duration || 0;
      const len = Math.min(sg.keep != null ? sg.keep : dur, dur || Infinity);
      const events = own ? (info.events || []).slice().sort((a, b) => a.t - b.t) : [];
      parts.push({ i, seg: i, name: sg.name, stamp: info.stamp || "", project, len, dur, own, peaks: info.peaks || [], ppsData: info.pps || 100, events, pauses: findPauses(info.peaks || [], info.pps || 100, len) });
    }
    // the edits: the session's (checked against the parts as they are now), else every part whole
    const plist = partList(parts);
    let edits = null;
    try { edits = sess.edits ? E.normalize(sess.edits, plist) : null; } catch (_) { edits = null; }
    tl.pending = { parts, key, edits: edits || E.empty(plist) };
    return true;
  }
  // the parts as the edit model sees them (a part cut at its very start adds nothing, as Finish drops it)
  function partList(parts) { return (parts || tl.parts).filter((p) => p.len > 0.02).map((p) => ({ name: p.name, len: E.r3(p.len) })); }
  function setEditsState(edits) {
    tl.edits = edits;
    tl.prog = E.program(edits);
    tl.total = E.total(edits);
    if (tl.sel >= tl.prog.length) tl.sel = -1;
    tl.clipIdx = -1; tl.partIdx = -1; // the preview re-reads where it is
  }
  // the narration of a beat — from the open project, and only for a part recorded for it
  const sayOf = (p, beat) => (p && p.own && beat ? ((api().beats() || [])[beat - 1] || {}).say || "" : "");
  // pauses in the voice: runs ≥ 0.25 s quieter than a level relative to the take's own loudness
  function findPauses(peaks, pps, len) {
    if (!peaks.length) return [];
    const sorted = peaks.slice().sort((a, b) => a - b);
    const loud = sorted[Math.floor(sorted.length * 0.95)] || 1;
    const thr = Math.max(3, loud * 0.12), minRun = Math.round(0.25 * pps), out = [];
    let start = -1;
    for (let k = 0; k <= peaks.length; k += 1) {
      const quiet = k < peaks.length && peaks[k] <= thr;
      if (quiet && start < 0) start = k;
      if (!quiet && start >= 0) {
        if (k - start >= minRun) { const a = start / pps, b = k / pps; if (a < len) out.push({ a, b: Math.min(b, len), mid: Math.min((a + b) / 2, len) }); }
        start = -1;
      }
    }
    return out;
  }
  function snapTargets(opts = {}) {
    const out = [];
    for (const c of tl.prog) {
      const p = tl.parts[partIndex(c.part)];
      out.push({ t: c.off, kind: c.i === 0 ? "start" : c.in === 0 ? "part" : "cut" });
      if (!p) continue;
      const inClip = (t) => t >= c.in - 1e-6 && t <= c.in + c.len + 1e-6, at = (t) => c.off + (t - c.in);
      if (tl.snapBeats) {
        let prev = null;
        for (const e of p.events) {
          if (e.t > p.len) break;
          if ((!prev || e.beat !== prev.beat || !!e.blank !== !!prev.blank) && inClip(e.t)) out.push({ t: at(e.t), kind: "beat", beat: e.beat });
          prev = e;
        }
      }
      if (tl.snapPauses) for (const z of p.pauses) if (inClip(z.mid)) out.push({ t: at(z.mid), kind: "pause" });
    }
    for (const f of api().sortedFlags()) { const t = api().flagAbs(f); if (t != null && isFinite(t)) out.push({ t, kind: "flag" }); }
    if (tl.markIn != null) out.push({ t: tl.markIn, kind: "mark" });
    if (tl.markOut != null) out.push({ t: tl.markOut, kind: "mark" });
    if (opts.head) out.push({ t: tl.head, kind: "head" });
    out.push({ t: tl.total, kind: "end" });
    return out;
  }
  function snap(abs, ev, px = 9, opts) {
    if (ev && ev.shiftKey) return { t: abs, kind: "" }; // Shift = no snapping
    let best = null;
    for (const s of snapTargets(opts)) {
      const d = Math.abs(s.t - abs) * tl.pps;
      if (d <= px && (!best || d < best.d)) best = { ...s, d };
    }
    return best ? { t: best.t, kind: best.kind } : { t: abs, kind: "" };
  }

  // ------------------------------------------------------------------ edits (every change goes through here)
  function commit(next, msg, opts = {}) {
    if (!next) return false;
    const before = tl.edits;
    if (JSON.stringify(next) === JSON.stringify(before)) { if (opts.quietNoop !== true && msg) api().setStatus("Nothing to change here"); return false; }
    if (!next.clips.length) { api().setStatus("That would cut the whole video — keep at least one clip (Undo brings anything back)", true); return false; }
    if (tl.hist && opts.record !== false) tl.hist.record(before);
    setEditsState(next);
    if (opts.sel !== undefined) tl.sel = opts.sel;
    save();
    tl.head = clamp(opts.head != null ? opts.head : tl.head, 0, tl.total);
    resize(); setHead(tl.head, { follow: true });
    if (msg) api().setStatus(msg);
    return true;
  }
  function save() { // the session file carries the edits (none when they change nothing: old sessions stay as they were)
    const A = api(), sess = A.session();
    if (!sess) return;
    const plist = partList();
    if (E.isIdentity(tl.edits, plist)) delete sess.edits; else sess.edits = tl.edits;
    A.saveSession();
    if (A.editsChanged) A.editsChanged();
  }
  function undo() {
    const u = tl.hist && tl.hist.undo(tl.edits);
    if (!u) { api().setStatus("Nothing to undo"); return; }
    setEditsState(u.state); tl.sel = -1; save(); resize(); setHead(tl.head); syncCropUi(); api().setStatus("Undone");
  }
  function redo() {
    const r = tl.hist && tl.hist.redo(tl.edits);
    if (!r) { api().setStatus("Nothing to redo"); return; }
    setEditsState(r.state); tl.sel = -1; save(); resize(); setHead(tl.head); syncCropUi(); api().setStatus("Redone");
  }
  function splitHere() {
    const t = tl.head, before = tl.prog.length;
    if (commit(E.split(tl.edits, t), null, { quietNoop: true })) {
      tl.sel = locate(t).c; // the piece that starts at the playhead: Delete removes it
      info(); draw();
      api().setStatus(`Split at ${tc(t)} — ${tl.prog.length} clips. The piece after the playhead is selected: Delete removes it`);
    } else if (before) api().setStatus("Already a cut here — move the playhead into a clip to split it");
  }
  function deleteSelection() {
    if (tl.markIn != null && tl.markOut != null && Math.abs(tl.markOut - tl.markIn) > 0.02) return cutMarked();
    if (tl.sel >= 0 && tl.sel < tl.prog.length) {
      const c = tl.prog[tl.sel];
      commit(E.deleteClip(tl.edits, tl.sel), `Deleted clip ${tl.sel + 1} (${tc(c.len)}) — the rest moved up · Ctrl+Z undoes`, { sel: -1, head: c.off });
      return;
    }
    deleteFlag();
  }
  function cutMarked() {
    if (tl.markIn == null || tl.markOut == null) { api().setStatus("Mark a range first: I at its start, O at its end"); return; }
    const a = Math.min(tl.markIn, tl.markOut), b = Math.max(tl.markIn, tl.markOut);
    if (commit(E.cutRange(tl.edits, a, b), `Cut ${tc(a)} – ${tc(b)} (${tc(b - a)}) — the rest moved up · Ctrl+Z undoes`, { sel: -1, head: a })) {
      tl.markIn = tl.markOut = null; info(); draw();
    }
  }
  function trimHere(side) {
    const at = locate(tl.head), c = tl.prog[at.c];
    if (!c) return;
    const msg = side === "end" ? `Cut from ${tc(tl.head)} to the end of clip ${at.c + 1}${at.c === tl.prog.length - 1 ? " (the end of the video)" : ""} · Ctrl+Z undoes`
      : `Cut the start of clip ${at.c + 1} up to ${tc(tl.head)} · Ctrl+Z undoes`;
    const head = side === "end" ? tl.head : c.off;
    commit(E.trimTo(tl.edits, tl.head, side), msg, { sel: -1, head });
  }
  function mark(which) {
    if (which === "in") tl.markIn = tl.head; else tl.markOut = tl.head;
    if (tl.markIn != null && tl.markOut != null && tl.markOut < tl.markIn) [tl.markIn, tl.markOut] = [tl.markOut, tl.markIn];
    api().setStatus(tl.markIn != null && tl.markOut != null ? `Range ${tc(tl.markIn)} – ${tc(tl.markOut)} · X or Delete cuts it, Shift+X clears the marks`
      : `Mark ${which === "in" ? "in" : "out"} at ${tc(tl.head)} — now ${which === "in" ? "O at the end" : "I at the start"} of the part to cut`);
    info(); draw();
  }
  function clearMarks() { tl.markIn = tl.markOut = null; info(); draw(); }
  function resetEdits() {
    const plist = partList();
    if (commit(E.empty(plist), "All edits reset — every part whole, no crop · Ctrl+Z undoes", { sel: -1 })) syncCropUi();
  }

  // ------------------------------------------------------------------ drawing
  let cv, ctx, wrap, spacer, dpr = 1;
  function xOf(abs) { return abs * tl.pps - tl.scroll; }
  function absAtX(x) { return clamp((x + tl.scroll) / tl.pps, 0, tl.total); }
  function resize() {
    if (!cv) return;
    dpr = window.devicePixelRatio || 1;
    const w = wrap.clientWidth;
    cv.width = Math.round(w * dpr); cv.height = Math.round(H * dpr);
    cv.style.width = w + "px"; cv.style.height = H + "px";
    spacer.style.width = Math.max(w, Math.ceil(tl.total * tl.pps) + 40) + "px";
    draw();
  }
  function niceStep(pps) { // ruler tick spacing ≥ 70 px
    const steps = [0.1, 0.2, 0.5, 1, 2, 5, 10, 15, 30, 60, 120, 300];
    return steps.find((s) => s * pps >= 70) || 600;
  }
  // colours: the theme's tokens (theme.css --k-tl-*), read again when the theme changes
  const TL_TOKENS = { bg: "#111115", ruler: "#17171c", tick: "#4a4a55", tickMinor: "#2f2f38", text: "#9a978f", empty: "#18181d", emptyText: "#8d8a83",
    blank: "#1a1a1f", beatA: "#26303f", beatB: "#2d2a3e", beatNum: "#ffcc4d", say: "#c9c5bb", cur: "rgba(120, 200, 255, .07)", wave: "#3ddc97",
    labelBg: "rgba(0,0,0,.45)", label: "#cfcac0", outside: "rgba(0,0,0,.5)", flagAuto: "#8d8a83", flag: "#e8b93a", flagText: "#111", hover: "rgba(255,255,255,.25)", head: "#ff3b30",
    clip: "#2b3a52", clipEdge: "#6f8fbf", clipSel: "#ffcc4d", clipText: "#dfe7f3", cut: "#ff9f43", mark: "rgba(255,204,77,.16)", markEdge: "#ffcc4d" };
  let C = null;
  function palette() {
    const cs = getComputedStyle(document.documentElement), o = {};
    for (const k of Object.keys(TL_TOKENS)) o[k] = cs.getPropertyValue("--k-tl-" + k.replace(/[A-Z]/g, (c) => "-" + c.toLowerCase())).trim() || TL_TOKENS[k];
    o.danger = cs.getPropertyValue("--k-danger").trim() || "#e74c3c";
    o.dangerTint = cs.getPropertyValue("--k-tl-danger-tint").trim() || "rgba(231, 76, 60, .10)";
    return o;
  }
  window.addEventListener("khordegir:theme", () => { C = null; if (typeof draw === "function") draw(); });
  function draw() {
    if (!ctx || !tl.open) return;
    if (!C) C = palette();
    const A = api();
    const W = cv.width / dpr;
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, W, H);
    ctx.fillStyle = C.bg; ctx.fillRect(0, 0, W, H);
    const yR = FLAGS, yC = FLAGS + RULER, yB = yC + CLIPS, yW = yB + BEATS, x0 = xOf(0), xEnd = xOf(tl.total);
    // ruler
    ctx.fillStyle = C.ruler; ctx.fillRect(0, yR, W, RULER);
    const step = niceStep(tl.pps), from = Math.floor(tl.scroll / tl.pps / step) * step;
    ctx.font = "11px system-ui, sans-serif"; ctx.textBaseline = "middle";
    for (let t = from; t <= tl.total + step && xOf(t) < W + 50; t += step) {
      const x = Math.round(xOf(t)) + 0.5;
      ctx.strokeStyle = C.tick; ctx.beginPath(); ctx.moveTo(x, yR + RULER - 9); ctx.lineTo(x, yR + RULER); ctx.stroke();
      ctx.fillStyle = C.text; ctx.fillText(step < 1 ? tc(t).slice(0, 8) : tc(t).slice(0, 5), x + 3, yR + 8);
      for (let k = 1; k < 5; k += 1) { const xs = Math.round(xOf(t + (step * k) / 5)) + 0.5; ctx.strokeStyle = C.tickMinor; ctx.beginPath(); ctx.moveTo(xs, yR + RULER - 4); ctx.lineTo(xs, yR + RULER); ctx.stroke(); }
    }
    // marked range (I–O)
    if (tl.markIn != null || tl.markOut != null) {
      const a = tl.markIn != null ? tl.markIn : tl.markOut, b = tl.markOut != null ? tl.markOut : tl.markIn;
      const xa = xOf(Math.min(a, b)), xb = xOf(Math.max(a, b));
      ctx.fillStyle = C.mark; ctx.fillRect(xa, yR, Math.max(1, xb - xa), H - yR);
      ctx.strokeStyle = C.markEdge; ctx.lineWidth = 2;
      for (const [x, d] of [[tl.markIn != null ? xOf(tl.markIn) : null, 1], [tl.markOut != null ? xOf(tl.markOut) : null, -1]]) {
        if (x == null) continue;
        ctx.beginPath(); ctx.moveTo(x + 6 * d, yR + 1); ctx.lineTo(x, yR + 1); ctx.lineTo(x, H - 1); ctx.lineTo(x + 6 * d, H - 1); ctx.stroke();
      }
      ctx.lineWidth = 1;
    }
    // clips: the clips lane, then each clip's beats + waveform from its part
    tl.prog.forEach((c) => {
      const p = tl.parts[partIndex(c.part)];
      const px0 = xOf(c.off), px1 = xOf(c.off + c.len);
      if (px1 < 0 || px0 > W || !p) return;
      const on = c.i === tl.sel;
      ctx.fillStyle = C.clip; ctx.fillRect(px0 + 1, yC + 2, Math.max(1, px1 - px0 - 2), CLIPS - 4);
      ctx.strokeStyle = on ? C.clipSel : C.clipEdge; ctx.lineWidth = on ? 2 : 1; ctx.strokeRect(px0 + 1.5, yC + 2.5, Math.max(1, px1 - px0 - 3), CLIPS - 5); ctx.lineWidth = 1;
      ctx.fillStyle = on ? C.clipSel : C.clipEdge; // trim grips
      ctx.fillRect(px0 + 1, yC + 5, 3, CLIPS - 10); ctx.fillRect(px1 - 4, yC + 5, 3, CLIPS - 10);
      if (px1 - px0 > 60) {
        ctx.save(); ctx.beginPath(); ctx.rect(px0 + 6, yC, px1 - px0 - 12, CLIPS); ctx.clip();
        ctx.fillStyle = C.clipText; ctx.font = "10px system-ui, sans-serif";
        ctx.fillText(`Clip ${c.i + 1} · Part ${p.i + 1} ${tc(c.in).slice(0, 5)}–${tc(c.in + c.len).slice(0, 5)}`, Math.max(px0, 0) + 8, yC + CLIPS / 2);
        ctx.restore();
      }
      const src = (x) => (x + tl.scroll) / tl.pps - c.off + c.in; // x → seconds on the part's clock
      const at = (t) => xOf(c.off + (t - c.in));
      const a0 = c.in, a1 = c.in + c.len;
      // beats
      const ev = p.events;
      if (!ev.length) { // no beat timings for this part: say so — never borrow another video's (or beat 1's) scenes
        ctx.fillStyle = C.empty; ctx.fillRect(px0, yB + 2, Math.max(1, px1 - px0 - 1), BEATS - 4);
        ctx.save(); ctx.beginPath(); ctx.rect(px0, yB, px1 - px0, BEATS); ctx.clip();
        ctx.fillStyle = C.emptyText; ctx.font = "italic 11px system-ui, sans-serif";
        ctx.fillText(p.own ? "No scene data for this part (no beat timings)" : "Recorded for another project — no scene data", Math.max(px0, 0) + 8, yB + BEATS / 2);
        ctx.restore();
      }
      for (let k = 0; k < ev.length; k += 1) {
        const a = Math.max(a0, ev[k].t), b = Math.min(a1, p.len, k + 1 < ev.length ? ev[k + 1].t : p.len);
        if (b <= a) continue;
        const bx0 = at(a), bx1 = at(b);
        if (bx1 < 0 || bx0 > W) continue;
        ctx.fillStyle = ev[k].blank ? C.blank : ev[k].beat % 2 ? C.beatA : C.beatB;
        ctx.fillRect(bx0, yB + 2, Math.max(1, bx1 - bx0 - 1), BEATS - 4);
        if (bx1 - bx0 > 26) {
          ctx.save(); ctx.beginPath(); ctx.rect(bx0, yB, bx1 - bx0 - 2, BEATS); ctx.clip();
          const say = sayOf(p, ev[k].beat).replace(/\(pause\)/gi, "").trim();
          ctx.fillStyle = C.beatNum; ctx.font = "bold 11px system-ui, sans-serif"; ctx.fillText(ev[k].blank ? "■" : String(ev[k].beat), Math.max(bx0, 0) + 5, yB + BEATS / 2);
          ctx.fillStyle = C.say; ctx.font = "11px system-ui, sans-serif"; ctx.fillText(say, Math.max(bx0, 0) + 24, yB + BEATS / 2);
          ctx.restore();
        }
      }
      // pauses (snap targets) as soft bands
      if (tl.snapPauses) {
        ctx.fillStyle = C.cur;
        for (const z of p.pauses) { const a = Math.max(a0, z.a), b = Math.min(a1, z.b); if (b > a) ctx.fillRect(at(a), yW, Math.max(1, (b - a) * tl.pps), WAVE); }
      }
      // waveform
      const mid = yW + WAVE / 2, amp = WAVE / 2 - 4;
      ctx.fillStyle = C.wave;
      const xa = Math.max(0, Math.floor(px0)), xb = Math.min(W, Math.ceil(px1));
      for (let x = xa; x < xb; x += 1) {
        const t0 = src(x), t1 = src(x + 1);
        const k0 = Math.floor(t0 * p.ppsData), k1 = Math.max(k0 + 1, Math.floor(t1 * p.ppsData));
        let m = 0; for (let k = k0; k < k1 && k < p.peaks.length; k += 1) if (k >= 0 && p.peaks[k] > m) m = p.peaks[k];
        const h = Math.max(1, (Math.sqrt(m / 255)) * amp); // sqrt: quiet speech stays visible
        ctx.fillRect(x, mid - h, 1, h * 2);
      }
      // clip boundary: a part change (the flag cut, red dashes) or an edit cut (orange)
      if (c.i > 0) {
        const prev = tl.prog[c.i - 1], joined = prev.part === c.part && Math.abs(prev.in + prev.len - c.in) < 1e-3;
        ctx.strokeStyle = prev.part !== c.part && c.in === 0 && Math.abs(prev.in + prev.len - (tl.parts[partIndex(prev.part)] || {}).len) < 1e-3 ? C.danger : joined ? C.clipEdge : C.cut;
        ctx.setLineDash(joined ? [2, 3] : [4, 3]); ctx.beginPath(); ctx.moveTo(Math.round(px0) + 0.5, yC); ctx.lineTo(Math.round(px0) + 0.5, H); ctx.stroke(); ctx.setLineDash([]);
      }
      if (c.in === 0 || c.i === 0) {
        ctx.fillStyle = C.labelBg; ctx.fillRect(Math.max(px0, 0) + 2, yW + 2, 44, 15);
        ctx.fillStyle = C.label; ctx.font = "10px system-ui, sans-serif"; ctx.fillText(`Part ${p.i + 1}`, Math.max(px0, 0) + 6, yW + 10);
      }
    });
    // outside the program
    ctx.fillStyle = C.outside; if (x0 > 0) ctx.fillRect(0, yR, x0, H); if (xEnd < W) ctx.fillRect(xEnd, yR, W - xEnd, H);
    // flags
    const fl = A.sortedFlags(), cur = A.resumeFlag();
    fl.forEach((f, n) => {
      const fa = A.flagAbs(f); if (fa == null || !isFinite(fa)) return;
      const x = Math.round(xOf(fa)) + 0.5; if (x < -20 || x > W + 20) return;
      const on = cur && cur.id === f.id, col = on ? C.beatNum : f.kind === "auto" ? C.flagAuto : C.flag;
      ctx.strokeStyle = col; ctx.lineWidth = on ? 2 : 1; ctx.beginPath(); ctx.moveTo(x, FLAGS - 2); ctx.lineTo(x, H); ctx.stroke(); ctx.lineWidth = 1;
      ctx.fillStyle = col; ctx.beginPath(); ctx.moveTo(x, 1); ctx.lineTo(x + 16, 1); ctx.lineTo(x + 12, 7); ctx.lineTo(x + 16, 13); ctx.lineTo(x, 13); ctx.closePath(); ctx.fill();
      ctx.fillStyle = C.flagText; ctx.font = "bold 10px system-ui, sans-serif"; ctx.fillText(String(n + 1), x + 2, 7.5);
    });
    // replaced-after band: everything after the chosen flag will be replaced by the next Record
    if (cur) {
      const x = xOf(A.flagAbs(cur));
      if (x < W) { ctx.fillStyle = C.dangerTint; ctx.fillRect(Math.max(0, x), yB, Math.min(W, xEnd) - Math.max(0, x), H - yB); }
    }
    // hover line
    if (tl.hoverX >= 0 && !tl.drag) { ctx.strokeStyle = C.hover; ctx.beginPath(); ctx.moveTo(tl.hoverX + 0.5, yR); ctx.lineTo(tl.hoverX + 0.5, H); ctx.stroke(); }
    // playhead
    const hx = Math.round(xOf(tl.head)) + 0.5;
    ctx.strokeStyle = C.head; ctx.lineWidth = 2; ctx.beginPath(); ctx.moveTo(hx, yR); ctx.lineTo(hx, H); ctx.stroke(); ctx.lineWidth = 1;
    ctx.fillStyle = C.head; ctx.beginPath(); ctx.moveTo(hx - 6, yR); ctx.lineTo(hx + 6, yR); ctx.lineTo(hx, yR + 8); ctx.closePath(); ctx.fill();
  }

  // ------------------------------------------------------------------ preview + playhead
  let vid = null, seekPending = null, seeking = false;
  function info() {
    const A = api(), at = locate(tl.head), b = beatAt(at.i, at.t);
    $("tlTime").textContent = tc(tl.head);
    $("tlTotal").textContent = tc(tl.total);
    $("tlFrame").textContent = `frame ${Math.round(tl.head * FPS)}`;
    $("tlWhere").textContent = `${tl.prog.length > 1 ? `Clip ${at.c + 1}/${tl.prog.length} · ` : ""}Part ${at.i + 1} · ${tc(at.t)} · ${b.beat ? "beat " + b.beat : "no scene data"}${b.blank ? " (blank)" : ""}`;
    $("tlSay").textContent = sayOf(tl.parts[at.i], b.beat).replace(/\(pause\)/gi, "⏸");
    const cur = A.resumeFlag();
    $("tlPicked").textContent = cur ? `Next Record continues from ⚑${A.flagNo(cur)} · ${tc(A.flagAbs(cur))} · beat ${cur.beat}` : "No flag chosen — the next Record starts a new session";
    const near = flagNear(tl.head);
    $("tlDel").disabled = !near && !cur;
    $("tlPlay").textContent = tl.playing ? "❚❚" : "▶";
    // the editing row
    const range = tl.markIn != null && tl.markOut != null && Math.abs(tl.markOut - tl.markIn) > 0.02;
    $("tlCutRange").disabled = !range;
    $("tlDelClip").disabled = !(range || (tl.sel >= 0 && tl.sel < tl.prog.length));
    $("tlUndo").disabled = !(tl.hist && tl.hist.canUndo); $("tlRedo").disabled = !(tl.hist && tl.hist.canRedo);
    const plist = partList(), edited = tl.edits && !E.isIdentity(tl.edits, plist);
    $("tlReset").disabled = !edited;
    const orig = tl.parts.reduce((s, p) => s + p.len, 0), crop = tl.edits && tl.edits.crop;
    $("tlEditSum").textContent = edited ? `Edited: ${tc(tl.total)} of ${tc(orig)}${tl.prog.length > 1 ? ` · ${tl.prog.length} clips` : ""}${crop ? ` · crop ${crop.w}×${crop.h}` : ""} — Export → Finish writes exactly this`
      : range ? `Range ${tc(Math.min(tl.markIn, tl.markOut))} – ${tc(Math.max(tl.markIn, tl.markOut))} · X cuts it` : "Not edited";
    $("tlCrop").classList.toggle("on", !!crop || tl.cropOpen);
  }
  function setHead(abs, opts = {}) {
    tl.head = clamp(abs, 0, tl.total);
    if (opts.follow !== false) ensureVisible(tl.head);
    if (!opts.fromVideo) previewAt(tl.head);
    info(); draw();
  }
  function ensureVisible(abs) {
    const W = wrap.clientWidth, x = abs * tl.pps;
    if (x < tl.scroll + 30) wrap.scrollLeft = Math.max(0, x - W * 0.25);
    else if (x > tl.scroll + W - 30) wrap.scrollLeft = x - W * 0.75;
  }
  // the preview URL of a part: unique per project + take version, so no cache can hand back another project's video
  const srcOf = (p) => `/live/seekable?part=${encodeURIComponent(p.name)}${p.project ? "&p=" + encodeURIComponent(p.project) : ""}${p.stamp ? "&v=" + encodeURIComponent(p.stamp.split(":").slice(-2).join("-")) : ""}`;
  function previewAt(abs) {
    if (!vid || !tl.parts.length || !tl.prog.length) return;
    const at = locate(abs), p = tl.parts[at.i], src = srcOf(p);
    tl.clipIdx = at.c;
    if (tl.partIdx !== at.i || tl.src !== src) {
      tl.partIdx = at.i; tl.src = src;
      vid.src = src;
      vid.load();
    }
    seekPending = at.t;
    if (!seeking) doSeek();
  }
  function doSeek() {
    if (seekPending == null || !vid) return;
    if (vid.readyState < 1) return; // loadedmetadata will call again
    seeking = true;
    try { vid.currentTime = seekPending; } catch (_) { seeking = false; }
    seekPending = null;
  }
  function play() {
    if (!tl.parts.length || !tl.prog.length) return;
    if (tl.head >= tl.total - 0.02) setHead(0);
    tl.playing = true; previewAt(tl.head);
    vid.play().catch(() => { tl.playing = false; info(); });
    info(); tick();
  }
  function pause() { tl.playing = false; if (vid) vid.pause(); info(); }
  function tick() {
    if (!tl.playing || !tl.open) return;
    const c = tl.prog[tl.clipIdx];
    if (c && !seeking && vid.readyState >= 2) {
      const t = vid.currentTime, end = c.in + c.len;
      if (t >= end - 0.01 || vid.ended) { // the end of this clip (an edit cut or a flag cut) → the next clip, like Finish
        const nx = tl.prog[tl.clipIdx + 1];
        if (nx && nx.part === c.part && Math.abs(nx.in - end) < 0.02 && !vid.ended) { tl.clipIdx += 1; tl.head = nx.off + (t - nx.in); } // a split: keep playing
        else if (nx) { setHead(nx.off + 0.001); vid.play().catch(() => {}); }
        else { setHead(tl.total); pause(); return; }
      } else { tl.head = c.off + (t - c.in); ensureVisible(tl.head); info(); draw(); }
    }
    requestAnimationFrame(tick);
  }

  // ------------------------------------------------------------------ flags
  function flagNear(abs, px = 6) {
    const A = api();
    return A.sortedFlags().find((f) => { const fa = A.flagAbs(f); return fa != null && Math.abs(fa - abs) * tl.pps <= px; }) || null;
  }
  function flagHere() {
    const A = api(), at = locate(tl.head), b = beatAt(at.i, at.t);
    if (!tl.parts.length) return null;
    const f = A.makeFlag(tl.parts[at.i].seg, at.t, b.beat || 1, b.blank, "flag"); // a flag needs a beat to record on from
    if (f.isNew) A.setStatus(`⚑${A.flagNo(f)} at ${tc(tl.head)} (beat ${b.beat})`); else f.kind = "flag";
    A.pick(f.id); A.saveSession(); info(); draw();
    return f;
  }
  function deleteFlag() {
    const A = api(), f = flagNear(tl.head) || A.resumeFlag();
    if (!f) return;
    const n = A.flagNo(f); A.deleteFlag(f.id); A.setStatus(`Deleted ⚑${n}`); info(); draw();
  }
  function moveFlag(f, abs) {
    const at = locate(abs), b = beatAt(at.i, at.t);
    f.seg = tl.parts[at.i].seg; f.t = +at.t.toFixed(3); f.beat = b.beat || f.beat || 1; f.blank = b.blank; if (f.kind === "auto") f.kind = "flag";
  }
  function jumpFlag(dir) {
    const A = api(), xs = A.sortedFlags().map((f) => A.flagAbs(f)).filter((x) => x != null && isFinite(x));
    const t = dir < 0 ? xs.filter((x) => x < tl.head - 0.005).pop() : xs.find((x) => x > tl.head + 0.005);
    if (t != null) setHead(t);
  }
  function jumpBeat(dir) {
    // a beat change a few ms after a part start (the recorder logs beat 1 at t≈0.01) is the same spot: one stop
    const ts = snapTargets().filter((s) => ["beat", "part", "start", "cut", "end"].includes(s.kind)).map((s) => s.t).sort((a, b) => a - b)
      .filter((t, i, a) => i === 0 || t - a[i - 1] > 0.05);
    const t = dir < 0 ? ts.filter((x) => x < tl.head - 0.005).pop() : ts.find((x) => x > tl.head + 0.005);
    if (t != null) setHead(t);
  }
  function jumpPause(dir) {
    const ts = snapTargets().filter((s) => s.kind === "pause").map((s) => s.t).sort((a, b) => a - b);
    const t = dir < 0 ? ts.filter((x) => x < tl.head - 0.005).pop() : ts.find((x) => x > tl.head + 0.005);
    if (t != null) setHead(t);
  }
  function recordFromHere() {
    const A = api();
    if (A.recording()) return;
    const f = flagNear(tl.head, 2) || flagHere();
    if (!f) return;
    A.pick(f.id); close(); A.startRecording();
  }

  // ------------------------------------------------------------------ zoom
  function zoom(factor, anchorX) {
    const W = wrap.clientWidth, ax = anchorX == null ? xOf(tl.head) : anchorX;
    const anchorT = (ax + tl.scroll) / tl.pps;
    tl.pps = clamp(tl.pps * factor, MIN_PPS, MAX_PPS);
    $("tlZoom").value = String(Math.log(tl.pps));
    spacer.style.width = Math.max(W, Math.ceil(tl.total * tl.pps) + 40) + "px";
    wrap.scrollLeft = Math.max(0, anchorT * tl.pps - ax);
    tl.scroll = wrap.scrollLeft; draw();
  }
  function fit() {
    const W = wrap.clientWidth - 40;
    tl.pps = clamp(W / Math.max(1, tl.total), MIN_PPS, MAX_PPS);
    $("tlZoom").value = String(Math.log(tl.pps));
    resize(); wrap.scrollLeft = 0; tl.scroll = 0; draw();
  }

  // ------------------------------------------------------------------ crop (one rectangle on the 1920×1080 finish frame)
  const FW = 1920, FH = 1080;
  let cropDraft = null; // the rectangle while the panel is open (committed on each change's end)
  function curCrop() { return (tl.edits && tl.edits.crop) || null; }
  function setCropOpen(on) {
    tl.cropOpen = !!on;
    const pnl = $("tlCropPanel"), layer = $("tlCropLayer");
    if (pnl) pnl.hidden = !on;
    if (layer) layer.hidden = !on;
    if (on) cropDraft = Object.assign({ x: 0, y: 0, w: FW, h: FH }, curCrop() || {});
    syncCropUi();
  }
  function syncCropUi() {
    const box = $("tlVidBox"); if (!box || !vid) return;
    const c = tl.cropOpen ? cropDraft : curCrop();
    // the preview: while cropping, the whole frame with the rectangle; otherwise exactly the cropped picture
    const colW = box.parentElement ? box.parentElement.clientWidth || 480 : 480;
    const maxH = Math.max(160, Math.round(window.innerHeight * 0.36));
    if (!tl.cropOpen && c) {
      const ratio = c.w / c.h;
      let w = colW, h = w / ratio; if (h > maxH) { h = maxH; w = h * ratio; }
      Object.assign(box.style, { width: Math.round(w) + "px", height: Math.round(h) + "px" });
      Object.assign(vid.style, { position: "absolute", width: (FW / c.w) * 100 + "%", height: (FH / c.h) * 100 + "%", left: (-c.x / c.w) * 100 + "%", top: (-c.y / c.h) * 100 + "%", borderRadius: "0", aspectRatio: "auto" });
      box.classList.add("cropped");
    } else {
      let w = colW, h = w * FH / FW; if (h > maxH) { h = maxH; w = h * FW / FH; }
      Object.assign(box.style, { width: Math.round(w) + "px", height: Math.round(h) + "px" });
      Object.assign(vid.style, { position: "", width: "", height: "", left: "", top: "", borderRadius: "", aspectRatio: "" });
      box.classList.remove("cropped");
    }
    if (tl.cropOpen && cropDraft) {
      const r = $("tlCropRect");
      Object.assign(r.style, { left: (cropDraft.x / FW) * 100 + "%", top: (cropDraft.y / FH) * 100 + "%", width: (cropDraft.w / FW) * 100 + "%", height: (cropDraft.h / FH) * 100 + "%" });
      const set = (id, v) => { const el = $(id); if (el && document.activeElement !== el) el.value = String(Math.round(v)); };
      set("tlCropL", cropDraft.x); set("tlCropT", cropDraft.y); set("tlCropR", FW - cropDraft.x - cropDraft.w); set("tlCropB", FH - cropDraft.y - cropDraft.h);
      $("tlCropSize").textContent = `${cropDraft.w}×${cropDraft.h}${cropDraft.w >= FW && cropDraft.h >= FH ? " (no crop)" : ""}`;
      const asp = $("tlCropAspect"); if (asp && document.activeElement !== asp) asp.value = cropDraft.aspect || "free";
      r.classList.toggle("locked", !!cropDraft.aspect);
    }
    info();
  }
  function commitCrop(rect, msg) {
    const c = E.clampCrop(rect);
    cropDraft = Object.assign({ x: 0, y: 0, w: FW, h: FH }, c || {});
    const ok = commit(E.setCrop(tl.edits, c), null, { quietNoop: true });
    syncCropUi();
    if (ok) api().setStatus(msg || (c ? `Crop ${c.w}×${c.h} — the finished video will be exactly this size · Ctrl+Z undoes` : "No crop — the full 1920×1080 frame"));
  }
  function cropFromInputs() {
    const n = (id) => Math.max(0, Number($(id).value) || 0);
    const l = n("tlCropL"), t = n("tlCropT"), r = n("tlCropR"), b = n("tlCropB");
    commitCrop({ x: l, y: t, w: FW - l - r, h: FH - t - b });
  }
  function cropPreset(v) {
    if (v === "free") { if (cropDraft) { delete cropDraft.aspect; commitCrop(Object.assign({}, cropDraft)); } return; }
    const cx = cropDraft ? (cropDraft.x + cropDraft.w / 2) / FW : 0.5, cy = cropDraft ? (cropDraft.y + cropDraft.h / 2) / FH : 0.5;
    commitCrop(E.cropPreset(v, cx, cy) || null, v === "16:9" ? "16:9 = the full frame (no crop)" : null);
  }
  function cropPointer(ev) { // drag the rectangle (move) or a handle (resize; corners only when an aspect is locked)
    const layer = $("tlCropLayer"), bx = layer.getBoundingClientRect();
    const h = ev.target && ev.target.dataset ? ev.target.dataset.h : "";
    if (!cropDraft) return;
    ev.preventDefault(); layer.setPointerCapture(ev.pointerId);
    const start = { x: ev.clientX, y: ev.clientY, r: Object.assign({}, cropDraft), h: h || (ev.target.id === "tlCropRect" ? "move" : "") };
    if (!start.h) return;
    const k = FW / bx.width;
    const move = (e) => {
      const dx = (e.clientX - start.x) * k, dy = (e.clientY - start.y) * k, r = Object.assign({}, start.r);
      const asp = r.aspect ? E.ASPECTS[r.aspect] : null;
      if (start.h === "move") { r.x = clamp(start.r.x + dx, 0, FW - r.w); r.y = clamp(start.r.y + dy, 0, FH - r.h); }
      else {
        let x0 = r.x, y0 = r.y, x1 = r.x + r.w, y1 = r.y + r.h;
        if (start.h.includes("w")) x0 = clamp(x0 + dx, 0, x1 - 64); if (start.h.includes("e")) x1 = clamp(x1 + dx, x0 + 64, FW);
        if (start.h.includes("n")) y0 = clamp(y0 + dy, 0, y1 - 64); if (start.h.includes("s")) y1 = clamp(y1 + dy, y0 + 64, FH);
        if (asp) { // keep the shape: the width decides, the height follows (anchored at the opposite corner)
          let w = x1 - x0, hh = (w * asp[1]) / asp[0];
          const maxH = start.h.includes("n") ? y1 : FH - y0;
          if (hh > maxH) { hh = maxH; w = (hh * asp[0]) / asp[1]; if (start.h.includes("w")) x0 = x1 - w; else x1 = x0 + w; }
          if (start.h.includes("n")) y0 = y1 - hh; else y1 = y0 + hh;
        }
        Object.assign(r, { x: x0, y: y0, w: x1 - x0, h: y1 - y0 });
      }
      cropDraft = r; syncCropUi();
    };
    const up = () => { layer.removeEventListener("pointermove", move); layer.removeEventListener("pointerup", up); layer.removeEventListener("pointercancel", up); commitCrop(Object.assign({}, cropDraft)); };
    layer.addEventListener("pointermove", move); layer.addEventListener("pointerup", up); layer.addEventListener("pointercancel", up);
  }

  // ------------------------------------------------------------------ open / close
  async function open(at) {
    const A = api();
    if (!A) return;
    if (!E) { A.setStatus("Timeline editing did not load — reload the Studio (Ctrl+R)", true); return; }
    if (A.recording()) { A.setStatus("Stop the recording to open the timeline", true); return; }
    if (tl.open) return; // already open (or loading): a second open would reload it and move the playhead
    if (!A.session() || !A.session().segments.length) { A.setStatus("Nothing recorded in this session yet — record first, then open the timeline", true); return; }
    const dlg = $("dlgTimeline");
    tl.open = true; dlg.showModal();
    const proj = (A.project ? A.project() : "").split(/[\\/]/).pop();
    $("tlTitle").textContent = `Timeline · ${proj ? proj + " · " : ""}${A.session().name}`;
    $("tlLoading").hidden = false;
    await load();
    $("tlLoading").hidden = true;
    // publish the parts, the edits, the zoom and the playhead in one step (nothing can act on a half-opened timeline)
    if (tl.pending) { tl.parts = tl.pending.parts; tl.loadedFor = tl.pending.key; setEditsState(tl.pending.edits); tl.pending = null; }
    if (tl.stale) A.setStatus("Another project was opened since this Studio page loaded — reload the Studio (Ctrl+R) to see its timeline", true);
    else if (tl.foreign) A.setStatus(`${tl.foreign} part(s) of this session were recorded for another project — shown without scenes`, "warn");
    tl.partIdx = -1;
    syncCropUi();
    fit();
    const cur = A.resumeFlag(), ca = cur ? A.flagAbs(cur) : null;
    setHead(at != null ? at : ca != null && isFinite(ca) ? ca : tl.total);
    wrap.focus();
  }
  function close() {
    pause(); tl.open = false; setCropOpen(false);
    if (vid) { vid.removeAttribute("src"); vid.load(); } tl.partIdx = -1; tl.src = "";
    const dlg = $("dlgTimeline"); if (dlg.open) dlg.close();
  }

  // ------------------------------------------------------------------ wiring
  function clipEdgeAt(x) { // a clip edge within EDGE_PX of x in the clips lane → { i, edge }
    let best = null;
    for (const c of tl.prog) {
      for (const [edge, t] of [["in", c.off], ["out", c.off + c.len]]) {
        const d = Math.abs(xOf(t) - x);
        if (d <= EDGE_PX && (!best || d < best.d || (d === best.d && edge === (x < xOf(t) ? "out" : "in")))) best = { i: c.i, edge, d };
      }
    }
    return best;
  }
  function init() {
    cv = $("tlCanvas"); ctx = cv.getContext("2d"); wrap = $("tlScroll"); spacer = $("tlSpacer"); vid = $("tlVideo");
    vid.addEventListener("loadedmetadata", () => { seeking = false; doSeek(); });
    vid.addEventListener("seeked", () => { seeking = false; if (seekPending != null) doSeek(); });
    vid.addEventListener("error", () => { seeking = false; });
    wrap.addEventListener("scroll", () => { tl.scroll = wrap.scrollLeft; draw(); });
    window.addEventListener("resize", () => { if (tl.open) { resize(); syncCropUi(); } });
    wrap.addEventListener("wheel", (ev) => {
      if (ev.ctrlKey || ev.metaKey || ev.altKey) { ev.preventDefault(); zoom(ev.deltaY < 0 ? 1.18 : 1 / 1.18, ev.offsetX); }
      else if (Math.abs(ev.deltaY) > Math.abs(ev.deltaX)) { ev.preventDefault(); wrap.scrollLeft += ev.deltaY; }
    }, { passive: false });
    const evX = (ev) => ev.clientX - cv.getBoundingClientRect().left;
    const inClips = (y) => y >= FLAGS + RULER && y < FLAGS + RULER + CLIPS;
    cv.addEventListener("pointerdown", (ev) => {
      const A = api(), x = evX(ev), abs = absAtX(x);
      cv.setPointerCapture(ev.pointerId);
      const f = ev.offsetY < FLAGS + RULER ? flagNear(abs, 8) : null;
      const edge = inClips(ev.offsetY) ? clipEdgeAt(x) : null;
      if (f && ev.offsetY < FLAGS) { tl.drag = { kind: "flag", f, moved: false }; A.pick(f.id); }
      else if (edge) { // trim: drag a clip's edge (ripple — what follows moves with it)
        if (tl.playing) pause();
        const c = tl.prog[edge.i];
        tl.drag = { kind: "trim", i: edge.i, edge: edge.edge, orig: tl.edits, c, moved: false };
        tl.sel = edge.i;
      } else if (inClips(ev.offsetY)) { // select the clip (and move the playhead there)
        tl.sel = locate(abs).c;
        tl.drag = { kind: "head" }; if (tl.playing) pause(); setHead(snap(abs, ev).t, { follow: false });
      } else { tl.drag = { kind: "head" }; if (tl.playing) pause(); setHead(snap(abs, ev).t, { follow: false }); }
      info(); draw();
    });
    cv.addEventListener("pointermove", (ev) => {
      const x = evX(ev); tl.hoverX = x;
      const d = tl.drag;
      if (d && d.kind === "trim") {
        const raw = (x + tl.scroll) / tl.pps; // program time under the pointer (the edit is made from the original edits)
        const T = snap(raw, ev, 9, { head: true }).t, c = d.c, p = tl.parts[partIndex(c.part)];
        const src = d.edge === "in" ? c.in + (T - c.off) : c.in + (T - c.off);
        const next = E.trim(d.orig, d.i, d.edge, src, p ? E.r3(p.len) : null);
        d.moved = true; setEditsState(next); tl.sel = d.i;
        const nc = tl.prog[d.i];
        $("tlHover").textContent = `${d.edge === "in" ? "start" : "end"} ${tc(d.edge === "in" ? nc.in : nc.in + nc.len)} · clip ${tc(nc.len)}`;
        resize(); setHead(d.edge === "in" ? nc.off : nc.off + nc.len, { follow: false });
        return;
      }
      const s = snap(absAtX(x), ev);
      $("tlHover").textContent = `${tc(s.t)}${s.kind && s.kind !== "flag" ? " · " + ({ beat: "beat start", pause: "pause", part: "part start", start: "start", cut: "cut", mark: "mark", end: "end" }[s.kind] || "") : ""}`;
      if (!d) {
        cv.style.cursor = (ev.offsetY < FLAGS && flagNear(absAtX(x), 8)) || (inClips(ev.offsetY) && clipEdgeAt(x)) ? "ew-resize" : "pointer";
        draw(); return;
      }
      if (d.kind === "head") setHead(s.t, { follow: false });
      else { d.moved = true; moveFlag(d.f, s.t); setHead(s.t, { follow: false }); }
    });
    cv.addEventListener("pointerup", () => {
      const d = tl.drag;
      if (d && d.kind === "flag" && d.moved) { api().saveSession(); api().setStatus(`Moved ⚑${api().flagNo(d.f)} to ${tc(api().flagAbs(d.f))}`); }
      if (d && d.kind === "trim") {
        const next = tl.edits; setEditsState(d.orig); tl.drag = null;
        if (d.moved) { const nc = E.program(next)[d.i]; commit(next, nc ? `Trimmed clip ${d.i + 1} to ${tc(nc.len)} — the video is now ${tc(E.total(next))} · Ctrl+Z undoes` : null, { sel: d.i, quietNoop: true }); }
        else { resize(); setHead(tl.head); }
      }
      tl.drag = null; info(); draw();
    });
    cv.addEventListener("pointerleave", () => { tl.hoverX = -1; $("tlHover").textContent = ""; draw(); });
    cv.addEventListener("dblclick", (ev) => { if (inClips(ev.offsetY)) return; setHead(snap(absAtX(evX(ev)), ev).t); flagHere(); });

    const on = (id, fn) => $(id).addEventListener("click", (ev) => { ev.preventDefault(); fn(ev); if (!tl.cropOpen || !$("tlCropPanel").contains(ev.target)) wrap.focus(); });
    on("tlPlay", () => (tl.playing ? pause() : play()));
    on("tlStart", () => setHead(0)); on("tlEnd", () => setHead(tl.total));
    on("tlBack1", () => setHead(tl.head - 1)); on("tlFwd1", () => setHead(tl.head + 1));
    on("tlBackF", () => setHead(tl.head - 1 / FPS)); on("tlFwdF", () => setHead(tl.head + 1 / FPS));
    on("tlPrevBeat", () => jumpBeat(-1)); on("tlNextBeat", () => jumpBeat(1));
    on("tlPrevFlag", () => jumpFlag(-1)); on("tlNextFlag", () => jumpFlag(1));
    on("tlPrevPause", () => jumpPause(-1)); on("tlNextPause", () => jumpPause(1));
    on("tlFlag", flagHere); on("tlDel", deleteFlag); on("tlRecord", recordFromHere);
    on("tlZoomIn", () => zoom(1.5)); on("tlZoomOut", () => zoom(1 / 1.5)); on("tlFit", fit);
    on("tlClose", close);
    // editing
    on("tlSplit", splitHere); on("tlDelClip", deleteSelection); on("tlTrimStart", () => trimHere("start")); on("tlTrimEnd", () => trimHere("end"));
    on("tlMarkIn", () => mark("in")); on("tlMarkOut", () => mark("out")); on("tlCutRange", cutMarked);
    on("tlUndo", undo); on("tlRedo", redo); on("tlReset", resetEdits);
    on("tlCrop", () => setCropOpen(!tl.cropOpen)); on("tlCropDone", () => setCropOpen(false)); on("tlCropReset", () => commitCrop(null));
    $("tlCropAspect").addEventListener("change", () => cropPreset($("tlCropAspect").value));
    for (const id of ["tlCropL", "tlCropT", "tlCropR", "tlCropB"]) $(id).addEventListener("change", cropFromInputs);
    $("tlCropLayer").addEventListener("pointerdown", cropPointer);
    $("tlZoom").addEventListener("input", () => zoom(Math.exp(+$("tlZoom").value) / tl.pps));
    $("tlSnapBeats").addEventListener("change", () => { tl.snapBeats = $("tlSnapBeats").checked; draw(); });
    $("tlSnapPauses").addEventListener("change", () => { tl.snapPauses = $("tlSnapPauses").checked; draw(); });
    $("dlgTimeline").addEventListener("cancel", (ev) => { ev.preventDefault(); if (tl.cropOpen) setCropOpen(false); else close(); });
    $("dlgTimeline").addEventListener("keydown", (ev) => {
      const tag = (ev.target && ev.target.tagName) || "";
      if ((tag === "INPUT" && ev.target.type !== "checkbox" && ev.target.type !== "range") || tag === "SELECT") return;
      const k = ev.key, sh = ev.shiftKey, lk = k.length === 1 ? k.toLowerCase() : k;
      if ((ev.ctrlKey || ev.metaKey) && !ev.altKey) { // undo / redo
        if (lk === "z" || lk === "y") { ev.preventDefault(); ev.stopPropagation(); if (lk === "y" || sh) redo(); else undo(); }
        return;
      }
      const map = {
        " ": () => (tl.playing ? pause() : play()), k: () => (tl.playing ? pause() : play()),
        l: play, j: () => { setHead(tl.head - 2); play(); },
        ArrowLeft: () => setHead(tl.head - (sh ? 1 : 1 / FPS)), ArrowRight: () => setHead(tl.head + (sh ? 1 : 1 / FPS)),
        ArrowUp: () => jumpBeat(-1), ArrowDown: () => jumpBeat(1), ",": () => jumpPause(-1), ".": () => jumpPause(1),
        Home: () => setHead(0), End: () => setHead(tl.total), "[": () => jumpFlag(-1), "]": () => jumpFlag(1),
        m: flagHere, a: flagHere, Enter: flagHere, Delete: deleteSelection, Backspace: deleteSelection,
        r: recordFromHere, "+": () => zoom(1.5), "=": () => zoom(1.5), "-": () => zoom(1 / 1.5), "0": fit,
        // editing
        s: splitHere, q: () => trimHere("start"), w: () => trimHere("end"), i: () => mark("in"), o: () => mark("out"),
        x: () => (sh ? clearMarks() : cutMarked()), c: () => setCropOpen(!tl.cropOpen),
        n: () => { $("tlSnapBeats").checked = !$("tlSnapBeats").checked; $("tlSnapPauses").checked = $("tlSnapBeats").checked; tl.snapBeats = tl.snapPauses = $("tlSnapBeats").checked; api().setStatus(tl.snapBeats ? "Snapping on" : "Snapping off"); draw(); },
        Escape: () => (tl.cropOpen ? setCropOpen(false) : close()),
      };
      const fn = map[k] || map[lk];
      if (!fn || ev.altKey) return;
      ev.preventDefault(); ev.stopPropagation();
      if (ev.repeat && /^(m|a|enter|r|delete|backspace|s|q|w|x)$/i.test(k)) return;
      fn();
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
  window.KhordegirTimeline = {
    open, close, get state() { return tl; }, setHead: (t) => setHead(t), flagHere, recordFromHere, fit, zoom,
    split: splitHere, deleteSelection, cutMarked, trimHere, mark, clearMarks, undo, redo, resetEdits,
    crop: (rect) => commitCrop(rect), cropPreset, openCrop: () => setCropOpen(true), closeCrop: () => setCropOpen(false),
  };
})();
