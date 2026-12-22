/* ec_xp_recap — English Convey "glow": the "level up" recap of the lesson (viral-v2 family). Each phrase learned ticks
   in on a checklist (a check draws, a "+XP" chip pops and flies into the XP bar), the bar fills and the counter rolls
   up; when it tops out, the level badge bursts: "LEVEL UP", the ring completes, confetti, and the new level lands.
   Fields: items* ([{text, fa, at}] or "text | fa"), xp (total XP of the lesson), level (new level label), level_from,
   title, eyebrow. Pure function of t. */
(function () {
/* @convey-kit:begin v1 — shared helpers of the English Convey "glow" family (templates/ec_* + convey_english look: glow).
   Source of truth: templates/_convey/kit.js, copied verbatim into every template that uses it by
   `python3 khordegir/templates/_convey/sync_kit.py` (tests/test_convey_glow.py fails when a copy drifts).
   Deterministic (no Math.random / Date), needs stage/viral-kit.js. Mixed text: English is always an isolated LTR block
   or <bdi dir=ltr> run in the English face; Persian keeps Vazirmatn, Persian digits and RTL punctuation. */
/* usage, inside build(): const K = CK(); — lazy, so loading a template never needs viral-kit.js; the file wraps
   itself in an IIFE so `CK` never leaks into the shared global scope of the stage's classic scripts. */
const CK = () => ((Stage.CK && Stage.CK.v === 1) ? Stage.CK : (Stage.CK = (function () {
  const S = Stage, VK = S.VK;
  if (!VK) throw new Error("English Convey glow templates need stage/viral-kit.js");
  const K = { v: 1 };
  const esc = (s) => String(s ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
  K.EN = "Inter, Montserrat, Vazirmatn, sans-serif";
  K.EN_D = "Montserrat, Inter, Vazirmatn, sans-serif";
  K.FA = "Vazirmatn, Inter, sans-serif";
  K.IPA = "Inter, \"DejaVu Sans\", \"Noto Sans\", sans-serif";
  K.hasFa = (s) => /[\u0600-\u06FF]/.test(String(s ?? ""));
  K.plain = (s) => String(s ?? "").replace(/\*|==|~/g, "");
  /* English markup: *accent*  ~danger~  ==marker== ; newline → <br>. No digit conversion (English keeps 0-9). */
  K.markEN = (X, s) => esc(s)
    .replace(/==([^=]+)==/g, `<span class="ck-hl" style="background:linear-gradient(transparent 58%, ${X.accent}66 58%);padding:0 .08em">$1</span>`)
    .replace(/\*([^*]+)\*/g, `<span class="ck-acc" style="color:${X.accent}">$1</span>`)
    .replace(/~([^~]+)~/g, `<span class="ck-dng" style="color:${X.danger}">$1</span>`)
    .replace(/\n/g, "<br>");
  /* an English block: LTR island inside any page direction */
  K.en = (X, parent, text, style, cls = "") => {
    const e = VK.div(parent, Object.assign({ direction: "ltr", unicodeBidi: "isolate", textAlign: "left", fontFamily: K.EN, textWrapStyle: "balance" }, style || {}), cls);
    e.setAttribute("dir", "ltr"); e.setAttribute("lang", "en");
    e.innerHTML = K.markEN(X, text);
    return e;
  };
  /* Persian rich text: Latin runs (with their own ? ! … and quotes) isolated as <bdi dir=ltr> in the English face, Persian
     digits outside them (unless the theme is Latin-digit), markup *accent* ~danger~ ==marker== __underline__. Stage.rich
     leaves a trailing "?" outside the run, which the RTL paragraph then flips to the wrong end ("?Pretty good"). */
  const LAT = /[A-Za-z][A-Za-z0-9 .,'’&:;\-\/()]*[A-Za-z0-9)]+(?:[?!]+|\.\.\.|…)?|[A-Za-z](?:[?!]+)?/g;
  K.markFA = (X, s) => {
    let h = esc(s);
    const runs = [];
    h = h.replace(LAT, (m) => { runs.push(m); return String.fromCharCode(0xE000 + runs.length - 1); });
    const latinDigits = (S.slide && S.slide.digits === "latin") || (S.theme && (S.theme.digits === "latin"));
    if (!latinDigits && S.fa) h = S.fa(h).replace(/%/g, "٪");
    h = h.replace(/==([^=]+)==/g, `<span class="ck-hl" style="background:linear-gradient(transparent 58%, ${X.accent}66 58%);padding:0 .08em">$1</span>`)
      .replace(/__([^_]+)__/g, `<span style="border-bottom:5px solid ${X.accent};padding-bottom:2px">$1</span>`)
      .replace(/\*([^*]+)\*/g, `<span class="ck-acc acc" style="color:${X.accent}">$1</span>`)
      .replace(/~([^~]+)~/g, `<span class="ck-dng" style="color:${X.danger}">$1</span>`)
      .replace(/\n/g, "<br>");
    return h.replace(/[\uE000-\uE0FF]/g, (c) => `<bdi dir="ltr" lang="en" class="ck-lat" style="font-family:${K.EN};unicode-bidi:isolate">${runs[c.charCodeAt(0) - 0xE000]}</bdi>`);
  };
  K.fa = (X, parent, text, style, cls = "") => {
    const e = VK.div(parent, Object.assign({ direction: "rtl", unicodeBidi: "isolate", textAlign: "right", fontFamily: K.FA, textWrapStyle: "balance" }, style || {}), cls);
    e.setAttribute("dir", "rtl"); e.setAttribute("lang", "fa");
    e.innerHTML = K.markFA(X, text);
    return e;
  };
  /* Persian words as spans (each word keeps its letters joined; *…* groups kept); [{el, word, emph}] */
  K.wordsFA = (X, parent, text, { gap = "0.24em" } = {}) => {
    const out = [];
    (String(text || "").match(/\*[^*]+\*|~[^~]+~|\S+/g) || []).forEach((tk) => {
      const emph = /^\*.*\*$/.test(tk);
      const inner = emph || /^~.*~$/.test(tk) ? tk.slice(1, -1) : tk;
      inner.split(/\s+/).filter(Boolean).forEach((w) => {
        const sp = VK.div(parent, { display: "inline-block", marginInlineEnd: gap }, "ck-word", "span");
        sp.innerHTML = K.markFA(X, w);
        if (emph) sp.style.color = X.accent;
        if (/^~.*~$/.test(tk)) sp.style.color = X.danger;
        out.push({ el: sp, word: w, emph });
      });
    });
    return out;
  };
  /* either, by script */
  K.auto = (X, parent, text, style, cls = "") => (K.hasFa(text) ? K.fa : K.en)(X, parent, text, style, cls);
  /* English words as spans (keeps *accent* / ~danger~ groups); [{el, word, emph, neg}] */
  K.wordsEN = (X, parent, text, { gap = "0.26em", emphColor } = {}) => {
    const out = [];
    (String(text || "").match(/\*[^*]+\*|~[^~]+~|==[^=]+==|\S+/g) || []).forEach((tk) => {
      const emph = /^\*.*\*$/.test(tk), neg = /^~.*~$/.test(tk), hl = /^==.*==$/.test(tk);
      const inner = emph || neg ? tk.slice(1, -1) : hl ? tk.slice(2, -2) : tk;
      inner.split(/\s+/).filter(Boolean).forEach((w) => {
        const sp = VK.div(parent, { display: "inline-block", marginInlineEnd: gap, willChange: "transform,opacity" }, "ck-word", "span");
        sp.textContent = w;
        if (emph) sp.style.color = emphColor || X.accent;
        if (neg) sp.style.color = X.danger;
        out.push({ el: sp, word: w.replace(/[^\w'’-]/g, ""), emph: emph || hl, neg });
      });
    });
    return out;
  };
  /* "break · the · ICE" / "a-WARE" / "ˈaw|kward" → [{t, stress}] (stress = ALL CAPS, a leading ˈ, or *x*) */
  K.syllables = (str) => String(str || "").split(/\s*[·•|\-‧]\s*|\s+/).filter(Boolean).map((p) => {
    let t = p, stress = false;
    if (/^\*.*\*$/.test(t)) { t = t.slice(1, -1); stress = true; }
    if (/^[ˈ']/.test(t)) { t = t.replace(/^[ˈ']/, ""); stress = true; }
    if (!stress && t.length > 1 && /[A-Z]/.test(t) && t === t.toUpperCase()) { stress = true; t = t.toLowerCase(); }
    return { t, stress };
  });
  /* IPA line: /…/ in an IPA-capable face; primary stress ˈ + its syllable in accent, secondary ˌ dimmer */
  K.ipa = (X, parent, ipa, style) => {
    const e = K.en(X, parent, "", Object.assign({ fontFamily: K.IPA, fontWeight: "400", letterSpacing: ".02em" }, style || {}), "ck-ipa");
    const src = esc(String(ipa || ""));
    e.innerHTML = src.replace(/([ˈˌ])([^ˈˌ\s./·]+)/g, (m, mark, syl) => (mark === "ˈ"
      ? `<span style="color:${X.accent};font-weight:600">${mark}${syl}</span>`
      : `<span style="opacity:.85">${mark}${syl}</span>`));
    return e;
  };
  /* frosted card */
  K.glass = (parent, style, cls = "") => VK.div(parent, Object.assign({
    position: "absolute", borderRadius: "34px", background: "linear-gradient(160deg, rgba(255,255,255,.105), rgba(255,255,255,.035))",
    border: "2px solid rgba(255,255,255,.13)", boxShadow: "0 40px 100px rgba(0,0,0,.45), inset 0 1px 0 rgba(255,255,255,.12)", backdropFilter: "blur(16px)",
  }, style || {}), "ck-glass " + cls);
  /* the family's plate: photo (dim + blur + push) or the dark studio grid, plus a slow accent orb */
  K.plate = (X, src, opts = {}) => {
    const p = VK.backdrop(X, src, Object.assign({ dim: 0.8, blur: src ? 8 : 0, zoom: [1.04, 1.1], dur: 14 }, opts));
    const orb = VK.div(p, { position: "absolute", width: "900px", height: "900px", borderRadius: "50%", top: "-260px", [X.end]: "-200px",
      background: `radial-gradient(circle, ${opts.orb || X.accent}26 0%, transparent 64%)`, pointerEvents: "none" });
    const orb2 = VK.div(p, { position: "absolute", width: "800px", height: "800px", borderRadius: "50%", bottom: "-380px", [X.start]: "-160px",
      background: `radial-gradient(circle, ${opts.orb2 || X.cool}1f 0%, transparent 66%)`, pointerEvents: "none" });
    const up = p.update;
    p.update = (t) => {
      up(t);
      const u = Math.sin(t * 0.45), v = Math.cos(t * 0.37);
      orb.style.transform = `translate3d(${(u * 40 * X.sign).toFixed(1)}px,${(v * 26).toFixed(1)}px,0)`;
      orb2.style.transform = `translate3d(${(-v * 30 * X.sign).toFixed(1)}px,${(u * 20).toFixed(1)}px,0)`;
    };
    return p;
  };
  /* lesson tag (top, reading-start corner): ● ENGLISH CONVEY · eyebrow */
  K.tag = (X, parent, text, style) => {
    const e = VK.div(parent, Object.assign({ position: "absolute", top: "70px", [X.start]: "96px", display: "flex", alignItems: "center", gap: "16px",
      padding: "12px 26px 12px 22px", borderRadius: "999px", background: "rgba(10,14,24,.55)", border: "2px solid rgba(255,255,255,.12)",
      font: `800 ${X.fa ? 28 : 24}px/1 ${X.fa ? K.FA : K.EN}`, color: "#fff", letterSpacing: X.fa ? "0" : ".14em", whiteSpace: "nowrap" }, style || {}), "t-eyebrow ck-tag");
    const dot = VK.div(e, { width: "14px", height: "14px", borderRadius: "50%", background: X.accent, boxShadow: `0 0 18px ${X.accent}` });
    const lab = VK.div(e, {}, "", "span");
    if (K.hasFa(text)) lab.innerHTML = K.markFA(X, text);
    else { lab.textContent = String(text || ""); lab.style.fontFamily = K.EN; lab.style.letterSpacing = ".14em"; lab.style.textTransform = "uppercase"; lab.setAttribute("dir", "ltr"); }
    e.update = (t, t0 = 0.05) => { VK.rise(e, t, t0, { dist: -18, dur: 0.5, blur: 0 }); dot.style.opacity = (0.55 + 0.45 * Math.abs(Math.sin(t * 2.2))).toFixed(3); };
    return e;
  };
  /* a small label above a block: colour bar + text (bilingual by page direction) */
  K.kicker = (X, parent, text, color, style) => {
    const e = VK.div(parent, Object.assign({ display: "flex", alignItems: "center", gap: "14px", font: `800 ${X.fa ? 28 : 24}px/1.2 ${X.fa ? K.FA : K.EN}`,
      color: color || X.accent, letterSpacing: X.fa ? "0" : ".16em", textTransform: X.fa ? "none" : "uppercase" }, style || {}), "t-eyebrow ck-kicker");
    VK.div(e, { width: "40px", height: "6px", borderRadius: "3px", background: color || X.accent, flexShrink: "0" });
    const s = VK.div(e, {}, "", "span");
    if (K.hasFa(text)) s.innerHTML = K.markFA(X, text); else s.textContent = String(text || "");
    return e;
  };
  /* ✓ / ✗ glyph drawn as a stroke inside a disc: el.update(t, t0) */
  K.mark = (X, parent, kind, { size = 120, color, style } = {}) => {
    const col = color || (kind === "check" ? X.good : X.danger);
    const box = VK.div(parent, Object.assign({ position: "absolute", width: size + "px", height: size + "px", borderRadius: "50%", background: col,
      boxShadow: `0 0 0 8px ${col}33, 0 18px 50px ${col}55`, opacity: "0" }, style || {}), "ck-mark");
    const svg = VK.svg(box, size, size);
    const k = size / 100;
    const d = kind === "check" ? `M ${28 * k} ${52 * k} L ${44 * k} ${68 * k} L ${74 * k} ${34 * k}` : `M ${32 * k} ${32 * k} L ${68 * k} ${68 * k} M ${68 * k} ${32 * k} L ${32 * k} ${68 * k}`;
    const p = VK.path(svg, d, { stroke: "#fff", "stroke-width": (11 * k).toFixed(1) });
    box.update = (t, t0) => {
      const u = VK.tw(t, t0, 0.42, "outBack");
      box.style.opacity = (t >= t0 ? 1 : 0).toFixed(2);
      box.style.transform = `scale(${(0.2 + 0.8 * u).toFixed(4)}) rotate(${((1 - u) * (kind === "check" ? -40 : 40)).toFixed(2)}deg)`;
      p.draw(VK.tw(t, t0 + 0.12, 0.32, "outCubic"));
    };
    return box;
  };
  /* deterministic confetti / spark burst around (x, y) in parent px: el.update(t, t0) */
  K.burst = (X, parent, { x, y, n = 18, color, r0 = 40, r1 = 260, key = "burst" } = {}) => {
    const rnd = VK.rng(key);
    const g = VK.div(parent, { position: "absolute", left: x + "px", top: y + "px", width: "0", height: "0", pointerEvents: "none" }, "ck-burst");
    const cols = [color || X.accent, X.good, X.cool, "#fff", "#FF7AB6"];
    const ps = Array.from({ length: n }, (_, i) => {
      const a = (i / n) * Math.PI * 2 + rnd() * 0.4, len = r1 * (0.6 + rnd() * 0.5), w = 8 + rnd() * 10;
      const e = VK.div(g, { position: "absolute", left: "0", top: "0", width: w + "px", height: (w * (rnd() > 0.5 ? 2.4 : 1)) + "px", borderRadius: rnd() > 0.5 ? "50%" : "3px",
        background: cols[i % cols.length], opacity: "0" });
      return { e, a, len, spin: (rnd() - 0.5) * 720 };
    });
    g.update = (t, t0) => {
      const u = VK.clamp((t - t0) / 1.1, 0, 1), m = VK.EASE.outCubic(u);
      ps.forEach((p) => {
        const d = r0 + (p.len - r0) * m;
        p.e.style.opacity = (t < t0 || u >= 1 ? 0 : 1 - u * u).toFixed(3);
        p.e.style.transform = `translate(${(Math.cos(p.a) * d).toFixed(1)}px,${(Math.sin(p.a) * d + 120 * u * u).toFixed(1)}px) rotate(${(p.spin * u).toFixed(1)}deg)`;
      });
    };
    return g;
  };
  /* rect of el in the unscaled px of `root` (immune to a host scale or a cinematic camera on the stage) */
  K.rel = (el, root) => {
    const r = el.getBoundingClientRect(), q = root.getBoundingClientRect();
    const k = (root.offsetWidth || 1920) / (q.width || 1920);
    return { x: (r.left - q.left) * k, y: (r.top - q.top) * k, w: r.width * k, h: r.height * k };
  };
  /* times for English word spans: on the narration word when it is spoken in `say`, else evenly from t0 */
  K.times = (X, words, t0 = 0.4, step = 0.18, maxT = Infinity) => VK.wordTimes(X, words, t0, step).map((t) => Math.min(t, maxT));
  return K;
})()));
/* @convey-kit:end */
Stage.template({
  name: "ec_xp_recap",
  build(s, A) {
    const S = Stage, VK = S.VK;
    const K = CK();
    const E = VK.EASE;
    const items = VK.items(s.items).slice(0, 6);
    const X = VK.ctx(s, A, { texts: [s.title, s.level, ...items.map((i) => i.fa || i.sub), s.say], name: "ec_xp_recap" });
    const plate = K.plate(X, s.image, { orb: X.good, orb2: X.accent });
    const tag = K.tag(X, X.root, s.eyebrow || X.label("English Convey · Recap", "English Convey · جمع‌بندی"));
    const total = Math.max(1, Number(VK.toNum(s.xp)) || items.length * 30);
    const per = total / Math.max(1, items.length);
    // checklist (start side)
    const col = VK.div(X.root, { position: "absolute", top: "160px", [X.start]: "120px", width: "1060px", display: "flex", flexDirection: "column", gap: "14px" });
    const title = K.auto(X, col, s.title || X.label("Today you learned", "امروز یاد گرفتی"), { font: `900 ${X.fa ? 62 : 58}px/1.2 ${X.fa ? K.FA : K.EN_D}`, color: "#fff", marginBottom: "12px" }, "t-h1");
    const rows = items.map((it) => {
      const r = VK.div(col, { display: "flex", alignItems: "center", gap: "24px", padding: "13px 26px", borderRadius: "22px", background: "rgba(14,19,32,.75)", border: "2px solid rgba(255,255,255,.1)", position: "relative" });
      const box = VK.div(r, { flexShrink: "0", width: "60px", height: "60px", borderRadius: "16px", border: "4px solid rgba(255,255,255,.3)", position: "relative" });
      const fill = VK.div(box, { position: "absolute", inset: "-4px", borderRadius: "16px", background: X.good, transform: "scale(0)" });
      const svg = VK.svg(box, 52, 52, { left: "0", top: "0" });
      const ck = VK.path(svg, "M 12 27 L 22 37 L 40 16", { stroke: "#fff", "stroke-width": 7 });
      const txt = VK.div(r, { flex: "1", display: "flex", flexDirection: "column", gap: "2px", minWidth: "0" });
      const en = K.en(X, txt, it.text || "", { font: `800 42px/1.2 ${K.EN_D}`, color: "#fff", whiteSpace: "nowrap", textAlign: X.fa ? "right" : "left" });
      VK.fit(en, { maxW: 760, min: 26 });
      const fa = it.fa || it.sub;
      if (fa) K.auto(X, txt, fa, { font: `600 28px/1.3 ${K.FA}`, color: "#94A3B8", whiteSpace: "nowrap" });
      const chip = VK.pill(X, r, `+${VK.digits(String(Math.round(per)), X.dir)} XP`, { size: 28, bg: X.accent, color: "#0B0F17", style: { position: "relative", direction: "ltr", opacity: "0" } });
      return { r, fill, ck, chip, at: it.at };
    });
    // level badge (end side)
    const BX = X.fa ? 150 : 1920 - 150 - 520, BY = 190;
    const badge = VK.div(X.root, { position: "absolute", left: BX + "px", top: BY + "px", width: "520px", height: "520px" });
    const ring = VK.ring(X, badge, { size: 520, stroke: 26, color: X.good, track: "rgba(255,255,255,.08)" });
    Object.assign(ring.style, { left: "0", top: "0" });
    const core = VK.div(badge, { position: "absolute", inset: "60px", borderRadius: "50%", background: "radial-gradient(circle at 40% 30%, #1E2A44, #0B1220)", border: "3px solid rgba(255,255,255,.1)", display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: "8px" });
    const lvTop = VK.div(core, { font: `800 ${X.fa ? 34 : 28}px/1 ${X.fa ? K.FA : K.EN}`, color: "#94A3B8", letterSpacing: X.fa ? "0" : ".16em" });
    lvTop.textContent = X.label("LEVEL", "سطح");
    const lvNum = VK.div(core, { font: `900 150px/1 ${K.EN_D}`, color: "#fff", direction: "ltr" });
    const parseLv = (v, d) => { const m = String(v ?? "").replace(/[۰-۹]/g, (c) => "۰۱۲۳۴۵۶۷۸۹".indexOf(c)).match(/\d+/); return m ? Number(m[0]) : d; };
    const lvTo = parseLv(s.level, 2), lvFrom = parseLv(s.level_from, Math.max(0, lvTo - 1));
    const cnt = VK.div(core, { font: `800 34px/1 ${K.EN}`, color: X.accent, direction: "ltr" });
    const up = VK.pill(X, X.root, X.label("LEVEL UP!", "سطح بالا رفت!"), { size: 44, bg: X.good, color: "#fff", style: { position: "absolute", left: (BX + 260) + "px", top: (BY + 560) + "px", opacity: "0", boxShadow: `0 0 50px ${X.good}99` } });
    const burst = K.burst(X, X.root, { x: BX + 260, y: BY + 260, n: 26, r0: 200, r1: 420, key: "xp:" + total });
    // bar (bottom)
    const bar = VK.div(X.root, { position: "absolute", left: "120px", right: "120px", bottom: "52px", height: "28px", borderRadius: "14px", background: "rgba(255,255,255,.08)", border: "2px solid rgba(255,255,255,.12)", overflow: "hidden" });
    const bf = VK.div(bar, { position: "absolute", top: "0", bottom: "0", [X.start]: "0", width: "100%", background: `linear-gradient(${X.fa ? 270 : 90}deg, ${X.accent}, ${X.good})`, transformOrigin: X.fa ? "100% 50%" : "0 50%", transform: "scaleX(0)" });
    // timing
    let last = 0.9;
    const times = rows.map((r) => { const t = Math.max(last + 0.5, X.at(r.at, last + 0.7) || 0); last = t; return t; });
    const tUp = last + 0.9;
    X.cue(0.3, "card", "recap"); times.forEach((t) => { X.cue(t, "click-mech", "check"); X.cue(t + 0.25, "cash-ding", "xp"); });
    X.cue(tUp, "success-chord", "level up"); X.cue(tUp + 0.05, "airhorn-lite", "level up");
    X.hold(Math.max(X.clock.end + 0.4, tUp + 2.6));
    X.seek((t) => {
      plate.update(t); tag.update(t);
      VK.rise(title, t, 0.15, { dist: 20, dur: 0.5 });
      let xp = 0;
      rows.forEach((r, i) => {
        VK.rise(r.r, t, 0.35 + i * 0.08, { dist: 26, dur: 0.5, blur: 4 });
        const t0 = times[i];
        r.fill.style.transform = `scale(${VK.tw(t, t0, 0.3, "outBack").toFixed(3)})`;
        r.ck.draw(VK.tw(t, t0 + 0.08, 0.3, "outCubic"));
        r.r.style.borderColor = t >= t0 ? `${X.good}88` : "rgba(255,255,255,.1)";
        const cu = VK.tw(t, t0 + 0.2, 0.45, "outBack");
        r.chip.style.opacity = E.smooth((t - t0 - 0.2) / 0.12).toFixed(3);
        r.chip.style.transform = `scale(${(0.5 + 0.5 * cu).toFixed(3)})`;
        xp += per * VK.tw(t, t0 + 0.25, 0.6, "outCubic");
      });
      const f = VK.clamp(xp / total, 0, 1);
      bf.style.transform = `scaleX(${f.toFixed(4)})`;
      ring.set(f, "");
      const leveled = t >= tUp;
      lvNum.textContent = VK.digits(String(leveled ? lvTo : lvFrom), X.dir);
      cnt.textContent = `${VK.num(Math.round(xp), 0, X.dir)} / ${VK.num(total, 0, X.dir)} XP`;
      const bu = VK.tw(t, 0.4, 0.8, "spring");
      const pop = VK.pulse(t, tUp, 0.06, 0.8);
      badge.style.opacity = E.smooth((t - 0.4) / 0.25).toFixed(3);
      badge.style.transform = `scale(${(0.6 + 0.4 * bu + 0.12 * pop).toFixed(4)})`;
      core.style.boxShadow = leveled ? `0 0 ${(40 + 60 * pop).toFixed(1)}px ${X.good}88` : "none";
      lvNum.style.color = leveled ? X.good : "#fff";
      const uu = VK.tw(t, tUp + 0.1, 0.5, "outBack");
      up.style.opacity = E.smooth((t - tUp - 0.1) / 0.12).toFixed(3);
      up.style.transform = `translate(-50%, ${((1 - uu) * 40).toFixed(1)}px) scale(${(0.5 + 0.5 * uu).toFixed(3)}) rotate(-3deg)`;
      burst.update(t, tUp);
    });
  },
});
})();
