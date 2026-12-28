/* Historical documentary visual system — networks, Stage side (Phase 4.2). Included by history-core.js right after
   history-carto.js / history-units.js, so every Stage page that loads history-core gets it.

   Stage.history.network: twin of khordegir/history/network.py (same operations, same order; tests/test_history_network.py
   runs this file in node and compares): link geometry (via points / flattened quadratic curve, measured with the
   Phase 2.2 route arc-length code), reveal windows (reveal_network order listed / date, explicit place events), hub
   appear times and pulses, flow marks at fixed arc positions, highlight_path emphasis, legend rows, link labels.
   Tables come from HISTORY_CONTRACT.network. The date parser below is a copy of the history_timeline twin of
   khordegir/history/dates.py (used only to order a reveal by date). No clock, no Math.random, no DOM. */
(function () {
  "use strict";
  const root = typeof window !== "undefined" ? window : globalThis;
  const S = root.Stage;
  if (!S || !S.history || !S.history.carto) return;
  const H = S.history;
  const HC = root.HISTORY_CONTRACT;
  const NK = HC.network;
  const K = HC.carto;
  const Cc = H.carto, RT = Cc.routes, CH = Cc.choreo;
  const NW = H.network = {};
  const DT = {};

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
  DT.astro = (year, era) => (era === "CE" ? year : 1 - year);
  DT.fromAstro = (ay) => (ay >= 1 ? [ay, "CE"] : [1 - ay, "BCE"]);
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
    const ay = DT.astro(d.year, d.era);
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
  DT.parseDate = function (v) {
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
    return DT.parseDate(v);
  }
  DT.parseTemporal = function (v) {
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
      return DT.parseDate(v);
    }
    if (typeof r.start === "object" && typeof r.end === "object") {
      const a = DT.dateSpan(r.start)[0], b = DT.dateSpan(r.end)[1];
      if (a >= b) fail("range end is before its start");
    }
    return r;
  };
  const isRange = (v) => v && typeof v === "object" && "start" in v;

  /* ------------------------------------------------------------------ time positions */
  DT.dateSpan = function (d) {
    const ay = DT.astro(d.year, d.era);
    if (d.precision === "day") return [ay + (d.month - 1) / 12 + (d.day - 1) / 372, ay + (d.month - 1) / 12 + d.day / 372];
    if (d.precision === "month") return [ay + (d.month - 1) / 12, ay + d.month / 12];
    if (d.precision === "decade") {
      const lo = d.era === "CE" ? d.year : d.year + 9, hi = d.era === "CE" ? d.year + 9 : d.year;
      return [DT.astro(lo, d.era), DT.astro(hi, d.era) + 1];
    }
    if (d.precision === "century") {
      const c = centuryOf(d.year);
      if (d.era === "CE") return [100 * (c - 1) + 1, 100 * c + 1];
      return [DT.astro(100 * c, "BCE"), DT.astro(100 * (c - 1) + 1, "BCE") + 1];
    }
    return [ay, ay + 1];
  };

  /* ------------------------------------------------------------------ helpers */
  const isNum = (v) => typeof v === "number" && Number.isFinite(v);
  const isObj = (v) => v != null && typeof v === "object" && !Array.isArray(v);
  const list = (v) => (Array.isArray(v) ? v : []);
  const maps = (v) => list(v).filter(isObj);
  const has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  const inn = (arr, x) => arr.indexOf(x) >= 0;

  NW.hasNetwork = (scene) => maps(scene.links).length > 0 || maps(scene.hubs).length > 0;
  NW.settings = function (scene) {
    const n = isObj(scene.network) ? scene.network : {};
    return { kind: inn(NK.network_kinds, n.kind) ? n.kind : "trade", paths: inn(NK.path_modes, n.paths) ? n.paths : "schematic",
      pulse: inn(NK.pulse_modes, n.pulse) ? n.pulse : "major", flow: n.flow !== false };
  };
  NW.rankOf = function (link) {
    const v = link.volume;
    const r = isObj(v) ? v.rank : null;
    return inn(NK.ranks, r) ? r : "unknown";
  };
  NW.dateKey = function (value) {   // network.date_key
    if (value == null) return null;
    let v;
    try { v = DT.parseTemporal(value); } catch (_) { return null; }
    const d = isObj(v) && "start" in v ? v.start : v;
    if (!isObj(d)) return -1.0e9;
    return DT.dateSpan(d)[0];
  };

  /* ------------------------------------------------------------------ geometry */
  NW.linkPoints = function (link, a, b, frame, mw, mh) {
    const p0 = [a[0] * mw, a[1] * mh], p1 = [b[0] * mw, b[1] * mh];
    const via = link.via;
    if (Array.isArray(via) && via.length) {
      const out = [p0];
      via.forEach((q) => { const uv = frame.toUnit(q[0], q[1]); out.push([uv[0] * mw, uv[1] * mh]); });
      out.push(p1);
      return out;
    }
    const c = isNum(link.curve) ? +link.curve : 0.0;
    if (c === 0) return [p0, p1];
    const dx = p1[0] - p0[0], dy = p1[1] - p0[1];
    const cx = (p0[0] + p1[0]) / 2 + c * dy, cy = (p0[1] + p1[1]) / 2 - c * dx;
    const out = [];
    for (let k = 0; k <= NK.curve_steps; k++) {
      const s = k / NK.curve_steps;
      const w0 = (1 - s) * (1 - s), w1 = 2 * (1 - s) * s, w2 = s * s;
      out.push([w0 * p0[0] + w1 * cx + w2 * p1[0], w0 * p0[1] + w1 * cy + w2 * p1[1]]);
    }
    return out;
  };

  /* ------------------------------------------------------------------ timing */
  const evStart = (ev) => (isNum(ev.at_s) ? +ev.at_s : isNum(ev.fallback_s) ? +ev.fallback_s : 0.0);
  const easeOk = (e) => inn(H.easeTokens, e);
  NW.revealWindow = function (events) {
    for (const ev of maps(events)) {
      if (ev.action === "reveal") return [evStart(ev), isNum(ev.duration_s) && +ev.duration_s !== 0 ? +ev.duration_s : 0.8];
    }
    return [0.0, 0.8];
  };
  function sequence(ev, links) {
    let ids = Array.isArray(ev.targets) ? ev.targets.filter((x) => typeof x === "string").map(String) : links.map((l) => String(l.id));
    if (ev.order === "date") {
      const by = {};
      links.forEach((l) => { by[String(l.id)] = l; });
      const keyed = ids.map((x, i) => { const k = has(by, x) ? NW.dateKey(by[x].date) : null; return [k != null ? 0 : 1, k != null ? k : 0.0, i, x]; });
      keyed.sort((p, q) => (p[0] - q[0]) || (p[1] < q[1] ? -1 : p[1] > q[1] ? 1 : 0) || (p[2] - q[2]));
      ids = keyed.map((r) => r[3]);
    }
    return ids;
  }
  NW.plan = function (scene, frame, mw, mh) {
    if (!NW.hasNetwork(scene)) return null;
    const st = NW.settings(scene);
    const pos = CH.itemPositions(scene, frame);
    const hubsIn = maps(scene.hubs).filter((h) => typeof h.id === "string");
    const linksIn = maps(scene.links).filter((l) => typeof l.id === "string");
    const hubPos = {};
    hubsIn.forEach((h) => { const p = pos[String(h.site)]; if (p) hubPos[h.id] = [p[0][0], p[0][1]]; });
    const linksOk = linksIn.filter((l) => has(hubPos, String(l.from)) && has(hubPos, String(l.to)) && String(l.from) !== String(l.to));
    const hubIds = hubsIn.filter((h) => has(hubPos, h.id)).map((h) => h.id);
    const events = maps(scene.events);
    const rw = NW.revealWindow(events);
    const defaultT = rw[0] + rw[1];
    const win = {}, hubT = {};
    const linkIds = linksOk.map((l) => String(l.id));
    for (const ev of events) {
      if (ev.action !== "place" || typeof ev.target !== "string") continue;
      const tid = ev.target;
      const dur = isNum(ev.duration_s) && +ev.duration_s > 0 ? +ev.duration_s : NK.default_draw_s;
      if (inn(linkIds, tid) && !has(win, tid)) win[tid] = { t0: evStart(ev), dur, ease: easeOk(ev.ease) ? ev.ease : NK.default_ease };
      else if (inn(hubIds, tid) && !has(hubT, tid)) hubT[tid] = evStart(ev);
    }
    for (const ev of events) {
      if (ev.action !== "reveal_network") continue;
      const t0 = evStart(ev);
      const dur = isNum(ev.duration_s) && +ev.duration_s > 0 ? +ev.duration_s : NK.default_draw_s;
      const stg = isNum(ev.stagger_s) ? +ev.stagger_s : NK.default_stagger_s;
      const ease = easeOk(ev.ease) ? ev.ease : NK.default_ease;
      let k = 0;
      for (const x of sequence(ev, linksOk)) {
        if (inn(linkIds, x)) {
          if (!has(win, x)) win[x] = { t0: t0 + stg * k, dur, ease };
          k += 1;
        } else if (inn(hubIds, x)) {
          if (!has(hubT, x)) hubT[x] = t0 + stg * k;
          k += 1;
        }
      }
    }
    const links = [], implicit = {};
    for (const l of linksOk) {
      const lid = String(l.id);
      const w = win[lid] || { t0: defaultT, dur: NK.default_draw_s, ease: NK.default_ease };
      const a = String(l.from), b = String(l.to);
      const geo = RT.measure([NW.linkPoints(l, hubPos[a], hubPos[b], frame, mw, mh)]);
      if (geo.total <= 0) continue;
      const rank = NW.rankOf(l);
      const kind = inn(NK.link_kinds, l.kind) ? l.kind : (st.kind === "migration" ? "migration" : "trade");
      const direction = inn(NK.directions, l.direction) ? l.direction : "forward";
      let n = Math.floor(geo.total / NK.spacing[rank]);
      n = n > 1 ? n : 1;
      let label = null;
      if (typeof l.label === "string" && l.label.trim()) {
        const q = RT.pointAt(geo, geo.total / 2);
        label = { u: q[0] / mw, v: q[1] / mh, t: w.t0 + w.dur, text: l.label };
      }
      links.push({ id: lid, from: a, to: b, kind, color: NK.link_colors[kind], rank, width: NK.width_px[rank],
        certainty: l.certainty !== undefined ? l.certainty : null, uncertain: inn(K.uncertain, l.certainty), direction, geo,
        win: w, end: w.t0 + w.dur, n, sp: geo.total / n, flow: st.flow && direction !== "unknown", label });
      [[a, w.t0], [b, w.t0 + w.dur]].forEach(([hid, at]) => { if (!has(implicit, hid) || at < implicit[hid]) implicit[hid] = at; });
    }
    const hubs = [];
    for (const h of hubsIn) {
      if (!has(hubPos, h.id)) continue;
      const imp = inn(NK.importance, h.importance) ? h.importance : "secondary";
      const t = has(hubT, h.id) ? hubT[h.id] : has(implicit, h.id) ? implicit[h.id] : defaultT;
      const pulse = st.pulse === "all" || (st.pulse === "major" && imp === "major");
      hubs.push({ id: h.id, site: String(h.site), u: hubPos[h.id][0], v: hubPos[h.id][1], importance: imp,
        kind: inn(NK.hub_kinds, h.kind) ? h.kind : "city", r: NK.hub_ring_px[imp], uncertain: inn(K.uncertain, h.certainty), t, pulse });
    }
    return { settings: st, hubs, links, highlights: NW.highlights(events, links), end: Math.max(...links.map((x) => x.end).concat([0.0])) };
  };
  NW.highlights = function (events, links) {
    const out = [];
    events.forEach((ev, i) => {
      if (ev.action !== "highlight_path") return;
      const ids = [];
      let hubs = [];
      if (Array.isArray(ev.path)) {
        hubs = ev.path.filter((x) => typeof x === "string").map(String);
        for (let j = 0; j + 1 < hubs.length; j++) {
          const a = hubs[j], b = hubs[j + 1];
          for (const l of links) {
            if ((l.from === a && l.to === b) || (l.from === b && l.to === a)) { if (!inn(ids, l.id)) ids.push(l.id); break; }
          }
        }
      }
      list(ev.targets).forEach((x) => {
        links.forEach((l) => {
          if (l.id === x && !inn(ids, x)) {
            ids.push(x);
            [l.from, l.to].forEach((hh) => { if (!inn(hubs, hh)) hubs.push(hh); });
          }
        });
      });
      const t0 = evStart(ev);
      const dur = isNum(ev.duration_s) && +ev.duration_s > 0 ? +ev.duration_s : 0.0;
      out.push({ id: ev.id != null ? String(ev.id) : "highlight." + i, t0, t1: t0 + dur, links: ids, hubs });
    });
    return out;
  };

  /* ------------------------------------------------------------------ per-frame values */
  NW.progress = function (link, t) {
    const w = link.win;
    if (t < w.t0) return 0.0;
    if (w.dur <= 0) return 1.0;
    return H.ease(w.ease, (t - w.t0) / w.dur);
  };
  NW.drawn = (link, t) => (t < link.win.t0 ? -1.0 : NW.progress(link, t) * link.geo.total);
  NW.level = function (hl, t) {
    if (t < hl.t0) return 0.0;
    let up = (t - hl.t0) / NK.highlight_fade_s;
    up = up > 1 ? 1.0 : up;
    if (t <= hl.t1) return up;
    let down = 1 - (t - hl.t1) / NK.highlight_fade_s;
    down = down < 0 ? 0.0 : down;
    return up < down ? up : down;
  };
  NW.emphasis = function (net, t) {
    const lk = {}, hb = {};
    net.links.forEach((l) => {
      let hi = 0.0, dim = 0.0;
      net.highlights.forEach((h) => { const v = NW.level(h, t); if (inn(h.links, l.id)) hi = v > hi ? v : hi; else if (v > dim) dim = v; });
      lk[l.id] = [hi, 1 - (1 - NK.dim_opacity) * (dim > hi ? dim : 0.0)];
    });
    net.hubs.forEach((x) => {
      let on = 0.0, dim = 0.0;
      net.highlights.forEach((h) => { const v = NW.level(h, t); if (inn(h.hubs, x.id)) on = v > on ? v : on; else if (v > dim) dim = v; });
      hb[x.id] = 1 - (1 - NK.dim_opacity) * (dim > on ? dim : 0.0);
    });
    return { links: lk, hubs: hb };
  };
  NW.particles = function (link, t) {
    const geo = link.geo, L = geo.total, n = link.n, sp = link.sp;
    const streams = !link.flow ? [] : link.direction === "forward" ? [1.0] : link.direction === "reverse" ? [-1.0] : [1.0, -1.0];
    const a = NW.drawn(link, t);
    const ph = a >= 0 ? NK.flow_speed * (t - link.win.t0) / sp : 0.0;
    const out = [];
    streams.forEach((sgn) => {
      for (let k = 0; k < n; k++) {
        const q = ((k + (sgn < 0 && link.direction === "both" ? 0.5 : 0.0) + ph) % n) * sp;
        const s = sgn > 0 ? q : L - q;
        let op = s / NK.flow_fade_px;
        const e = (L - s) / NK.flow_fade_px;
        op = e < op ? e : op;
        op = op > 1 ? 1.0 : op < 0 ? 0.0 : op;
        if (a < 0 || s > a) op = 0.0;
        const p = RT.pointAt(geo, s);
        out.push([sgn, s, p[0], p[1], p[2] * sgn, p[3] * sgn, op]);
      }
    });
    return out;
  };
  NW.hubState = function (hub, t) {
    let op = (t - hub.t) / NK.hub_fade_s;
    op = op > 1 ? 1.0 : op < 0 ? 0.0 : op;
    if (!hub.pulse || t < hub.t) return [op, hub.r, 0.0];
    const f = ((t - hub.t) % NK.pulse_period_s) / NK.pulse_period_s;
    return [op, hub.r + NK.pulse_grow_px * f, NK.pulse_opacity * (1 - f) * op];
  };

  /* ------------------------------------------------------------------ legend + labels */
  NW.legendRows = function (scene) {
    if (!NW.hasNetwork(scene)) return [];
    const st = NW.settings(scene);
    const links = maps(scene.links);
    const T = NK.legend_text;
    const rows = [], kinds = [];
    links.forEach((l) => {
      const k = inn(NK.link_kinds, l.kind) ? l.kind : (st.kind === "migration" ? "migration" : "trade");
      if (!inn(kinds, k)) kinds.push(k);
    });
    NK.link_kinds.forEach((k) => { if (inn(kinds, k)) rows.push({ key: "net_" + k, layer: "network", text: T["net_" + k] }); });
    if (st.flow && links.some((l) => l.direction !== "unknown")) rows.push({ key: "net_flow", layer: "network", text: T.net_flow });
    const ranked = links.filter((l) => NW.rankOf(l) !== "unknown");
    if (ranked.length) {
      const ed = ranked.some((l) => isObj(l.volume) && l.volume.basis === "editorial");
      rows.push({ key: "net_width", layer: "network", text: T[ed ? "net_width_editorial" : "net_width"] });
    }
    if (links.some((l) => NW.rankOf(l) === "unknown")) rows.push({ key: "net_unknown", layer: "network", text: T.net_unknown });
    if (links.some((l) => inn(K.uncertain, l.certainty))) rows.push({ key: "net_uncertain", layer: "network", text: T.net_uncertain });
    if (st.flow && links.some((l) => l.direction === "unknown")) rows.push({ key: "net_undirected", layer: "network", text: T.net_undirected });
    if (maps(scene.hubs).length) rows.push({ key: "net_hub", layer: "network", text: T.net_hub });
    if (links.length && st.paths === "schematic") rows.push({ key: "net_schematic", layer: "network", text: T.net_schematic });
    return rows;
  };
  NW.labelRequests = function (net, visible) {
    if (!net || !inn(visible, "labels")) return [];
    const lc = K.label_classes.route;
    return net.links.filter((l) => l.label !== null).map((l) => ({ id: l.id, text: l.label.text, cls: "route",
      u: l.label.u, v: l.label.v, rank: K.priority_rank.secondary + lc.rank, mode: "area", r: 0.0 }));
  };
  NW.ringBoxes = function (net, cams, vp) {
    return net.hubs.map((h) => {
      const r = h.r + 2;
      return cams.map((c) => { const xy = H.toViewport(h.u, h.v, c, vp); return [xy[0] - r, xy[1] - r, 2 * r, 2 * r]; });
    });
  };
  NW.widenHubLabels = function (reqs, net) {
    const ring = {};
    net.hubs.forEach((h) => { ring[h.site] = h.r + 2; });
    reqs.forEach((q) => { if (q.mode === "point" && has(ring, q.id) && ring[q.id] > q.r) q.r = ring[q.id]; });
  };
})();
