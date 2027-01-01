/* Camera-close prompter — the pure parts (no DOM, no audio): tokenising the script, the voice-activity pacer, the
   offline speech-to-script matcher, smooth scrolling and the mode fallback. camera-close.js drives them in the page;
   the tests run them in Node on synthetic transcripts (lib/prompterAlign.test.js, tests/test_camera_close_prompter.py).

   Layer 1 — voice-activity pacer (always works, zero dependencies): the mic level (RMS dBFS) against a calibrated noise
   floor says "speaking" / "silent"; while speaking the reading position moves at his words-per-minute, in silence it
   stops. The WPM is measured: every beat he finishes (and every stretch voice follow confirms) updates it.

   Layer 2 — voice follow: the words an offline recogniser heard (Vosk / faster-whisper, prompter_asr.py) are aligned
   with the script in a window around the current position (local alignment, fuzzy word similarity). Ad-libs and
   skipped words only cost a little; going back (re-reading a line) needs strong evidence, so a misheard word never
   throws the prompter backwards.

   Browser: window.KhPrompterAlign · Node: module.exports. */
(function (root) {
  "use strict";

  // ------------------------------------------------------------------ words
  const FA_D = "۰۱۲۳۴۵۶۷۸۹", AR_D = "٠١٢٣٤٥٦٧٨٩";
  function normWord(w) {
    let s = String(w == null ? "" : w).toLowerCase();
    s = s.replace(/[\u064B-\u065F\u0670\u0640]/g, "")           // Arabic/Persian diacritics, tatweel
      .replace(/[يى]/g, "ی").replace(/ك/g, "ک").replace(/[ۀة]/g, "ه").replace(/[أإآ]/g, "ا")
      .replace(/[\u200c\u200d\u200e\u200f]/g, "")               // ZWNJ etc.: "می‌روم" = "میروم"
      .replace(/[۰-۹]/g, (d) => String(FA_D.indexOf(d))).replace(/[٠-٩]/g, (d) => String(AR_D.indexOf(d)))
      .replace(/[’‘`´]/g, "'");
    s = s.replace(/[^\p{L}\p{N}']+/gu, "").replace(/^'+|'+$/g, "");
    return s;
  }
  const ONES = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven", "twelve",
    "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"];
  const TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy", "eighty", "ninety"];
  function under100(n) { return n < 20 ? [ONES[n]] : [TENS[Math.floor(n / 10)]].concat(n % 10 ? [ONES[n % 10]] : []); }
  function under1000(n) {
    const out = [];
    if (n >= 100) { out.push(ONES[Math.floor(n / 100)], "hundred"); n %= 100; if (!n) return out; }
    return out.concat(under100(n));
  }
  // how an English speaker says a number written in the script: 1941 → nineteen forty one, 2005 → two thousand five,
  // 250 → two hundred fifty, 12000 → twelve thousand. Beyond a million: the digits are kept (rare in narration).
  function numberWords(str) {
    const n = parseInt(str, 10);
    if (!isFinite(n) || n < 0 || n >= 1e6 || String(n) !== String(str).replace(/^0+(?=\d)/, "")) return [String(str)];
    if (n >= 1100 && n < 2000 || (n >= 2010 && n < 2100)) {          // a year: nineteen forty one, twenty twenty six
      const hi = Math.floor(n / 100), lo = n % 100;
      return under100(hi).concat(lo === 0 ? ["hundred"] : lo < 10 ? ["oh", ONES[lo]] : under100(lo));
    }
    if (n < 1000) return under1000(n);
    const th = Math.floor(n / 1000), rest = n % 1000;
    return under1000(th).concat(["thousand"], rest ? under1000(rest) : []);
  }
  // what a written token is spoken as (normalised words): "1941" → 4 words, "don't" → "don't", "U.S." → "us"
  function spokenForms(tok, lang) {
    const bits = String(tok == null ? "" : tok).split(/[-\u2010-\u2015/]+/).filter(Boolean);
    if (bits.length > 1) return [].concat(...bits.map((b) => spokenForms(b, lang)));   // "thirty-four" → thirty four
    const n = normWord(tok);
    if (!n) return [];
    if (/^\d+$/.test(n) && lang !== "fa") return numberWords(n);
    const m = /^(\d+)(st|nd|rd|th|s)$/.exec(n);
    if (m && lang !== "fa") return numberWords(m[1]);
    return [n];
  }
  const isFa = (t) => (String(t).match(/[\u0600-\u06FF]/g) || []).length > (String(t).match(/[A-Za-z]/g) || []).length;
  const langOf = (text) => (isFa(text) ? "fa" : "en");

  // stage cues the speaker never says: [pause 1s], (pause), [breath], {ssml}
  const CUE_RE = /\[[^\]]*\]|\{[^}]*\}|\(pause\)/gi;
  /* The script → display tokens + the flat spoken-word list the matcher aligns against.
     tokens: [{ text, cue, words: [spoken indices] }]; spoken: [normalised word]; owner[k] = token index of spoken word k. */
  function tokenize(text, lang) {
    const src = String(text == null ? "" : text);
    lang = lang || langOf(src);
    const tokens = [], spoken = [], owner = [];
    const parts = src.split(/(\[[^\]]*\]|\{[^}]*\}|\(pause\))/i);
    parts.forEach((part, pi) => {
      if (pi % 2) { if (!/^\{/.test(part)) tokens.push({ text: part, cue: true, words: [] }); return; }
      part.split(/\s+/).filter(Boolean).forEach((t) => {
        const forms = spokenForms(t, lang), words = [];
        forms.forEach((f) => { words.push(spoken.length); owner.push(tokens.length); spoken.push(f); });
        tokens.push({ text: t, cue: false, words });
      });
    });
    return { tokens, spoken, owner, lang };
  }
  const cleanText = (t) => String(t == null ? "" : t).replace(CUE_RE, " ").replace(/\s+/g, " ").trim();

  // ------------------------------------------------------------------ fuzzy word similarity
  const STOP = new Set(("a an the and or but of to in on at by for with from as is are was were be been it its this that these those "
    + "he she they we you i his her their our your my me him them us so if then than not no do did does had has have "
    + "و به از که در را این آن با است بود برای تا هم یک بر من او ما شما آنها می").split(" "));
  function lev(a, b) {
    if (a === b) return 0;
    const m = a.length, n = b.length;
    if (!m) return n; if (!n) return m;
    let prev = new Array(n + 1), cur = new Array(n + 1);
    for (let j = 0; j <= n; j++) prev[j] = j;
    for (let i = 1; i <= m; i++) {
      cur[0] = i;
      for (let j = 1; j <= n; j++) cur[j] = Math.min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
      const t = prev; prev = cur; cur = t;
    }
    return prev[n];
  }
  // 0…1: 1 = the same word; recognisers mangle endings ("walls" / "wall", "paved" / "pave"), names ("Edo" / "eado")
  function similarity(a, b) {
    if (!a || !b) return 0;
    if (a === b) return 1;
    if (STOP.has(a) || STOP.has(b)) return 0;                       // a short function word must match exactly
    const L = Math.max(a.length, b.length);
    if (Math.min(a.length, b.length) >= 4 && (a.startsWith(b) || b.startsWith(a))) return 0.8;
    if (L < 4) return 0;
    const r = 1 - lev(a, b) / L;
    return r >= 0.7 ? r : 0;
  }
  // how much a matched word is worth: long content words are strong evidence, "the" / "و" almost none
  const weight = (w) => (STOP.has(w) ? 0.45 : Math.min(2, 0.8 + 0.2 * w.length));

  /* One matcher step. spoken: the script's normalised words; cur: index of the next word he should say; heard: the
     recognised words so far in this beat (finals + the live partial), newest last. Returns { pos, score, moved } where
     pos is the index after the last word he said, or null when the heard words do not place him anywhere reliably. */
  const DEF = { tail: 6, back: 30, ahead: 40, gapScript: 0.6, gapHeard: 0.75, mismatch: 0.7, minScore: 1.6,
    farAhead: 12, farMin: 2.6, backMin: 3.0, aheadCost: 0.03, backCost: 0.08, jitter: 2 };
  function alignStep(spoken, cur, heard, opts) {
    const o = Object.assign({}, DEF, opts || {});
    const H = (heard || []).map(normWord).filter((w) => w && w !== "unk" && w !== "[unk]");
    if (!H.length || !spoken || !spoken.length) return null;
    const R = H.slice(-o.tail), m = R.length;
    cur = Math.max(0, Math.min(spoken.length, cur | 0));
    const lo = Math.max(0, cur - o.back), hi = Math.min(spoken.length, cur + o.ahead), n = hi - lo;
    if (n <= 0) return null;
    // Smith–Waterman local alignment: rows = heard words, columns = script words in the window
    let prev = new Float64Array(n + 1), row = new Float64Array(n + 1);
    const rows = [];
    for (let i = 1; i <= m; i++) {
      row = new Float64Array(n + 1);
      for (let j = 1; j <= n; j++) {
        const sw = spoken[lo + j - 1], s = similarity(R[i - 1], sw);
        const diag = prev[j - 1] + (s > 0 ? s * weight(sw) : -o.mismatch);
        row[j] = Math.max(0, diag, prev[j] - o.gapHeard, row[j - 1] - o.gapScript);
      }
      rows.push(row); prev = row;
    }
    // the alignment must end at (or just before) the newest heard word: that is where he is now
    let best = null;
    for (let back = 0; back <= Math.min(2, m - 1); back++) {
      const r = rows[m - 1 - back];
      for (let j = 1; j <= n; j++) {
        if (r[j] <= 0) continue;
        // a column only counts where the script word itself matched (no trailing script gap)
        const sw = spoken[lo + j - 1];
        if (!similarity(R[m - 1 - back], sw)) continue;
        const pos = lo + j, d = pos - cur;
        let sc = r[j] - back * o.gapHeard;
        const raw = sc;
        sc -= d >= 0 ? d * o.aheadCost : -d * o.backCost;
        const need = d < -o.jitter ? o.backMin : d > o.farAhead ? o.farMin : o.minScore;
        if (raw < need) continue;
        if (!best || sc > best.score) best = { pos, score: sc, raw };
      }
    }
    if (!best) return null;
    const d = best.pos - cur;
    if (d < 0 && d >= -o.jitter) return { pos: cur, score: best.score, moved: false }; // a revised partial: stay put
    return { pos: best.pos, score: best.score, moved: best.pos !== cur };
  }

  /* Re-sync after a stall (or when the windowed matcher finds nothing): the newest run of ≥ minRun heard words that
     match CONSECUTIVE script words, anywhere in the beat (not only the window). A run needs at least one content word
     (not only "the / of / و"), and when the same run occurs more than once in the beat the one nearest `near` wins
     (ties → later). Returns { pos, score, run } (pos = index after the last matched script word) or null. */
  function resyncStep(spoken, heard, opts) {
    const o = Object.assign({ minRun: 3, tail: 8, near: null }, opts || {});
    const H = (heard || []).map(normWord).filter((w) => w && w !== "unk" && w !== "[unk]").slice(-o.tail);
    if (H.length < o.minRun || !spoken || !spoken.length) return null;
    let best = null;
    // the run must end at the newest heard word (or the one before it): that is where he is now
    for (let endH = H.length - 1; endH >= Math.max(o.minRun - 1, H.length - 2); endH--) {
      for (let j = spoken.length - 1; j >= 0; j--) {
        let k = 0, content = 0, sc = 0;
        while (endH - k >= 0 && j - k >= 0) {
          const s = similarity(H[endH - k], spoken[j - k]);
          if (!s) break;
          if (!STOP.has(spoken[j - k])) content++;
          sc += s * weight(spoken[j - k]); k++;
        }
        if (k < o.minRun || !content) continue;
        const pos = j + 1, dist = o.near == null ? 0 : Math.abs(pos - o.near);
        const cand = { pos, score: sc - (H.length - 1 - endH) * 0.75, run: k, dist };
        if (!best || cand.score > best.score + 1e-9 || (Math.abs(cand.score - best.score) < 1e-9 && cand.dist < best.dist)) best = cand;
      }
      if (best) break;
    }
    return best ? { pos: best.pos, score: best.score, run: best.run } : null;
  }

  // ------------------------------------------------------------------ layer 1: voice-activity pacer
  const PDEF = { wpm: 150, minWpm: 80, maxWpm: 260, calibSec: 1.2, onDb: 10, offDb: 6, hangSec: 0.35, peakGapSec: 1.0, floorRise: 0.8, absMin: -70, silenceDb: -100 };
  function createPacer(opts) {
    const o = Object.assign({}, PDEF, opts || {});
    return { o, wpm: clamp(o.wpm, o.minWpm, o.maxWpm), rate: 1, floor: null, calib: [], calibT: 0, speaking: false, hang: 0,
      voiced: 0, pos: 0, paused: false, lastDb: -120, below: 0 };
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  /* one audio frame: db = RMS dBFS of the mic, dt = seconds since the last frame. Moves st.pos (in words) while he
     speaks. Returns st. Pure apart from mutating st. */
  function pacerStep(st, db, dt) {
    const o = st.o;
    dt = clamp(+dt || 0, 0, 0.5);
    db = isFinite(db) ? db : o.silenceDb;
    st.lastDb = db;
    if (st.floor === null) {                          // calibrating: the room before he starts (20th percentile)
      st.calib.push(db); st.calibT += dt;
      if (st.calibT < o.calibSec) return st;
      const s = st.calib.slice().sort((a, b) => a - b);
      st.floor = Math.max(o.silenceDb, s[Math.floor(s.length * 0.2)]);
      st.calib = [];
    }
    const on = Math.max(st.floor + o.onDb, o.absMin), off = Math.max(st.floor + o.offDb, o.absMin - 4);
    if (db >= on) { st.speaking = true; st.hang = o.hangSec; st.below = 0; }
    else {
      st.below += dt;
      // speech peaks above "on" at least every second; a steady level between off and on (a fan) is not speech
      if (db < off || st.below > o.peakGapSec) { st.hang -= dt; if (st.hang <= 0) { st.speaking = false; st.hang = 0; } }
    }
    // the floor follows the room: down at once, up slowly and only in silence (a fan switched on, a window opened)
    if (db < st.floor) st.floor = Math.max(o.silenceDb, db);
    else if (!st.speaking) st.floor = Math.min(db, st.floor + o.floorRise * dt);
    if (st.speaking && !st.paused) { st.pos += (st.wpm * st.rate / 60) * dt; st.voiced += dt; }
    return st;
  }
  // a measured stretch: `words` said in `voicedSec` of speech → his WPM (moving average, clamped)
  function pacerLearn(st, words, voicedSec) {
    if (!(words >= 4) || !(voicedSec >= 1.5)) return st.wpm;
    const w = clamp(60 * words / voicedSec, st.o.minWpm, st.o.maxWpm);
    st.wpm = 0.65 * st.wpm + 0.35 * w;
    if (Math.abs(st.wpm - w) < 0.5) st.wpm = w;
    return st.wpm;
  }

  // ------------------------------------------------------------------ smooth scrolling + lines
  // exponential approach: no jumps, settles in ~3·tau; a target closer than half a pixel snaps
  function smoothTo(current, target, dt, tau) {
    const t = tau > 0 ? tau : 0.18;
    const next = current + (target - current) * (1 - Math.exp(-Math.max(0, dt) / t));
    return Math.abs(target - next) < 0.5 ? target : next;
  }
  /* tops: each word token's top offset (px) in reading order → lines [{ top, first, last }]; a new line starts where the
     top moves down by more than a few pixels. */
  function groupLines(tops) {
    const lines = [];
    (tops || []).forEach((t, i) => {
      const L = lines[lines.length - 1];
      if (!L || t > L.top + 4) lines.push({ top: t, first: i, last: i }); else L.last = i;
    });
    return lines;
  }
  function lineIndexOf(lines, tokenIdx) {
    for (let i = lines.length - 1; i >= 0; i--) if (tokenIdx >= lines[i].first) return i;
    return 0;
  }

  // ------------------------------------------------------------------ mode + fallback
  /* pref: "auto" | "follow" | "pace" | "manual"; asr: { engine } from /live/asr/status (engine null = no model);
     mic: a microphone is available. → { mode, reason } — follow needs a model and a mic, pace needs a mic. */
  function chooseMode(pref, asr, mic) {
    const p = ["auto", "follow", "pace", "manual"].includes(pref) ? pref : "auto";
    if (p === "manual") return { mode: "manual", reason: "" };
    if (!mic) return { mode: "manual", reason: "no microphone — manual scroll (+ / − speed, Space pause)" };
    if (p === "pace") return { mode: "pace", reason: "" };
    const engine = asr && asr.engine;
    if (engine) return { mode: "follow", reason: "" };
    const why = (asr && asr.reason) || "no offline speech model installed";
    return { mode: "pace", reason: `${why} — following your voice level instead` };
  }

  const API = { normWord, numberWords, spokenForms, tokenize, cleanText, langOf, similarity, weight, lev, alignStep, resyncStep,
    createPacer, pacerStep, pacerLearn, smoothTo, groupLines, lineIndexOf, chooseMode, STOP, DEF, PDEF };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  else root.KhPrompterAlign = API;
})(typeof window !== "undefined" ? window : globalThis);
