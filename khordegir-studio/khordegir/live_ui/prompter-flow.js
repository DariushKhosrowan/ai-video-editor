/* Camera-close prompter v2 — pure layout + auto-advance logic (no DOM, no audio). Shared by every recording surface
   (/studio, desktop, editor recording window, phone /prompter) through camera-close.js.

   * centredStripStyle(widthPct): the strip is ALWAYS horizontally centred; the width setting only changes width.
   * reverseFlowLines(lines, cur, keep): "reverse flow" (default layout) — the current line at the TOP (nearest the
     lens) with the upcoming words, the lines already spoken stacked BELOW it newest first, dimmed by age, never
     removed instantly. A re-read (cur moves back) simply makes that line current again.
   * createAdvance / advanceStep: auto next slide/beat once the last words of the beat were spoken, after a short
     grace (default 0.6 s, 0.4–0.8) or a pause; never mid-sentence; an ad-lib pause mid-beat never advances.

   Browser: window.KhPrompterFlow · Node: module.exports. */
(function (root) {
  "use strict";

  const WIDTH_DEF = 50, WIDTH_MIN = 30, WIDTH_MAX = 100;
  function clampWidth(pct) {
    const n = Number(pct);
    if (!isFinite(n)) return WIDTH_DEF;
    return Math.max(WIDTH_MIN, Math.min(WIDTH_MAX, Math.round(n)));
  }
  function centredStripStyle(widthPct) {
    const w = clampWidth(widthPct);
    return { width: w + "vw", left: "50%", right: "auto", marginLeft: "0", marginRight: "0",
      transform: "translateX(-50%)", textAlign: "center" };
  }

  const AGE_OPACITY = [1, 0.78, 0.64, 0.54, 0.46, 0.4];
  /* lines: array of line objects/strings in script order; cur: index of the line being read.
     Returns [{idx, role:'current'|'past', age, opacity}] top to bottom: current first, then past newest first.
     keep is clamped to 3..5 (default 4). */
  function reverseFlowLines(lines, cur, keep) {
    const n = (lines || []).length;
    if (!n) return [];
    const k = Math.max(3, Math.min(5, keep == null ? 4 : keep | 0));
    const c = Math.max(0, Math.min(n - 1, cur | 0));
    const out = [{ idx: c, role: "current", age: 0, opacity: 1 }];
    for (let a = 1; a <= k && c - a >= 0; a++) {
      out.push({ idx: c - a, role: "past", age: a, opacity: AGE_OPACITY[Math.min(a, AGE_OPACITY.length - 1)] });
    }
    return out;
  }
  /* classic: current line on top, the next lines below it (the v1 layout) */
  function classicLines(lines, cur, show) {
    const n = (lines || []).length, s = Math.max(1, show || 3), c = Math.max(0, Math.min(n - 1, cur | 0));
    const out = [];
    for (let i = c; i < Math.min(n, c + s); i++) out.push({ idx: i, role: i === c ? "current" : "next", age: 0, opacity: i === c ? 1 : 0.7 });
    return out;
  }

  // ------------------------------------------------------------------ auto-advance
  const ADEF = { graceSec: 0.6, minGrace: 0.4, maxGrace: 0.8, pauseSec: 0.35 };
  const SENT_END = /[.!?؟…。]["'”’»)]*$/;
  function createAdvance(opts) {
    const o = Object.assign({}, ADEF, opts || {});
    o.graceSec = Math.max(o.minGrace, Math.min(o.maxGrace, o.graceSec));
    return { o, reachedAt: null, fired: false };
  }
  /* st: from createAdvance; ev: {pos, total, words?, t, speaking, enabled}
       pos   — index after the last word matched in the current beat (from alignStep)
       total — number of spoken words in the beat
       t     — now in seconds; speaking — voice level says he is talking.
     Returns true exactly once when the beat should advance. */
  function advanceStep(st, ev) {
    if (!ev || ev.enabled === false || st.fired) return false;
    const total = ev.total | 0;
    if (total <= 0) return false;
    const atEnd = (ev.pos | 0) >= total;  // the beat's final word itself was matched (never mid-sentence)
    if (!atEnd) { st.reachedAt = null; return false; }
    if (st.reachedAt == null) st.reachedAt = ev.t;
    const waited = ev.t - st.reachedAt;
    // after the last word: advance after the grace, or sooner once a real pause follows it
    if (waited >= st.o.graceSec || (!ev.speaking && waited >= Math.min(st.o.pauseSec, st.o.graceSec))) {
      st.fired = true;
      return true;
    }
    return false;
  }
  function resetAdvance(st) { st.reachedAt = null; st.fired = false; }
  function endsSentence(word) { return SENT_END.test(String(word || "")); }

  const API = { clampWidth, centredStripStyle, reverseFlowLines, classicLines, createAdvance, advanceStep, resetAdvance,
    endsSentence, WIDTH_DEF, AGE_OPACITY };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  else root.KhPrompterFlow = API;
})(typeof window !== "undefined" ? window : this);
