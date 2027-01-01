/* history_timeline — the historical documentary timeline scene (Phase 4.1; schema.json "history_scene": true).
   Draws a scene's `chronology` on a time axis: parallel lanes, period bars for ranges, point events, BCE/CE ticks
   (never a year 0), uncertain ends drawn honestly (feathered circa edge, faded decade/century band, chevron for an
   open end, dashed "?" stub for an unknown end), certainty styling, a playhead and a camera over the time axis.

   The first block is the timeline engine, Stage.history.timeline: the JS twin of khordegir/history/timeline_math.py
   (and of the date parser in khordegir/history/dates.py), the same operations in the same order;
   tests/test_history_timeline.py runs this file in node and compares. It lives in the template file so that no
   locked Stage file (stage.html) changes; constants come from HISTORY_CONTRACT.timeline (generated from Python).
   Everything is a pure function of the slide data and the seek time: no clock, no Math.random. */
(function () {
  "use strict";
  const root = typeof window !== "undefined" ? window : globalThis;
  const S = root.Stage;
  const H = S && S.history;
  if (!H || !H.contract || !H.contract.timeline) return;
  const TC = H.contract.timeline;
  const LAY = TC.layout;
  const TL = {};

  /* ------------------------------------------------------------------ dates (twin of history/dates.py) */
  const PRECISIONS = ["day", "month", "year", "circa", "decade", "century"];
  const CALENDARS = ["unspecified", "julian", "gregorian", "proleptic_gregorian"];
  const ERA_ALIASES = { BCE: "BCE", BC: "BCE", CE: "CE", AD: "CE" };
  const ERA_RE = "(?:B\\.?C\\.?E\\.?|B\\.?C\\.?|C\\.?E\\.?|A\\.?D\\.?)";
  const CAL_SUFFIX = /^(.*?)\s*\[\s*([a-z_]+)\s*\]$/;
  const CENTURY = new RegExp("^(\\d+)(?:st|nd|rd|th)\\s+century(?:\\s+(" + ERA_RE + "))?$", "i");
  const DECADE = new RegExp("^(\\d+)0s(?:\\s+(" + ERA_RE + "))?$", "i");
  const CIRCA = /^(?:c\.|ca\.|circa\b|ca\b|c\b|~)\s*(.+)$/i;
  const YMD = new RegExp("^(?:(" + ERA_RE + ")\\s+)?(-?\\d+)(?:\\s+(" + ERA_RE + "))?(?:-(\\d{1,2})(?:-(\\d{1,2}))?)?$", "i");
  const isInt = (v) => typeof v === "number" && Number.isInteger(v);
  const mod = (a, n) => ((a % n) + n) % n;
  const fail = (msg) => { throw new Error("date: " + msg); };
  TL.astro = (year, era) => (era === "CE" ? year : 1 - year);
  TL.fromAstro = (ay) => (ay >= 1 ? [ay, "CE"] : [1 - ay, "BCE"]);
  function leap(ay, cal) {
    if (cal === "gregorian" || cal === "proleptic_gregorian") return mod(ay, 4) === 0 && (mod(ay, 100) !== 0 || mod(ay, 400) === 0);
    return mod(ay, 4) === 0;
  }
  function daysIn(ay, m, cal) { return m === 2 ? (leap(ay, cal) ? 29 : 28) : [4, 6, 9, 11].indexOf(m) >= 0 ? 30 : 31; }
  const centuryOf = (year) => Math.floor((year - 1) / 100) + 1;
  function mkDate(o) {
    const d = { year: o.year, era: o.era };
    if (o.month != null) d.month = o.month;
    if (o.day != null) d.day = o.day;
    d.precision = o.precision || "year";
    d.calendar = o.calendar || "unspecified";
    if (!isInt(d.year)) fail("year must be an integer");
    if (d.era !== "BCE" && d.era !== "CE") fail("era must be BCE or CE");
    if (d.year === 0) fail("year 0 does not exist in BCE/CE numbering");
    if (d.year < 0) fail("negative year: write the era instead");
    if (PRECISIONS.indexOf(d.precision) < 0) fail("unknown precision " + d.precision);
    if (CALENDARS.indexOf(d.calendar) < 0) fail("unknown calendar " + d.calendar);
    const wantMonth = d.precision === "day" || d.precision === "month";
    if (wantMonth !== (d.month != null)) fail("precision " + d.precision + (wantMonth ? " needs a month" : " cannot have a month"));
    if ((d.precision === "day") !== (d.day != null)) fail("precision " + d.precision + " and day disagree");
    const ay = TL.astro(d.year, d.era);
    if (d.month != null && !(isInt(d.month) && d.month >= 1 && d.month <= 12)) fail("month must be 1-12");
    if (d.day != null && !(isInt(d.day) && d.day >= 1 && d.day <= daysIn(ay, d.month, d.calendar))) fail("day outside its month");
    if (d.precision === "decade" && d.year % 10 !== 0) fail("a decade is written by its first year");
    if (d.precision === "century") {
      const c = centuryOf(d.year);
      if (d.year !== (d.era === "CE" ? 100 * (c - 1) + 1 : 100 * c)) fail("a century date is stored by its first year");
    }
    if (d.calendar === "gregorian") {
      const k = [ay, d.month || 12, d.day || 31], g = [1582, 10, 15];
      if (k[0] < g[0] || (k[0] === g[0] && (k[1] < g[1] || (k[1] === g[1] && k[2] < g[2])))) fail("before the Gregorian calendar");
    }
    return d;
  }
  function era(tok) {
    if (tok == null) return "CE";
    const e = ERA_ALIASES[String(tok).toUpperCase().replace(/\./g, "")];
    if (!e) fail("unknown era " + tok);
    return e;
  }
  function parseDateText(text, calendar) {
    let s = String(text).trim().split(/\s+/).join(" ");
    if (!s) fail("empty date");
    let m = CAL_SUFFIX.exec(s);
    if (m) { s = m[1]; calendar = m[2]; }
    m = CENTURY.exec(s);
    if (m) {
      const c = parseInt(m[1], 10), e = era(m[2]);
      if (c === 0) fail("there is no 0th century");
      return mkDate({ year: e === "CE" ? 100 * (c - 1) + 1 : 100 * c, era: e, precision: "century", calendar });
    }
    m = DECADE.exec(s);
    if (m) return mkDate({ year: parseInt(m[1], 10) * 10, era: era(m[2]), precision: "decade", calendar });
    let precision = null;
    m = CIRCA.exec(s);
    if (m) { s = m[1].trim(); precision = "circa"; }
    m = YMD.exec(s);
    if (!m) fail("cannot read date '" + text + "'");
    if (m[1] && m[3]) fail("date names its era twice");
    const month = m[4] ? parseInt(m[4], 10) : null, day = m[5] ? parseInt(m[5], 10) : null;
    if (precision === "circa" && month != null) fail("circa applies to a year");
    if (precision == null) precision = day != null ? "day" : month != null ? "month" : "year";
    return mkDate({ year: parseInt(m[2], 10), era: era(m[1] || m[3]), month, day, precision, calendar });
  }
  const DATE_KEYS = ["year", "era", "month", "day", "precision", "calendar", "century"];
  function parseDateObj(o) {
    Object.keys(o).forEach((k) => { if (DATE_KEYS.indexOf(k) < 0) fail("unknown date field " + k); });
    const eIn = o.era == null ? "CE" : o.era;
    const e = typeof eIn === "string" ? ERA_ALIASES[eIn.toUpperCase().replace(/\./g, "")] : null;
    if (!e) fail("era must be BCE or CE");
    const calendar = o.calendar == null ? "unspecified" : o.calendar;
    if (o.century != null) {
      if (o.year != null) fail("give either year or century");
      if (!(isInt(o.century) && o.century >= 1)) fail("century must be an integer >= 1");
      if ((o.precision || "century") !== "century") fail("a century date has precision 'century'");
      return mkDate({ year: e === "CE" ? 100 * (o.century - 1) + 1 : 100 * o.century, era: e, precision: "century", calendar });
    }
    if (o.year == null) fail("a date needs a year");
    const precision = o.precision || (o.day != null ? "day" : o.month != null ? "month" : "year");
    return mkDate({ year: o.year, era: e, month: o.month, day: o.day, precision, calendar });
  }
  TL.parseDate = function (v) {
    if (v == null || typeof v === "boolean") fail("not a date");
    if (typeof v === "number") {
      if (!Number.isInteger(v)) fail("year must be a whole number");
      if (v === 0) fail("year 0 does not exist in BCE/CE numbering");
      if (v < 0) fail("negative year: write the era instead");
      return mkDate({ year: v, era: "CE", precision: "year" });
    }
    if (typeof v === "string") return parseDateText(v, "unspecified");
    if (typeof v === "object" && !Array.isArray(v)) {
      if ("start" in v || "end" in v) fail("a range was given where a single date is expected");
      return parseDateObj(v);
    }
    return fail("not a date");
  };
  function parseEnd(v) {
    if (typeof v === "string") {
      const t = v.trim().toLowerCase();
      if (t === "open" || t === "..") return "open";
      if (t === "unknown" || t === "?") return "unknown";
    }
    if (v == null) fail("a range end is missing");
    return TL.parseDate(v);
  }
  TL.parseTemporal = function (v) {
    let r = null;
    if (v && typeof v === "object" && !Array.isArray(v) && ("start" in v || "end" in v)) {
      Object.keys(v).forEach((k) => { if (k !== "start" && k !== "end") fail("unknown range field " + k); });
      if (!("start" in v) || !("end" in v)) fail("a range needs both start and end");
      r = { start: parseEnd(v.start), end: parseEnd(v.end) };
    } else if (typeof v === "string" && v.indexOf("/") >= 0) {
      const parts = v.split("/");
      if (parts.length !== 2) fail("one '/' between start and end");
      r = { start: parseEnd(parts[0]), end: parseEnd(parts[1]) };
    } else {
      return TL.parseDate(v);
    }
    if (typeof r.start === "object" && typeof r.end === "object") {
      const a = TL.dateSpan(r.start)[0], b = TL.dateSpan(r.end)[1];
      if (a >= b) fail("range end is before its start");
    }
    return r;
  };
  const isRange = (v) => v && typeof v === "object" && "start" in v;

  /* ------------------------------------------------------------------ time positions */
  TL.dateSpan = function (d) {
    const ay = TL.astro(d.year, d.era);
    if (d.precision === "day") return [ay + (d.month - 1) / 12 + (d.day - 1) / 372, ay + (d.month - 1) / 12 + d.day / 372];
    if (d.precision === "month") return [ay + (d.month - 1) / 12, ay + d.month / 12];
    if (d.precision === "decade") {
      const lo = d.era === "CE" ? d.year : d.year + 9, hi = d.era === "CE" ? d.year + 9 : d.year;
      return [TL.astro(lo, d.era), TL.astro(hi, d.era) + 1];
    }
    if (d.precision === "century") {
      const c = centuryOf(d.year);
      if (d.era === "CE") return [100 * (c - 1) + 1, 100 * c + 1];
      return [TL.astro(100 * c, "BCE"), TL.astro(100 * (c - 1) + 1, "BCE") + 1];
    }
    return [ay, ay + 1];
  };
  const endStyle = (d) => (typeof d !== "object" ? d : d.precision === "circa" ? "circa"
    : (d.precision === "decade" || d.precision === "century") ? "band" : "hard");
  TL.geometry = function (v, domain) {
    if (!isRange(v)) {
      const sp = TL.dateSpan(v);
      return { kind: "point", lo: sp[0], hi: sp[1], at: (sp[0] + sp[1]) / 2, style: endStyle(v) };
    }
    const ss = endStyle(v.start), es = endStyle(v.end);
    let sOuter, sInner, eInner, eOuter;
    if (typeof v.start === "object") { const sp = TL.dateSpan(v.start); sOuter = sp[0]; sInner = ss === "band" ? sp[1] : sp[0]; }
    else { sOuter = sInner = ss === "open" ? domain[0] : null; }
    if (typeof v.end === "object") { const sp = TL.dateSpan(v.end); eInner = es === "band" ? sp[0] : sp[1]; eOuter = sp[1]; }
    else { eInner = eOuter = es === "open" ? domain[1] : null; }
    if (sInner === null && eInner === null) { sInner = eInner = domain[0]; }
    if (sInner === null) { sOuter = sInner = eInner; }
    if (eInner === null) { eInner = eOuter = sInner; }
    if (sInner > eInner) { const mid = (sInner + eInner) / 2; sInner = eInner = mid; }
    return { kind: "range", start: { style: ss, outer: sOuter, inner: sInner }, end: { style: es, inner: eInner, outer: eOuter } };
  };

  /* ------------------------------------------------------------------ display text */
  function ordinal(n) {
    const suf = (mod(n, 100) >= 10 && mod(n, 100) <= 20) ? "th" : ({ 1: "st", 2: "nd", 3: "rd" }[mod(n, 10)] || "th");
    return n + suf;
  }
  TL.displayYear = (year, e) => year + " " + e;
  TL.yearLabel = function (t) { const ye = TL.fromAstro(Math.floor(t)); return TL.displayYear(ye[0], ye[1]); };
  TL.displayDate = function (d) {
    let s;
    if (d.precision === "century") s = ordinal(centuryOf(d.year)) + " century " + d.era;
    else if (d.precision === "decade") s = d.year + "s " + d.era;
    else {
      s = TL.displayYear(d.year, d.era);
      if (d.precision === "circa") s = "c. " + s;
      if (d.month != null) s = TC.months[d.month - 1] + " " + s;
      if (d.day != null) s = d.day + " " + s;
    }
    if (d.calendar !== "unspecified") s += " (" + d.calendar.replace(/_/g, " ") + ")";
    return s;
  };
  TL.displayTemporal = function (v) {
    if (!isRange(v)) return TL.displayDate(v);
    const end = (e) => (typeof e === "object" ? TL.displayDate(e) : e === "open" ? "…" : "?");
    return end(v.start) + " – " + end(v.end);
  };
  TL.dateLine = function (item, v) {
    const lab = item.date_label;
    const s = lab != null && lab !== "" ? String(lab) : TL.displayTemporal(v);
    const note = TC.certainty_note[String(item.certainty || "")];
    return s + (note ? " · " + note : "");
  };
  /* A range whose start scrolled off the left edge keeps its label in view, but never past its own bar end
     (minus the label) — so it stays inside the extent the stacking reserved (no new collision at any zoom). */
  TL.labelX = function (lx, barRight, w, pad) {
    if (lx >= pad) return lx;
    const lim = lx > barRight - w ? lx : barRight - w;
    return pad < lim ? pad : lim;
  };
  TL.textWidth = (text, font) => Array.from(String(text)).length * font * LAY.char_em;

  /* ------------------------------------------------------------------ axis + ticks */
  TL.frame = function (W, Hh) {
    const k = (W < Hh ? W : Hh) / 1080;
    return { k, x0: (LAY.margin_x + LAY.gutter) * k, x1: W - LAY.margin_x * k, y0: LAY.top * k, y1: Hh - LAY.bottom * k, w: W, h: Hh };
  };
  TL.xOf = (t, view, fr) => fr.x0 + (t - view[0]) * (fr.x1 - fr.x0) / (view[1] - view[0]);
  TL.tickStep = function (ppy, minPx) {
    for (const s of TC.tick_steps) if (s * ppy >= minPx) return s;
    return TC.tick_steps[TC.tick_steps.length - 1];
  };
  TL.ticks = function (lo, hi, step) {
    const out = [];
    for (let k = Math.max(1, Math.ceil(lo / step)); k <= Math.floor(hi / step); k++) out.push({ t: k * step, year: k * step, era: "CE" });
    for (let k = Math.max(1, Math.ceil((1 - hi) / step)); k <= Math.floor((1 - lo) / step); k++) out.push({ t: 1 - k * step, year: k * step, era: "BCE" });
    if (lo <= 1 && 1 <= hi && out.every((tk) => Math.abs(tk.t - 1) >= LAY.era_tick_min * step)) out.push({ t: 1, year: 1, era: "CE" });
    out.sort((a, b) => a.t - b.t);
    out.forEach((tk) => { tk.label = TL.displayYear(tk.year, tk.era); });
    return out;
  };
  TL.axisTicks = function (view, fr) {
    const ppy = (fr.x1 - fr.x0) / (view[1] - view[0]);
    const step = TL.tickStep(ppy, LAY.min_tick_px * fr.k);
    const out = TL.ticks(view[0], view[1], step);
    out.forEach((tk) => { tk.x = TL.xOf(tk.t, view, fr); tk.step = step; });
    return out;
  };

  /* ------------------------------------------------------------------ camera over time */
  TL.window = function (spec) {
    if (!spec || typeof spec !== "object" || !("start" in spec) || !("end" in spec)) fail("a view is {start, end}");
    const lo = TL.dateSpan(TL.parseDate(spec.start))[0], hi = TL.dateSpan(TL.parseDate(spec.end))[1];
    if (!(lo < hi)) fail("view end must be after its start");
    return [lo, hi];
  };
  TL.clampView = function (lo, hi, domain) {
    const dspan = domain[1] - domain[0];
    let span = hi - lo;
    span = span < TC.min_span_years ? TC.min_span_years : span;
    span = span > dspan ? dspan : span;
    let c = (lo + hi) / 2;
    const half = span / 2;
    c = c < domain[0] + half ? domain[0] + half : c > domain[1] - half ? domain[1] - half : c;
    return [c - half, c + half];
  };
  TL.viewAt = function (time, move, domain) {
    if (!move) return [domain[0], domain[1]];
    const a = TL.clampView(move.from[0], move.from[1], domain), b = TL.clampView(move.to[0], move.to[1], domain);
    const dur = +move.duration_s || 0, at = +move.at_s || 0;
    const p = dur <= 0 ? 1 : (time - at) / dur;
    const e = H.ease(move.ease || H.contract.default_ease, p);
    const ca = (a[0] + a[1]) / 2, cb = (b[0] + b[1]) / 2, sa = a[1] - a[0], sb = b[1] - b[0];
    const span = Math.exp(Math.log(sa) + (Math.log(sb) - Math.log(sa)) * e);
    const c = ca + (cb - ca) * e;
    return TL.clampView(c - span / 2, c + span / 2, domain);
  };
  TL.widestSpan = function (move, domain) {
    if (!move) return domain[1] - domain[0];
    const a = TL.clampView(move.from[0], move.from[1], domain), b = TL.clampView(move.to[0], move.to[1], domain);
    const sa = a[1] - a[0], sb = b[1] - b[0];
    return sa > sb ? sa : sb;
  };
  TL.playheadAt = function (time, ph) {
    if (!ph) return null;
    const at = +ph.at_s || 0;
    if (time < at) return null;
    const dur = +ph.duration_s || 0;
    const p = dur <= 0 ? 1 : (time - at) / dur;
    const e = H.ease(ph.ease || "linear", p);
    return ph.from + (ph.to - ph.from) * e;
  };
  TL.eventStart = function (ev, duration) {
    if (ev.at_s != null) return +ev.at_s;
    if (ev.at != null && duration) return +ev.at * +duration;
    if (ev.fallback_s != null) return +ev.fallback_s;
    return 0;
  };
  TL.progress = function (time, ev, duration, dflt) {
    if (!ev) return dflt == null ? 1 : dflt;
    const at = TL.eventStart(ev, duration);
    const dur = +ev.duration_s || 0;
    let p = dur <= 0 ? 1 : (time - at) / dur;
    if (dur <= 0 && time < at) p = 0;
    return H.ease(ev.ease || "soft_out", p);
  };

  /* ------------------------------------------------------------------ layout */
  function extent(item, ppy, k) {
    const g = item.geom, labelW = item.label_w / ppy;
    if (g.kind === "point") {
      const r = LAY.dot_r * k / ppy;
      const lo = g.style === "band" ? g.lo : g.at - r;
      const hi = g.style === "band" ? g.hi : g.at + r;
      return [lo, hi > lo + labelW ? hi : lo + labelW];
    }
    const s = g.start, e = g.end;
    let lo = s.outer;
    if (s.style === "circa") lo = lo - LAY.feather_px * k / 2 / ppy;
    else if (s.style === "unknown") lo = lo - LAY.unknown_px * k / ppy;
    let hi = e.outer;
    if (e.style === "circa") hi = hi + LAY.feather_px * k / 2 / ppy;
    else if (e.style === "unknown") hi = hi + LAY.unknown_px * k / ppy;
    else if (e.style === "open") hi = hi + LAY.chevron_px * k / ppy;
    const labelLo = s.outer;
    return [lo, hi > labelLo + labelW ? hi : labelLo + labelW];
  }
  const parse = (v) => { if (typeof v !== "string") return v; try { return JSON.parse(v); } catch (_) { return null; } };
  TL.prepare = function (scene) {
    const tl = parse(scene.timeline) || {};
    const rng = tl.range || {};
    const domain = [TL.dateSpan(TL.parseDate(rng.start))[0], TL.dateSpan(TL.parseDate(rng.end))[1]];
    const lanesIn = (Array.isArray(parse(scene.lanes)) ? parse(scene.lanes) : []).filter((l) => l && typeof l === "object");
    let lanes = lanesIn.map((l) => ({ id: String(l.id), label: String(l.label || ""), color: String(l.color || "atlasInk") }));
    if (!lanes.length) lanes = [{ id: TC.default_lane, label: "", color: "atlasInk" }];
    const laneIds = lanes.map((l) => l.id);
    const items = [];
    (Array.isArray(parse(scene.chronology)) ? parse(scene.chronology) : []).forEach((it) => {
      if (!it || typeof it !== "object") return;
      const lane = lanesIn.length ? String(it.lane || TC.default_lane) : TC.default_lane;
      if (laneIds.indexOf(lane) < 0) return;
      const v = TL.parseTemporal(it.date);
      const name = String(it.label || "");
      const dl = TL.dateLine(it, v);
      items.push({ id: String(it.id), lane, certainty: String(it.certainty || ""), name, date_text: dl,
        geom: TL.geometry(v, domain), name_w: TL.textWidth(name, LAY.name_font), date_w: TL.textWidth(dl, LAY.date_font) });
    });
    let view = null;
    if (tl.view && typeof tl.view === "object") {
      const vm = tl.view;
      view = { from: TL.window(vm.from || vm.to), to: TL.window(vm.to || vm.from), at_s: +vm.at_s || 0,
        duration_s: +vm.duration_s || 0, ease: String(vm.ease || H.contract.default_ease) };
    }
    let ph = null;
    if (tl.playhead && typeof tl.playhead === "object") {
      const pm = tl.playhead;
      ph = { from: TL.dateSpan(TL.parseDate(pm.from))[0], to: TL.dateSpan(TL.parseDate(pm.to))[0], at_s: +pm.at_s || 0,
        duration_s: +pm.duration_s || 0, ease: String(pm.ease || "linear") };
    }
    return { domain, lanes, items, view, playhead: ph };
  };
  TL.layout = function (prep, W, Hh) {
    const fr = TL.frame(W, Hh), k = fr.k;
    const ppy = (fr.x1 - fr.x0) / TL.widestSpan(prep.view, prep.domain);
    const gap = LAY.gap_px * k / ppy;
    const rowsOf = {}, placed = {};
    prep.lanes.forEach((lane) => {
      const mine = [];
      prep.items.forEach((it0) => {
        if (it0.lane !== lane.id) return;
        const it = Object.assign({}, it0);
        it.label_w = (it.name_w > it.date_w ? it.name_w : it.date_w) * k;
        const ex = extent(it, ppy, k);
        mine.push([ex[0], ex[1], it.id, it]);
      });
      mine.sort((a, b) => (a[0] - b[0]) || (a[1] - b[1]) || (a[2] < b[2] ? -1 : a[2] > b[2] ? 1 : 0));
      const ends = [];
      mine.forEach(([lo, hi, iid]) => {
        let row = null;
        for (let r = 0; r < ends.length; r++) if (ends[r] + gap <= lo) { row = r; break; }
        if (row === null) { row = ends.length; ends.push(hi); } else ends[row] = hi;
        placed[iid] = { lane: lane.id, row, lo, hi };
      });
      rowsOf[lane.id] = ends.length ? ends.length : 1;
    });
    const n = prep.lanes.length;
    const base = prep.lanes.map((ln) => rowsOf[ln.id] * LAY.row_h * k + 2 * LAY.lane_pad * k);
    let sumBase = 0;
    base.forEach((b) => { sumBase += b; });
    const total = sumBase + (n - 1) * LAY.lane_gap * k;
    const avail = fr.y1 - fr.y0;
    const overflow = total - avail;
    let extra = 0;
    if (overflow < 0) { extra = -overflow / n; extra = extra > LAY.row_h * k ? LAY.row_h * k : extra; }
    const used = sumBase + n * extra + (n - 1) * LAY.lane_gap * k;
    let y = used < avail ? fr.y0 + (avail - used) / 2 : fr.y0;
    const lanesOut = [];
    prep.lanes.forEach((ln, i) => {
      lanesOut.push({ id: ln.id, y, h: base[i] + extra, rows: rowsOf[ln.id] });
      y = y + base[i] + extra + LAY.lane_gap * k;
    });
    const laneY = {};
    lanesOut.forEach((l) => { laneY[l.id] = l; });
    Object.keys(placed).forEach((iid) => {
      const pl = placed[iid];
      pl.y = laneY[pl.lane].y + LAY.lane_pad * k + extra / 2 + pl.row * LAY.row_h * k;
    });
    const rows = {};
    Object.keys(rowsOf).sort().forEach((lid) => { rows[lid] = rowsOf[lid]; });
    return { frame: fr, ppy_min: ppy, lanes: lanesOut, items: placed, overflow_px: overflow > 0 ? overflow : 0, rows };
  };

  H.timeline = TL;
})();

