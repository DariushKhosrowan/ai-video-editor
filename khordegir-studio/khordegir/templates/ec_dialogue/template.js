/* ec_dialogue — English Convey "glow": a short dialogue as chat bubbles (viral-v2 family). Over a dim photo of the
   scene, two speakers (avatar initials, A on the left, B on the right, like any chat) exchange lines: a typing
   indicator, then the bubble pops with the English line big and its Persian translation under a hairline; *accent*
   marks the phrase being taught. The column scrolls up when the next bubble needs room. Each message lands on its
   `at` word, else on a reading-time rhythm.
   Fields: messages* ([{who: A|B, text, fa, at}]), names ("Sara | Ali" or [A, B]), title, eyebrow, image.
   Pure function of t. */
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
  name: "ec_dialogue",
  build(s, A) {
    const S = Stage, VK = S.VK;
    const K = CK();
    const E = VK.EASE;
    const msgs = (Array.isArray(s.messages) ? s.messages : []).filter((m) => m && (m.text || m.fa)).slice(0, 6);
    const X = VK.ctx(s, A, { texts: [s.title, ...msgs.map((m) => m.fa), s.say], name: "ec_dialogue" });
    const plate = K.plate(X, s.image, { dim: 0.72, blur: 10 });
    const tag = K.tag(X, X.root, s.eyebrow || X.label("English Convey · Real conversation", "English Convey · مکالمهٔ واقعی"));
    const names = Array.isArray(s.names) ? s.names.map(String) : String(s.names || "A | B").split("|").map((x) => x.trim());
    const nameOf = (w) => (String(w || "A").toUpperCase() === "B" ? names[1] || "B" : names[0] || "A");
    const sideOf = (w) => (String(w || "A").toUpperCase() === "B" ? "right" : "left");
    const COL = { left: "#38BDF8", right: X.accent };
    let title = null;
    if (s.title) title = VK.pill(X, X.root, s.title, { size: 30, bg: "rgba(255,255,255,.12)", color: "#fff", style: { position: "absolute", top: "150px", left: "50%", border: "2px solid rgba(255,255,255,.18)" } });
    const VIEW_TOP = s.title ? 240 : 190, VIEW_H = 1080 - VIEW_TOP - 70;
    const view = VK.div(X.root, { position: "absolute", left: "220px", right: "220px", top: VIEW_TOP + "px", height: VIEW_H + "px", overflow: "hidden",
      maskImage: "linear-gradient(180deg, transparent 0, #000 40px, #000 100%)", WebkitMaskImage: "linear-gradient(180deg, transparent 0, #000 40px, #000 100%)" });
    const col = VK.div(view, { position: "absolute", left: "0", right: "0", top: "40px", display: "flex", flexDirection: "column", gap: "26px", direction: "ltr" });
    const rows = msgs.map((m) => {
      const side = sideOf(m.who);
      const r = VK.div(col, { display: "flex", alignItems: "flex-end", gap: "20px", flexDirection: side === "left" ? "row" : "row-reverse" });
      const av = VK.div(r, { flexShrink: "0", width: "82px", height: "82px", borderRadius: "50%", background: COL[side], color: "#0B0F17", display: "flex", alignItems: "center", justifyContent: "center", font: `900 38px/1 ${K.EN_D}`, boxShadow: "0 10px 30px rgba(0,0,0,.4)" });
      const nm = nameOf(m.who);
      av.textContent = K.hasFa(nm) ? nm.slice(0, 1) : nm.slice(0, 1).toUpperCase();
      const b = VK.div(r, { maxWidth: "1080px", padding: "24px 34px 22px", borderRadius: side === "left" ? "30px 30px 30px 8px" : "30px 30px 8px 30px",
        background: side === "left" ? "rgba(241,245,249,.97)" : `linear-gradient(160deg, ${X.accent}, #E0B000)`, color: "#0B0F17", boxShadow: "0 18px 50px rgba(0,0,0,.4)", position: "relative" });
      const who = VK.div(b, { font: `800 22px/1 ${K.EN}`, letterSpacing: ".12em", textTransform: "uppercase", opacity: ".55", marginBottom: "10px", textAlign: side === "left" ? "left" : "right" });
      who.textContent = nm;
      const en = K.en(X, b, m.text || "", { font: `800 46px/1.3 ${K.EN_D}`, color: "#0B0F17", textAlign: side === "left" ? "left" : "right" });
      en.querySelectorAll(".ck-acc").forEach((x) => Object.assign(x.style, { color: side === "left" ? "#0B6BCB" : "#0B0F17", background: side === "left" ? "rgba(56,189,248,.22)" : "rgba(255,255,255,.45)", borderRadius: "8px", padding: "0 .1em" }));
      let fa = null;
      if (m.fa) {
        VK.div(b, { height: "2px", background: "rgba(11,15,23,.14)", margin: "14px 0 10px" });
        fa = K.auto(X, b, m.fa, { font: `600 32px/1.45 ${K.FA}`, color: "rgba(11,15,23,.72)" });
      }
      const dots = VK.div(r, { position: "absolute", opacity: "0", padding: "20px 26px", borderRadius: "26px", background: side === "left" ? "rgba(241,245,249,.9)" : X.accent, display: "flex", gap: "10px" });
      const dd = [0, 1, 2].map(() => VK.div(dots, { width: "16px", height: "16px", borderRadius: "50%", background: "rgba(11,15,23,.55)" }));
      return { r, b, av, en, fa, dots, dd, side, at: m.at };
    });
    // typing indicator sits where the bubble will appear
    rows.forEach((x) => { x.r.style.position = "relative"; Object.assign(x.dots.style, { [x.side]: "102px", bottom: "0" }); });
    // geometry: bottom of each row inside the column (for the scroll)
    const bottoms = rows.map((x) => x.r.offsetTop + x.r.offsetHeight);
    // timing
    let last = 0.5;
    const times = rows.map((x, i) => {
      const read = i === 0 ? 0 : 0.9 + 0.28 * String(msgs[i - 1].text || "").split(/\s+/).length;
      const t = Math.max(last + (i === 0 ? 0 : 0.8), X.at(x.at, last + read) || 0);
      last = t; return t;
    });
    times.forEach((t, i) => { X.cue(t - 0.55, "typewriter-key", "typing"); X.cue(t, "bubble", "message " + (i + 1)); });
    X.hold(Math.max(X.clock.end + 0.4, last + 2.4));
    X.seek((t) => {
      plate.update(t); tag.update(t);
      if (title) { VK.rise(title, t, 0.1, { dist: -16, dur: 0.45, blur: 0 }); title.style.translate = "-50% 0"; }
      // scroll so the newest visible bubble stays inside the view
      let need = 0;
      rows.forEach((x, i) => { const u = VK.tw(t, times[i] - 0.1, 0.5, "outQuint"); const over = bottoms[i] + 40 - VIEW_H + 30; if (over > 0) need = Math.max(need, over * u); });
      col.style.transform = `translate3d(0,${(-need).toFixed(1)}px,0)`;
      rows.forEach((x, i) => {
        const t0 = times[i];
        const typing = t >= t0 - 0.6 && t < t0;
        x.dots.style.opacity = (typing ? E.smooth((t - t0 + 0.6) / 0.15) : 0).toFixed(3);
        x.dd.forEach((d, j) => { d.style.transform = `translateY(${(typing ? -8 * Math.max(0, Math.sin((t - t0) * 12 - j * 0.9)) : 0).toFixed(1)}px)`; });
        const u = VK.tw(t, t0, 0.55, "outBack");
        const o = E.smooth((t - t0) / 0.12);
        x.b.style.opacity = o.toFixed(3);
        x.b.style.transformOrigin = x.side === "left" ? "0 100%" : "100% 100%";
        x.b.style.transform = `scale(${(0.5 + 0.5 * u).toFixed(4)}) translateY(${((1 - u) * 20).toFixed(1)}px)`;
        x.av.style.opacity = E.smooth((t - t0 + 0.6) / 0.2).toFixed(3);
        x.av.style.transform = `scale(${(0.6 + 0.4 * VK.tw(t, t0 - 0.6, 0.4, "outBack")).toFixed(3)})`;
      });
    });
  },
});
})();
