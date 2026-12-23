/* Khordegir Studio — Timeline: choose a flag precisely.
 *
 * Shows the session as it will be finished (every part up to its flag cut, then the next part), with a video preview,
 * a waveform, the beats as labelled regions and every flag. Scrub, play, step by frame, zoom, snap to beat starts and
 * to pauses in your voice, drag flags, and "Record from here".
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
  const FPS = 30, MIN_PPS = 4, MAX_PPS = 600;
  const RULER = 22, BEATS = 30, WAVE = 96, FLAGS = 18, H = FLAGS + RULER + BEATS + WAVE + 8;
  const tl = {
    open: false, parts: [], total: 0, pps: 40, scroll: 0, head: 0, playing: false, partIdx: -1,
    snapBeats: true, snapPauses: true, drag: null, hoverX: -1, loadedFor: "",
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
  function locate(abs) { // program time → { i, t } (part index, seconds on that part's clock)
    abs = clamp(abs, 0, tl.total);
    for (let i = 0; i < tl.parts.length; i += 1) {
      const p = tl.parts[i];
      if (abs < p.off + p.len || i === tl.parts.length - 1) return { i, t: clamp(abs - p.off, 0, p.len) };
    }
    return { i: 0, t: 0 };
  }
  const absOf = (i, t) => (tl.parts[i] ? tl.parts[i].off + t : t);
  function beatAt(i, t) { // the beat (and blank) on screen at part-time t; beat 0 = no scene data for this part
    const ev = (tl.parts[i] && tl.parts[i].events) || [];
    let cur = ev[0] || { beat: 0, blank: false };
    for (const e of ev) { if (e.t <= t + 1e-6) cur = e; else break; }
    return { beat: cur.beat, blank: !!cur.blank };
  }

  // ------------------------------------------------------------------ data
  function reset() { // nothing of a previous open (another session, another project) may survive
    tl.parts = []; tl.total = 0; tl.head = 0; tl.scroll = 0; tl.partIdx = -1; tl.drag = null; tl.loadedFor = ""; tl.foreign = 0; tl.stale = false; tl.src = "";
    if (vid) { vid.pause(); vid.removeAttribute("src"); vid.load(); }
    $("tlSay").textContent = ""; $("tlWhere").textContent = ""; $("tlPicked").textContent = "";
    if (ctx) { ctx.setTransform(1, 0, 0, 1, 0, 0); ctx.clearRect(0, 0, cv.width, cv.height); }
  }
  async function load() {
    const A = api(), sess = A.session(), project = A.project ? A.project() : "";
    reset();
    if (!sess || !sess.segments.length) return false;
    const key = project + "|" + sess.name + "|" + sess.segments.map((s) => s.name + ":" + s.keep).join(",");
    let off = 0;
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
      parts.push({ i, name: sg.name, stamp: info.stamp || "", project, off, len, dur, own, peaks: info.peaks || [], ppsData: info.pps || 100, events, pauses: findPauses(info.peaks || [], info.pps || 100, len) });
      off += len;
    }
    tl.pending = { parts, total: off, key };
    return true;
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
  function snapTargets() {
    const out = [];
    for (const p of tl.parts) {
      out.push({ t: p.off, kind: "part" });
      if (tl.snapBeats) {
        let prev = null;
        for (const e of p.events) {
          if (e.t > p.len) break;
          if (!prev || e.beat !== prev.beat || !!e.blank !== !!prev.blank) out.push({ t: p.off + e.t, kind: "beat", beat: e.beat });
          prev = e;
        }
      }
      if (tl.snapPauses) for (const z of p.pauses) out.push({ t: p.off + z.mid, kind: "pause" });
    }
    for (const f of api().sortedFlags()) out.push({ t: api().flagAbs(f), kind: "flag" });
    out.push({ t: tl.total, kind: "end" });
    return out;
  }
  function snap(abs, ev, px = 9) {
    if (ev && ev.shiftKey) return { t: abs, kind: "" }; // Shift = no snapping
    let best = null;
    for (const s of snapTargets()) {
      const d = Math.abs(s.t - abs) * tl.pps;
      if (d <= px && (!best || d < best.d)) best = { ...s, d };
    }
    return best ? { t: best.t, kind: best.kind } : { t: abs, kind: "" };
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
    labelBg: "rgba(0,0,0,.45)", label: "#cfcac0", outside: "rgba(0,0,0,.5)", flagAuto: "#8d8a83", flag: "#e8b93a", flagText: "#111", hover: "rgba(255,255,255,.25)", head: "#ff3b30" };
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
    const yR = FLAGS, yB = FLAGS + RULER, yW = yB + BEATS, x0 = xOf(0), xEnd = xOf(tl.total);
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
    // parts: beats lane + waveform
    tl.parts.forEach((p) => {
      const px0 = xOf(p.off), px1 = xOf(p.off + p.len);
      if (px1 < 0 || px0 > W) return;
      // beats
      const ev = p.events;
      if (!ev.length) { // no beat timings for this part: say so — never borrow another video's (or beat 1's) scenes
        ctx.fillStyle = C.empty; ctx.fillRect(px0, yB + 2, Math.max(1, px1 - px0 - 1), BEATS - 4);
        ctx.fillStyle = C.emptyText; ctx.font = "italic 11px system-ui, sans-serif";
        ctx.fillText(p.own ? "No scene data for this part (no beat timings)" : "Recorded for another project — no scene data", Math.max(px0, 0) + 8, yB + BEATS / 2);
      }
      for (let k = 0; k < ev.length; k += 1) {
        const a = Math.max(0, ev[k].t), b = Math.min(p.len, k + 1 < ev.length ? ev[k + 1].t : p.len);
        if (b <= a) continue;
        const bx0 = xOf(p.off + a), bx1 = xOf(p.off + b);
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
        for (const z of p.pauses) ctx.fillRect(xOf(p.off + z.a), yW, Math.max(1, (z.b - z.a) * tl.pps), WAVE);
      }
      // waveform
      const mid = yW + WAVE / 2, amp = WAVE / 2 - 4;
      ctx.fillStyle = C.wave;
      const xa = Math.max(0, Math.floor(px0)), xb = Math.min(W, Math.ceil(px1));
      for (let x = xa; x < xb; x += 1) {
        const t0 = (x + tl.scroll) / tl.pps - p.off, t1 = (x + 1 + tl.scroll) / tl.pps - p.off;
        const k0 = Math.floor(t0 * p.ppsData), k1 = Math.max(k0 + 1, Math.floor(t1 * p.ppsData));
        let m = 0; for (let k = k0; k < k1 && k < p.peaks.length; k += 1) if (k >= 0 && p.peaks[k] > m) m = p.peaks[k];
        const h = Math.max(1, (Math.sqrt(m / 255)) * amp); // sqrt: quiet speech stays visible
        ctx.fillRect(x, mid - h, 1, h * 2);
      }
      // part boundary + label
      if (p.i > 0) {
        ctx.strokeStyle = C.danger; ctx.setLineDash([4, 3]); ctx.beginPath(); ctx.moveTo(Math.round(px0) + 0.5, yB); ctx.lineTo(Math.round(px0) + 0.5, H); ctx.stroke(); ctx.setLineDash([]);
      }
      ctx.fillStyle = C.labelBg; ctx.fillRect(Math.max(px0, 0) + 2, yW + 2, 44, 15);
      ctx.fillStyle = C.label; ctx.font = "10px system-ui, sans-serif"; ctx.fillText(`Part ${p.i + 1}`, Math.max(px0, 0) + 6, yW + 10);
    });
    // outside the program
    ctx.fillStyle = C.outside; if (x0 > 0) ctx.fillRect(0, yR, x0, H); if (xEnd < W) ctx.fillRect(xEnd, yR, W - xEnd, H);
    // flags
    const fl = A.sortedFlags(), cur = A.resumeFlag();
    fl.forEach((f, n) => {
      const x = Math.round(xOf(A.flagAbs(f))) + 0.5; if (x < -20 || x > W + 20) return;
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
    $("tlWhere").textContent = `Part ${at.i + 1} · ${tc(at.t)} · ${b.beat ? "beat " + b.beat : "no scene data"}${b.blank ? " (blank)" : ""}`;
    $("tlSay").textContent = sayOf(tl.parts[at.i], b.beat).replace(/\(pause\)/gi, "⏸");
    const cur = A.resumeFlag();
    $("tlPicked").textContent = cur ? `Next Record continues from ⚑${A.flagNo(cur)} · ${tc(A.flagAbs(cur))} · beat ${cur.beat}` : "No flag chosen — the next Record starts a new session";
    const near = flagNear(tl.head);
    $("tlDel").disabled = !near && !cur;
    $("tlPlay").textContent = tl.playing ? "❚❚" : "▶";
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
    if (!vid || !tl.parts.length) return;
    const at = locate(abs), p = tl.parts[at.i], src = srcOf(p);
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
    if (!tl.parts.length) return;
    if (tl.head >= tl.total - 0.02) setHead(0);
    tl.playing = true; previewAt(tl.head);
    vid.play().catch(() => { tl.playing = false; info(); });
    info(); tick();
  }
  function pause() { tl.playing = false; if (vid) vid.pause(); info(); }
  function tick() {
    if (!tl.playing || !tl.open) return;
    const p = tl.parts[tl.partIdx];
    if (p && !seeking && vid.readyState >= 2) {
      const t = vid.currentTime;
      if (t >= p.len - 0.01 || vid.ended) { // reached this part's flag cut → continue in the next part, like Finish will
        if (tl.partIdx + 1 < tl.parts.length) { setHead(tl.parts[tl.partIdx + 1].off + 0.001); vid.play().catch(() => {}); }
        else { setHead(tl.total); pause(); return; }
      } else { tl.head = p.off + t; ensureVisible(tl.head); info(); draw(); }
    }
    requestAnimationFrame(tick);
  }

  // ------------------------------------------------------------------ flags
  function flagNear(abs, px = 6) {
    const A = api();
    return A.sortedFlags().find((f) => Math.abs(A.flagAbs(f) - abs) * tl.pps <= px) || null;
  }
  function flagHere() {
    const A = api(), at = locate(tl.head), b = beatAt(at.i, at.t);
    if (!tl.parts.length) return null;
    const f = A.makeFlag(at.i, at.t, b.beat || 1, b.blank, "flag"); // a flag needs a beat to record on from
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
    f.seg = at.i; f.t = +at.t.toFixed(3); f.beat = b.beat || f.beat || 1; f.blank = b.blank; if (f.kind === "auto") f.kind = "flag";
  }
  function jumpFlag(dir) {
    const A = api(), xs = A.sortedFlags().map((f) => A.flagAbs(f));
    const t = dir < 0 ? xs.filter((x) => x < tl.head - 0.005).pop() : xs.find((x) => x > tl.head + 0.005);
    if (t != null) setHead(t);
  }
  function jumpBeat(dir) {
    // a beat change a few ms after a part start (the recorder logs beat 1 at t≈0.01) is the same spot: one stop
    const ts = snapTargets().filter((s) => s.kind === "beat" || s.kind === "part" || s.kind === "end").map((s) => s.t).sort((a, b) => a - b)
      .filter((t, i, a) => i === 0 || t - a[i - 1] > 0.05);
    const t = dir < 0 ? ts.filter((x) => x < tl.head - 0.005).pop() : ts.find((x) => x > tl.head + 0.005);
    if (t != null) setHead(t);
  }
  function jumpPause(dir) {
    const ts = [];
    tl.parts.forEach((p) => p.pauses.forEach((z) => ts.push(p.off + z.mid)));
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

  // ------------------------------------------------------------------ open / close
  async function open(at) {
    const A = api();
    if (!A) return;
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
    // publish the parts, the zoom and the playhead in one step (nothing can act on a half-opened timeline)
    if (tl.pending) { tl.parts = tl.pending.parts; tl.total = tl.pending.total; tl.loadedFor = tl.pending.key; tl.pending = null; }
    if (tl.stale) A.setStatus("Another project was opened since this Studio page loaded — reload the Studio (Ctrl+R) to see its timeline", true);
    else if (tl.foreign) A.setStatus(`${tl.foreign} part(s) of this session were recorded for another project — shown without scenes`, "warn");
    tl.partIdx = -1;
    fit();
    const cur = A.resumeFlag();
    setHead(at != null ? at : cur ? A.flagAbs(cur) : tl.total);
    wrap.focus();
  }
  function close() {
    pause(); tl.open = false;
    if (vid) { vid.removeAttribute("src"); vid.load(); } tl.partIdx = -1; tl.src = "";
    const dlg = $("dlgTimeline"); if (dlg.open) dlg.close();
  }

  // ------------------------------------------------------------------ wiring
  function init() {
    cv = $("tlCanvas"); ctx = cv.getContext("2d"); wrap = $("tlScroll"); spacer = $("tlSpacer"); vid = $("tlVideo");
    vid.addEventListener("loadedmetadata", () => { seeking = false; doSeek(); });
    vid.addEventListener("seeked", () => { seeking = false; if (seekPending != null) doSeek(); });
    vid.addEventListener("error", () => { seeking = false; });
    wrap.addEventListener("scroll", () => { tl.scroll = wrap.scrollLeft; draw(); });
    window.addEventListener("resize", () => tl.open && resize());
    wrap.addEventListener("wheel", (ev) => {
      if (ev.ctrlKey || ev.metaKey || ev.altKey) { ev.preventDefault(); zoom(ev.deltaY < 0 ? 1.18 : 1 / 1.18, ev.offsetX); }
      else if (Math.abs(ev.deltaY) > Math.abs(ev.deltaX)) { ev.preventDefault(); wrap.scrollLeft += ev.deltaY; }
    }, { passive: false });
    const evX = (ev) => ev.clientX - cv.getBoundingClientRect().left;
    cv.addEventListener("pointerdown", (ev) => {
      const A = api(), x = evX(ev), abs = absAtX(x);
      cv.setPointerCapture(ev.pointerId);
      const f = ev.offsetY < FLAGS + RULER ? flagNear(abs, 8) : null;
      if (f && ev.offsetY < FLAGS) { tl.drag = { kind: "flag", f, moved: false }; A.pick(f.id); }
      else { tl.drag = { kind: "head" }; if (tl.playing) pause(); setHead(snap(abs, ev).t, { follow: false }); }
      info(); draw();
    });
    cv.addEventListener("pointermove", (ev) => {
      const x = evX(ev); tl.hoverX = x;
      const s = snap(absAtX(x), ev);
      $("tlHover").textContent = `${tc(s.t)}${s.kind && s.kind !== "flag" ? " · " + { beat: "beat start", pause: "pause", part: "part start", end: "end" }[s.kind] : ""}`;
      if (!tl.drag) { cv.style.cursor = ev.offsetY < FLAGS && flagNear(absAtX(x), 8) ? "ew-resize" : "pointer"; draw(); return; }
      if (tl.drag.kind === "head") setHead(s.t, { follow: false });
      else { tl.drag.moved = true; moveFlag(tl.drag.f, s.t); setHead(s.t, { follow: false }); }
    });
    cv.addEventListener("pointerup", () => {
      if (tl.drag && tl.drag.kind === "flag" && tl.drag.moved) { api().saveSession(); api().setStatus(`Moved ⚑${api().flagNo(tl.drag.f)} to ${tc(api().flagAbs(tl.drag.f))}`); }
      tl.drag = null; info(); draw();
    });
    cv.addEventListener("pointerleave", () => { tl.hoverX = -1; $("tlHover").textContent = ""; draw(); });
    cv.addEventListener("dblclick", (ev) => { setHead(snap(absAtX(evX(ev)), ev).t); flagHere(); });

    const on = (id, fn) => $(id).addEventListener("click", (ev) => { ev.preventDefault(); fn(ev); wrap.focus(); });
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
    $("tlZoom").addEventListener("input", () => zoom(Math.exp(+$("tlZoom").value) / tl.pps));
    $("tlSnapBeats").addEventListener("change", () => { tl.snapBeats = $("tlSnapBeats").checked; draw(); });
    $("tlSnapPauses").addEventListener("change", () => { tl.snapPauses = $("tlSnapPauses").checked; draw(); });
    $("dlgTimeline").addEventListener("cancel", (ev) => { ev.preventDefault(); close(); });
    $("dlgTimeline").addEventListener("keydown", (ev) => {
      const tag = (ev.target && ev.target.tagName) || "";
      if (tag === "INPUT" && ev.target.type !== "checkbox" && ev.target.type !== "range") return;
      const k = ev.key, sh = ev.shiftKey;
      const map = {
        " ": () => (tl.playing ? pause() : play()), k: () => (tl.playing ? pause() : play()), K: () => (tl.playing ? pause() : play()),
        l: play, L: play, j: () => { setHead(tl.head - 2); play(); }, J: () => { setHead(tl.head - 2); play(); },
        ArrowLeft: () => setHead(tl.head - (sh ? 1 : 1 / FPS)), ArrowRight: () => setHead(tl.head + (sh ? 1 : 1 / FPS)),
        ArrowUp: () => jumpBeat(-1), ArrowDown: () => jumpBeat(1), ",": () => jumpPause(-1), ".": () => jumpPause(1),
        Home: () => setHead(0), End: () => setHead(tl.total), "[": () => jumpFlag(-1), "]": () => jumpFlag(1),
        m: flagHere, M: flagHere, a: flagHere, A: flagHere, Enter: flagHere, Delete: deleteFlag, Backspace: deleteFlag,
        r: recordFromHere, R: recordFromHere, "+": () => zoom(1.5), "=": () => zoom(1.5), "-": () => zoom(1 / 1.5), "0": fit,
        s: () => { $("tlSnapBeats").checked = !$("tlSnapBeats").checked; $("tlSnapPauses").checked = $("tlSnapBeats").checked; tl.snapBeats = tl.snapPauses = $("tlSnapBeats").checked; draw(); },
        Escape: close,
      };
      const fn = map[k] || map[k.toLowerCase && k.length === 1 ? k.toLowerCase() : k];
      if (!fn || ev.ctrlKey || ev.metaKey || ev.altKey) return;
      ev.preventDefault(); ev.stopPropagation();
      if (ev.repeat && /^(m|M|a|A|Enter|r|R|Delete|Backspace)$/.test(k)) return;
      fn();
    });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
  window.KhordegirTimeline = { open, close, get state() { return tl; }, setHead: (t) => setHead(t), flagHere, recordFromHere, fit, zoom };
})();