Stage.template({
  name: "history_timeline",   // label, fields, example: see schema.json
  build(s, A) {
    const H = Stage.history;
    const W = A.W, Hh = A.H;
    const fail = (msg) => {
      const box = A.el("div", "abs", A.root, { left: 80, top: 80, right: 80, padding: "28px 32px", background: "#2a1d1d", color: "#ffd9d0", fontSize: "30px", lineHeight: 1.35, borderRadius: "12px", direction: "ltr", textAlign: "left" });
      box.textContent = "history_timeline: " + msg;
      if (window.console) console.error("history_timeline: " + msg);
    };
    if (!H || !H.timeline) { fail("Stage.history / its timeline engine is not loaded (stage/history-core.js, history-contract.js)"); return; }
    const TL = H.timeline, LAY = H.contract.timeline.layout;
    const parse = (v) => { if (typeof v !== "string") return v; try { return JSON.parse(v); } catch (_) { return null; } };
    const col = (tok) => H.color(tok) || H.color("atlasInk");
    const rgba = (hex, a) => {
      const m = /^#?([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(String(hex || ""));
      return m ? `rgba(${parseInt(m[1], 16)},${parseInt(m[2], 16)},${parseInt(m[3], 16)},${a})` : hex;
    };
    const FONT = '"Inter", "Vazirmatn", sans-serif'; // bundled fonts only (khordegir/fonts)

    let prep, lay;
    try {
      prep = TL.prepare(s);
      lay = TL.layout(prep, W, Hh);
    } catch (err) { fail(String(err && err.message || err)); return; }
    const fr = lay.frame, k = fr.k;
    const duration = +s.duration || 0;
    const evs = (Array.isArray(parse(s.events)) ? parse(s.events) : []).filter((e) => e && typeof e === "object");
    const axisEv = evs.find((e) => e.action === "reveal" && e.target == null) || null;
    const evFor = (id, actions) => evs.find((e) => e.target === id && actions.indexOf(e.action) >= 0) || null;

    /* ---- paper, grain, title */
    const frame = A.el("div", "abs fullbleed", A.root, { left: 0, top: 0, width: W, height: Hh, overflow: "hidden", background: col("atlasPaper") });
    const r = H.doc ? H.doc.frameRng(s) : H.rng(s, "paper");   // Phase 5.3: project-seeded with a doc_transition
    const NS = "http://www.w3.org/2000/svg";
    const grain = document.createElementNS(NS, "svg");
    grain.setAttribute("viewBox", `0 0 ${W} ${Hh}`); grain.setAttribute("width", W); grain.setAttribute("height", Hh);
    Object.assign(grain.style, { position: "absolute", left: "0px", top: "0px" });
    for (let i = 0; i < 70; i++) {
      const c = document.createElementNS(NS, "circle");
      c.setAttribute("cx", (r() * W).toFixed(2)); c.setAttribute("cy", (r() * Hh).toFixed(2));
      c.setAttribute("r", (0.8 + r() * 1.6).toFixed(2)); c.setAttribute("fill", col("atlasInkSoft"));
      c.setAttribute("opacity", (0.08 + r() * 0.12).toFixed(3));
      grain.appendChild(c);
    }
    frame.appendChild(grain);
    if (s.title || s.period_label) {
      const cart = A.el("div", "abs", A.root, {
        left: 64 * k, top: 48 * k, padding: `${16 * k}px ${26 * k}px ${18 * k}px`, background: col("atlasPaperLight"), direction: "ltr", textAlign: "left",
        border: `${2 * k}px solid ${col("atlasInk")}`, boxShadow: `${6 * k}px ${6 * k}px 0 ${col("atlasPaperDeep")}`, maxWidth: (W * 0.62) + "px",
      });
      if (s.title) {
        const t = A.el("div", "", cart, { fontFamily: FONT, fontWeight: 600, fontSize: 44 * k + "px", lineHeight: 1.1, color: col("atlasInk") });
        t.textContent = String(s.title);
        A.field("title", t);
      }
      if (s.period_label) {
        const pl = A.el("div", "", cart, { marginTop: 6 * k + "px", fontFamily: FONT, fontWeight: 400, fontSize: 21 * k + "px", letterSpacing: "0.06em", textTransform: "uppercase", color: col("atlasInkSoft") });
        pl.textContent = String(s.period_label);
        A.field("period_label", pl);
      }
      Stage.tl.fromTo(cart, { opacity: 0 }, { opacity: 1, duration: 0.6, ease: H.gsapEase("soft_out"), immediateRender: true }, 0.1);
    }

    /* ---- lanes: gutter labels, bands, separators */
    const laneById = {};
    prep.lanes.forEach((ln) => { laneById[ln.id] = ln; });
    const laneEls = lay.lanes.map((L, i) => {
      const ln = laneById[L.id];
      const c = col(ln.color);
      const bg = A.el("div", "abs", frame, { left: fr.x0, top: L.y, width: fr.x1 - fr.x0, height: L.h, background: rgba(c, i % 2 ? 0.035 : 0.07), borderTop: `${1 * k}px solid ${rgba(col("atlasLine"), 0.45)}` });
      const head = A.el("div", "abs", frame, { left: LAY.margin_x * k, top: L.y, width: (LAY.gutter - 24) * k, height: L.h, direction: "ltr" });
      if (ln.label) {
        A.el("div", "abs", head, { left: 0, top: 18 * k, width: 8 * k, height: L.h - 36 * k, background: c, borderRadius: 4 * k + "px" });
        const lab = A.el("div", "abs", head, { left: 22 * k, top: 14 * k, width: (LAY.gutter - 50) * k, fontFamily: FONT, fontWeight: 600, fontSize: 25 * k + "px", lineHeight: 1.15, color: col("atlasInk") });
        lab.textContent = ln.label;
      }
      return { L, ln, bg, head, ev: evFor(L.id, ["reveal", "place"]) };
    });

    /* ---- plot (clipped to the axis width), highlight bands behind the items */
    const plot = A.el("div", "abs", frame, { left: fr.x0, top: fr.y0 - 40 * k, width: fr.x1 - fr.x0, height: fr.y1 - fr.y0 + 40 * k, overflow: "hidden" });
    plot.setAttribute("data-no-fit", ""); // labels are placed + clipped by the layout (TL.layout); core's text fit must not move them
    const oy = fr.y0 - 40 * k; // plot's own top
    const gridLayer = A.el("div", "abs", plot, { left: 0, top: 0, width: "100%", height: "100%" });
    const hlLayer = A.el("div", "abs", plot, { left: 0, top: 0, width: "100%", height: "100%" });
    const itemLayer = A.el("div", "abs", plot, { left: 0, top: 0, width: "100%", height: "100%" });
    const axisLayer = A.el("div", "abs", frame, { left: 0, top: 0, width: W, height: Hh, pointerEvents: "none" });
    axisLayer.setAttribute("data-no-fit", "");
    const axisLine = A.el("div", "abs", axisLayer, { left: fr.x0, top: fr.y1, width: fr.x1 - fr.x0, height: 2 * k, background: col("atlasInk") });
    const tickPad = 120 * k; // tick labels at the view edges may overhang the axis, never get cut mid-word
    const tickBox = A.el("div", "abs", axisLayer, { left: fr.x0 - tickPad, top: fr.y1, width: fr.x1 - fr.x0 + 2 * tickPad, height: LAY.bottom * k, overflow: "hidden" });

    const NOTE = { low: true, disputed: true, unknown: true };
    const fillFor = (c, cert) => {
      if (cert === "disputed") return { backgroundImage: `repeating-linear-gradient(135deg, ${c} 0px, ${c} ${7 * k}px, ${rgba(c, 0.28)} ${7 * k}px, ${rgba(c, 0.28)} ${12 * k}px)`, backgroundColor: "transparent" };
      if (cert === "unknown") return { backgroundColor: rgba(c, 0.12), backgroundImage: "none" };
      if (cert === "low") return { backgroundColor: rgba(c, 0.55), backgroundImage: "none" };
      return { backgroundColor: c, backgroundImage: "none" };
    };
    const items = prep.items.map((it) => {
      const pl = lay.items[it.id];
      const c = col(laneById[it.lane].color);
      const g = it.geom;
      const top = pl.y - oy;
      const grp = A.el("div", "abs", itemLayer, { left: 0, top: 0, width: 0, height: 0 });
      const nameEl = A.el("div", "abs", itemLayer, { top: top + LAY.name_y * k, fontFamily: FONT, fontWeight: 600, fontSize: LAY.name_font * k + "px", lineHeight: 1.1, color: col("atlasInk"),
        whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", maxWidth: it.name_w * k + "px", direction: "ltr" });
      nameEl.textContent = it.name;
      const dateEl = A.el("div", "abs", itemLayer, { top: top + LAY.date_y * k, fontFamily: FONT, fontWeight: 400, fontSize: LAY.date_font * k + "px", lineHeight: 1.1,
        color: NOTE[it.certainty] ? col("atlasRust") : col("atlasInkSoft"), whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis", maxWidth: it.date_w * k + "px", direction: "ltr" });
      dateEl.textContent = it.date_text;
      const o = { it, pl, g, c, grp, labelW: (it.name_w > it.date_w ? it.name_w : it.date_w) * k, nameEl, dateEl, ev: evFor(it.id, ["reveal", "place"]), hl: evFor(it.id, ["highlight"]) };
      const barTop = top + LAY.bar_y * k, bh = LAY.bar_h * k;
      if (g.kind === "range") {
        o.wrap = A.el("div", "abs", itemLayer, { top: barTop - 4 * k, height: bh + 8 * k });
        o.bar = A.el("div", "abs", o.wrap, Object.assign({ top: 4 * k, height: bh, borderRadius: 3 * k + "px", boxSizing: "border-box" }, fillFor(c, it.certainty),
          it.certainty === "unknown" ? { border: `${2 * k}px dashed ${c}` } : {}));
        ["start", "end"].forEach((side) => {
          const st = g[side].style;
          if (st === "unknown") {
            const stub = A.el("div", "abs", o.wrap, { top: 4 * k + bh / 2 - 1.5 * k, height: 3 * k, width: LAY.unknown_px * k,
              backgroundImage: `repeating-linear-gradient(90deg, ${c} 0px, ${c} ${8 * k}px, transparent ${8 * k}px, transparent ${14 * k}px)` });
            const q = A.el("div", "abs", o.wrap, { top: -6 * k, fontFamily: FONT, fontWeight: 600, fontSize: 22 * k + "px", color: c, width: 16 * k, textAlign: "center" });
            q.textContent = "?";
            o[side + "Stub"] = stub; o[side + "Q"] = q;
          } else if (st === "open") {
            const ch = A.el("div", "abs", o.wrap, { top: 0, width: 0, height: 0, borderTop: `${(bh + 8 * k) / 2}px solid transparent`, borderBottom: `${(bh + 8 * k) / 2}px solid transparent`,
              [side === "end" ? "borderLeft" : "borderRight"]: `${LAY.chevron_px * k}px solid ${c}` });
            o[side + "Chev"] = ch;
          }
        });
        o.hlBand = A.el("div", "abs", hlLayer, { top: 0, height: "100%", background: rgba(col("atlasHighlight"), 0.10), borderLeft: `${2 * k}px solid ${rgba(col("atlasHighlight"), 0.7)}`, borderRight: `${2 * k}px solid ${rgba(col("atlasHighlight"), 0.7)}`, opacity: 0 });
      } else {
        const dr = LAY.dot_r * k;
        if (g.style === "band") {
          o.band = A.el("div", "abs", itemLayer, { top: barTop, height: bh, borderRadius: 3 * k + "px",
            background: `linear-gradient(90deg, ${rgba(c, 0)} 0%, ${rgba(c, 0.55)} 30%, ${rgba(c, 0.55)} 70%, ${rgba(c, 0)} 100%)` });
        }
        const solid = it.certainty === "high" || it.certainty === "medium";
        o.dot = A.el("div", "abs", itemLayer, { top: barTop + bh / 2 - dr, width: 2 * dr, height: 2 * dr, borderRadius: "50%", boxSizing: "border-box",
          background: g.style === "circa" || !solid ? col("atlasPaperLight") : c,
          border: `${3 * k}px ${g.style === "circa" ? "dashed" : it.certainty === "disputed" ? "dotted" : it.certainty === "unknown" ? "dashed" : "solid"} ${c}`,
          opacity: it.certainty === "low" ? 0.7 : 1 });
        o.hlBand = A.el("div", "abs", hlLayer, { top: 0, height: "100%", background: rgba(col("atlasHighlight"), 0.55), opacity: 0 });
      }
      return o;
    });

    /* ---- playhead */
    const ph = prep.playhead;
    let phLine = null, phChip = null;
    if (ph) {
      phLine = A.el("div", "abs", axisLayer, { top: fr.y0 - 24 * k, height: fr.y1 - fr.y0 + 24 * k, width: 3 * k, background: col("atlasRust"), opacity: 0 });
      phChip = A.el("div", "abs", axisLayer, { top: fr.y1 + 46 * k, padding: `${4 * k}px ${12 * k}px`, background: col("atlasRust"), color: col("atlasPaperLight"),
        fontFamily: FONT, fontWeight: 600, fontSize: LAY.tick_font * k + "px", lineHeight: 1.2, whiteSpace: "nowrap", borderRadius: 4 * k + "px", opacity: 0, direction: "ltr" });
    }

    /* ---- keep the clip long enough for every explicit time */
    let last = 0;
    evs.forEach((e) => { last = Math.max(last, TL.eventStart(e, duration) + (+e.duration_s || 0)); });
    [prep.view, ph].forEach((m) => { if (m) last = Math.max(last, m.at_s + m.duration_s); });
    if (last > 0) Stage.tl.to({ _tl: 0 }, { _tl: 1, duration: last, ease: "none" }, 0);

    /* ---- one pure function of time, applied on every seek (preview and export alike) */
    const px = (v) => v.toFixed(2) + "px";
    const apply = (time) => {
      const view = TL.viewAt(time, prep.view, prep.domain);
      const X = (t) => TL.xOf(t, view, fr) - fr.x0;
      const axisP = TL.progress(time, axisEv, duration, 1);
      axisLayer.style.opacity = axisP.toFixed(4);
      // ticks + grid (rebuilt each frame from the view: the step adapts to the zoom)
      const tks = TL.axisTicks(view, fr);
      tickBox.textContent = ""; gridLayer.textContent = "";
      tks.forEach((tk) => {
        const x = tk.x - fr.x0 + tickPad;
        A.el("div", "abs", tickBox, { left: px(x - 1 * k), top: 0, width: 2 * k, height: 12 * k, background: col("atlasInk") });
        const lab = A.el("div", "abs", tickBox, { left: px(x - 100 * k), width: 200 * k, top: 16 * k, textAlign: "center", fontFamily: FONT, fontWeight: tk.year === 1 && tk.era === "CE" ? 600 : 400,
          fontSize: LAY.tick_font * k + "px", color: col("atlasInk"), whiteSpace: "nowrap", direction: "ltr" });
        lab.textContent = tk.label;
        A.el("div", "abs", gridLayer, { left: px(x - tickPad), top: 0, width: 1 * k, height: "100%", background: col("atlasGrid") });
      });
      gridLayer.style.opacity = axisP.toFixed(4);
      const laneP = {};
      laneEls.forEach((le) => {
        const p = TL.progress(time, le.ev, duration, axisP);
        laneP[le.L.id] = p;
        le.bg.style.opacity = p.toFixed(4); le.head.style.opacity = p.toFixed(4);
      });
      items.forEach((o) => {
        const p = o.ev ? TL.progress(time, o.ev, duration, 1) : laneP[o.it.lane];
        const hp = TL.progress(time, o.hl, duration, 0);
        const g = o.g;
        const show = p > 0 ? 1 : 0;
        let labelX;
        if (g.kind === "range") {
          const s = g.start, e = g.end, F = LAY.feather_px * k, U = LAY.unknown_px * k;
          const xsO = X(s.outer), xsI = X(s.inner), xeI = X(e.inner), xeO = X(e.outer);
          const Ls = s.style === "circa" ? xsI - F / 2 : xsO;
          const Re = e.style === "circa" ? xeI + F / 2 : xeO;
          const left = s.style === "unknown" ? Ls - U : Ls;
          const right = e.style === "unknown" ? Re + U : e.style === "open" ? Re + LAY.chevron_px * k : Re;
          const bw = Math.max(Re - Ls, 2 * k);
          o.wrap.style.left = px(left);
          o.wrap.style.width = px(right - left);
          o.bar.style.left = px(Ls - left);
          o.bar.style.width = px(bw);
          const fs = s.style === "circa" ? F : s.style === "band" ? xsI - xsO : 0;
          const fe = e.style === "circa" ? F : e.style === "band" ? xeO - xeI : 0;
          const a = Math.min(fs, bw / 2), b = Math.max(bw - fe, bw / 2);
          const mask = `linear-gradient(90deg, rgba(0,0,0,${fs > 0 ? 0 : 1}) 0px, #000 ${px(a)}, #000 ${px(b)}, rgba(0,0,0,${fe > 0 ? 0 : 1}) ${px(bw)})`;
          o.bar.style.webkitMaskImage = mask; o.bar.style.maskImage = mask;
          if (o.startStub) { o.startStub.style.left = px(0); o.startQ.style.left = px(-18 * k); }
          if (o.endStub) { o.endStub.style.left = px(Re - left); o.endQ.style.left = px(Re - left + U + 2 * k); }
          if (o.startChev) o.startChev.style.left = px(Ls - left - LAY.chevron_px * k);
          if (o.endChev) o.endChev.style.left = px(Re - left);
          o.wrap.style.clipPath = `inset(-${px(40 * k)} ${px((1 - p) * (right - left + 40 * k) - 40 * k)} -${px(40 * k)} -${px(40 * k)})`;
          o.wrap.style.opacity = String(show);
          labelX = TL.labelX(xsO, xeO, o.labelW, 8 * k);
          o.hlBand.style.left = px(xsO); o.hlBand.style.width = px(Math.max(xeO - xsO, 2 * k));
          o.hlBand.style.opacity = hp.toFixed(4);
        } else {
          const dr = LAY.dot_r * k, x = X(g.at);
          if (o.band) { o.band.style.left = px(X(g.lo)); o.band.style.width = px(Math.max(X(g.hi) - X(g.lo), 2 * k)); o.band.style.opacity = p.toFixed(4); }
          o.dot.style.left = px(x - dr);
          o.dot.style.transform = `scale(${(0.3 + 0.7 * p).toFixed(4)})`;
          o.dot.style.opacity = ((o.it.certainty === "low" ? 0.7 : 1) * p).toFixed(4);
          const hw = Math.max(X(g.hi) - X(g.lo), 4 * k);
          o.hlBand.style.left = px(x - hw / 2); o.hlBand.style.width = px(hw);
          o.hlBand.style.opacity = hp.toFixed(4);
          labelX = g.style === "band" ? X(g.lo) : x - dr;
        }
        const lp = Math.min(1, p * 1.6);
        o.nameEl.style.left = px(labelX); o.dateEl.style.left = px(labelX);
        o.nameEl.style.opacity = lp.toFixed(4); o.dateEl.style.opacity = lp.toFixed(4);
      });
      let phT = null;
      if (ph) {
        phT = TL.playheadAt(time, ph);
        const vis = phT !== null && phT >= view[0] && phT <= view[1];
        phLine.style.opacity = vis ? "1" : "0";
        phChip.style.opacity = vis ? "1" : "0";
        if (vis) {
          const x = TL.xOf(phT, view, fr);
          phLine.style.left = px(x - 1.5 * k);
          phChip.textContent = TL.yearLabel(phT);
          const cw = TL.textWidth(phChip.textContent, LAY.tick_font) * k + 24 * k;
          phChip.style.left = px(Math.min(Math.max(x - cw / 2, fr.x0), fr.x1 - cw));
        }
      }
      Stage._historyTimeline = { view: [view[0], view[1]], playhead: phT, ticks: tks.map((t) => t.label) }; // tests / preview check
    };
    apply(0);
    Stage.onSeek(apply);
    if (H.doc) H.doc.mount(s, A, W, Hh);   // Phase 5.3 doc_transition: document paper + content wrapper
  },
});
