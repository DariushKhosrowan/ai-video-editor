/* ec_collocations — English Convey "glow": a collocation web (viral-v2 family). The key word sits in a glowing hub,
   then each partner phrase pops out on an ellipse around it as its curved link draws in (on the item's `at` word, else
   staggered). Wrong collocations (wrong: true) land in red with a dashed link, a ✗ and a strike — the "don't" of the web.
   Fields: center*, center_fa, items* ([{text, fa, wrong, at}] or "text | fa"), eyebrow, title. Pure function of t. */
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
  name: "ec_collocations",
  build(s, A) {
    const S = Stage, VK = S.VK;
    const K = CK();
    const E = VK.EASE;
    const items = VK.items(s.items).slice(0, 8);
    const X = VK.ctx(s, A, { texts: [s.center_fa, s.title, ...items.map((i) => i.fa || i.sub), s.say], name: "ec_collocations" });
    const plate = K.plate(X, s.image, { orb: X.accent, orb2: X.cool });
    const tag = K.tag(X, X.root, s.eyebrow || X.label("English Convey · Collocations", "English Convey · با هم‌آیندها"));
    let title = null;
    if (s.title) title = K.auto(X, X.root, s.title, { position: "absolute", top: "150px", left: "300px", right: "300px", textAlign: "center", font: `900 ${X.fa ? 54 : 50}px/1.25 ${X.fa ? K.FA : K.EN_D}`, color: "#fff" }, "t-h1");
    const CX = 960, CY = s.title ? 610 : 580, RX = 610, RY = s.title ? 290 : 320;
    const svg = VK.svg(X.root, 1920, 1080);
    // hub
    const hub = VK.div(X.root, { position: "absolute", left: (CX - 170) + "px", top: (CY - 170) + "px", width: "340px", height: "340px", borderRadius: "50%",
      background: `radial-gradient(circle at 40% 35%, ${X.accent}, #B58900)`, boxShadow: `0 0 0 14px ${X.accent}22, 0 0 90px ${X.accent}66`, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center", gap: "4px", zIndex: "2" });
    const cw = K.en(X, hub, s.center || "", { font: `900 70px/1.05 ${K.EN_D}`, color: "#0B0F17", textAlign: "center", maxWidth: "290px" }, "t-hero");
    A.field && A.field("center", cw);
    VK.fit(cw, { maxW: 290, maxH: 170, min: 34 });
    if (s.center_fa) K.auto(X, hub, s.center_fa, { font: `800 34px/1.2 ${K.FA}`, color: "#3B2A00", textAlign: "center" });
    // nodes on the ellipse, first one at the top, going clockwise (counter-clockwise in RTL so it reads from the start side)
    const n = items.length;
    const nodes = items.map((it, i) => {
      const a = -Math.PI / 2 + (i / Math.max(1, n)) * Math.PI * 2 * (X.fa ? -1 : 1) + (n % 2 ? 0 : Math.PI / n) * (X.fa ? -1 : 1);
      const x = CX + Math.cos(a) * RX, y = CY + Math.sin(a) * RY;
      const wrong = Boolean(it.wrong);
      const col = wrong ? X.danger : X.accent;
      const el = VK.div(X.root, { position: "absolute", left: x + "px", top: y + "px", transform: "translate(-50%,-50%)", padding: "18px 30px", borderRadius: "24px", maxWidth: "500px",
        background: wrong ? "#2A1218" : "#0E1320", border: `3px solid ${col}${wrong ? "aa" : "77"}`, boxShadow: "0 20px 50px rgba(0,0,0,.45)", textAlign: "center", zIndex: "3", whiteSpace: "nowrap" });
      const en = K.en(X, el, it.text || "", { font: `800 44px/1.2 ${K.EN_D}`, color: wrong ? "#FECACA" : "#fff", textAlign: "center" });
      if (wrong) Object.assign(en.style, { textDecoration: "line-through", textDecorationColor: X.danger, textDecorationThickness: "5px" });
      VK.fit(en, { maxW: 440, min: 26 });
      const fa = it.fa || it.sub;
      if (fa) K.auto(X, el, fa, { font: `600 30px/1.3 ${K.FA}`, color: wrong ? "#FCA5A5" : "#94A3B8", textAlign: "center", marginTop: "4px" });
      let x0 = null;
      if (wrong) { x0 = VK.div(el, { position: "absolute", top: "-22px", [X.end]: "-22px", width: "52px", height: "52px", borderRadius: "50%", background: X.danger, color: "#fff", display: "flex", alignItems: "center", justifyContent: "center", font: "900 30px/1 Inter, sans-serif" }); x0.textContent = "✗"; }
      const mx = (CX + x) / 2 + (y - CY) * 0.12, my = (CY + y) / 2 - (x - CX) * 0.06;
      const link = VK.path(svg, `M ${CX} ${CY} Q ${mx.toFixed(1)} ${my.toFixed(1)} ${x.toFixed(1)} ${y.toFixed(1)}`, { stroke: col, "stroke-width": wrong ? 5 : 6, opacity: wrong ? 0.8 : 0.75 });
      if (wrong) link.setAttribute("stroke-dasharray", "4 18"), link.setAttribute("stroke-dashoffset", "0");
      return { el, link, x0, wrong, at: it.at };
    });
    const tH = 0.3;
    let last = tH + 0.6;
    const times = nodes.map((nd) => { const t = Math.max(last + 0.35, X.at(nd.at, last + 0.55) || 0); last = t; return t; });
    X.cue(tH, "pop", "hub");
    times.forEach((t, i) => X.cue(t, nodes[i].wrong ? "glitch-zap" : "pop", "node"));
    X.hold(Math.max(X.clock.end + 0.4, last + 2.2));
    X.seek((t) => {
      plate.update(t); tag.update(t);
      if (title) VK.rise(title, t, 0.1, { dist: 20, dur: 0.5 });
      const hu = VK.tw(t, tH, 0.7, "spring");
      hub.style.opacity = E.smooth((t - tH) / 0.2).toFixed(3);
      hub.style.transform = `scale(${(0.3 + 0.7 * hu + 0.02 * Math.sin(Math.max(0, t - tH) * 2)).toFixed(4)})`;
      nodes.forEach((nd, i) => {
        const t0 = times[i];
        const lu = VK.tw(t, t0 - 0.25, 0.45, "outCubic");
        if (nd.wrong) { nd.link.style.opacity = (0.8 * lu).toFixed(3); } else nd.link.draw(lu);
        const u = VK.tw(t, t0, 0.5, "outBack");
        nd.el.style.opacity = E.smooth((t - t0) / 0.15).toFixed(3);
        const sh = nd.wrong ? VK.shake(t, t0 + 0.1, 0.3, 10, "col" + i) : { x: 0, y: 0 };
        nd.el.style.transform = `translate(calc(-50% + ${sh.x.toFixed(1)}px), calc(-50% + ${sh.y.toFixed(1)}px)) scale(${(0.4 + 0.6 * u).toFixed(4)})`;
        if (nd.x0) nd.x0.style.transform = `scale(${VK.tw(t, t0 + 0.2, 0.35, "outBack").toFixed(3)})`;
      });
    });
  },
});
})();
