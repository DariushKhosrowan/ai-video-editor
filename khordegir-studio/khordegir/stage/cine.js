/* Khordegir Studio — "cinematic edit" layer (edit_style: cinematic).

   Turns a deck of beats into something that reads as one continuous animated edit instead of a slideshow:
     * no slide chrome: chapter rail, counters, living-wave line, card frames/borders/panels are stripped;
       flat backgrounds get a blurred photo plate (depth layer) so nothing sits "pasted" on navy;
     * a camera on every beat: per-act camera personality (handheld → subjective → observational →
       symmetric group → steady), push-in / pull-back / lateral track / crane / dutch drift, plus multiplane
       parallax (background plate, photo foreground split with depth-of-field, near bokeh);
     * kinetic typography: headline words are split and land word by word on the narration timing
       (word time = position of that word inside `say`, at the beat's speaking rate), emphasis words punch;
     * real cross-transitions: the outgoing frame is captured as a "ghost" layer at the moment of the
       cut, so the next beat moves *through* it — whip pans with motion blur, zoom-through, shape/mask
       reveals, light leak, film burn (chapters), RGB glitch (rare), match cuts, hard cuts after silence and
       shared-element carry-over (a word of the outgoing headline flies into the same word of the next);
     * finishing: subtle animated grain, vignette, faint chromatic fringe, chapter title sequences with
       letterbox bars; sound cues (whoosh / riser / boom …) are emitted for every motivated transition.

   Everything is a pure function of the seek time t (renderer seeks frame by frame), and transition choice is
   a pure function of (previous beat, this beat, beat history) → deterministic renders, and the live OBS stage
   gets exactly the same transitions when the operator steps with PageDown.                                  */
(function () {
  "use strict";
  const S = window.Stage;
  if (!S) return;
  const C = S.cine = {
    prevSlide: null, ghostNode: null, history: [], dir: 1, lastImg: "", version: "2026-12-07",
  };
  const TEXT_SEL = ".vp-viral-text, .t-hero, .t-quote";
  const NUMERIC_TPL = /^(big_number|percentage_ring|stat_bars|number_morph|waffle_chart|counter_grid|stat_hero)$/;
  const PHOTO_TPL = /^(viral_podcast|photo_beat|podcast_video|podcast_reel|image_full)$/;
  const STOP = new Set("the a an and or of to in on at for with is are was were be it its this that you your they their them we our i my me he she his her not no but so as by from into than then just very what why how who".split(" "));

  C.isOn = (s) => Boolean(s && (s.edit_style === "cinematic" || s.editStyle === "cinematic" || s.cinematic === true));

  /* ---------------------------------------------------------------- deterministic helpers */
  function hash(str) {
    let h = 2166136261 >>> 0;
    const s = String(str || "");
    for (let i = 0; i < s.length; i += 1) { h ^= s.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
    return h >>> 0;
  }
  function rngFor(key) {
    let a = hash(key) || 1;
    return () => {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const smooth = (u) => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };
  const smoother = (u) => { u = clamp(u, 0, 1); return u * u * u * (u * (u * 6 - 15) + 10); };
  const easeOutExpo = (u) => (u >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp(u, 0, 1)));
  const easeInOutCubic = (u) => { u = clamp(u, 0, 1); return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; };
  const easeOutBack = (u) => { u = clamp(u, 0, 1); const c1 = 1.4, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); };
  const norm = (w) => String(w || "").toLowerCase().replace(/[“”"'‘’()…\[\]*.,!?:;—–-]+/g, "").replace(/\s+/g, "");
  const tokens = (s) => String(s || "").replace(/\(pause\)/gi, " ").split(/\s+/).map((w) => w.replace(/[“”"‘’()…*,!?:;]+/g, "").replace(/\.$/, "")).filter(Boolean);
  const say = (s) => String((s && s.say) || "");
  const tplOf = (s) => String((s && s.template) || "").replace(/-/g, "_");
  const mainText = (s) => String((s && (s.text || s.title || s.quote || s.claim || s.number || s.caption)) || "").replace(/[*_~]/g, "");

  /* ---------------------------------------------------------- one-time CSS + SVG filter defs */
  function ensureDefs() {
    if (document.getElementById("cine-style")) return;
    const st = document.createElement("style");
    st.id = "cine-style";
    st.textContent = `
#stage.cine{background:#05070b}
#stage.cine .cine-tx,#stage.cine .cine-world,#stage.cine .cine-ghost{position:absolute;inset:0;transform-origin:50% 50%;will-change:transform}
#stage.cine .cine-ghost{z-index:300;pointer-events:none;overflow:hidden}
#stage.cine .cine-ghost.under{z-index:1}
#stage.cine .cine-tx{z-index:2}
#stage.cine .stage-chapter-rail,#stage.cine .living-wave,#stage.cine .living-aurora-orb,#stage.cine .stage-reading-bar,#stage.cine .fadein,#stage.cine .transition-overlay,#stage.cine .stage-film-grain,#stage.cine .grain,#stage.cine .stage-frame-overlay,#stage.cine .card-sheen,#stage.cine .luxury-sheen-bar{display:none!important}
#stage.cine .cine-plate{position:absolute;inset:-6%;z-index:0;overflow:hidden}
#stage.cine .cine-plate img{width:100%;height:100%;object-fit:cover;filter:blur(26px) brightness(.34) saturate(1.2);transform:scale(1.08);will-change:transform}
#stage.cine .cine-plate::after{content:"";position:absolute;inset:0;background:radial-gradient(90% 80% at 50% 45%,rgba(5,7,11,.15),rgba(5,7,11,.78))}
#stage.cine .content .cw{display:inline-block;will-change:transform,opacity,filter}
#stage.cine .content .t-hero,#stage.cine .content .t-h1,#stage.cine .content .t-quote,#stage.cine .content .vp-viral-text{text-shadow:0 3px 26px rgba(0,0,0,.55),-1px 0 0 rgba(255,40,80,.16),1px 0 0 rgba(40,200,255,.16)}
#stage.cine .content .t-body,#stage.cine .content .t-caption,#stage.cine .content .t-label{text-shadow:0 2px 14px rgba(0,0,0,.6)}
#stage.cine .source{color:rgba(203,213,225,.88)!important;text-shadow:0 2px 12px rgba(0,0,0,.85);letter-spacing:.01em}
#stage.cine .cine-strip{background:transparent!important;border-color:transparent!important;box-shadow:none!important;backdrop-filter:none!important;-webkit-backdrop-filter:none!important}
#stage.cine .frame.cine-feather{border-radius:0!important;box-shadow:none!important;border:0!important;-webkit-mask-image:radial-gradient(ellipse 72% 70% at 50% 50%,#000 58%,transparent 100%);mask-image:radial-gradient(ellipse 72% 70% at 50% 50%,#000 58%,transparent 100%)}
#stage.cine .frame.cine-feather .frame-inner{border-radius:0!important;background:transparent!important}
#stage.cine .cine-post{position:absolute;inset:0;z-index:420;pointer-events:none}
#stage.cine .cine-vignette{position:absolute;inset:0;background:radial-gradient(ellipse 78% 74% at 50% 48%,transparent 52%,rgba(0,0,0,.62) 100%)}
#stage.cine .cine-grain{position:absolute;inset:-64px;opacity:.05;mix-blend-mode:overlay;background-size:256px 256px}
#stage.cine .cine-letterbox{position:absolute;left:0;right:0;height:0;background:#020305;z-index:430}
#stage.cine .cine-letterbox.top{top:0}#stage.cine .cine-letterbox.bot{bottom:0}
#stage.cine .cine-fx{position:absolute;inset:0;z-index:410;pointer-events:none;opacity:0}
#stage.cine .cine-flyer{position:absolute;z-index:440;white-space:nowrap;pointer-events:none;transform-origin:0 0}
#stage.cine .cine-fg{position:absolute;inset:0;z-index:3;pointer-events:none;-webkit-mask-image:radial-gradient(ellipse 34% 46% at var(--fx,50%) var(--fy,52%),#000 55%,transparent 100%);mask-image:radial-gradient(ellipse 34% 46% at var(--fx,50%) var(--fy,52%),#000 55%,transparent 100%)}
#stage.cine .cine-bokeh{position:absolute;inset:-80px;z-index:6;pointer-events:none}
#stage.cine .cine-bokeh i{position:absolute;border-radius:50%;background:radial-gradient(circle,rgba(255,214,150,.55),rgba(255,190,110,0) 70%);filter:blur(6px)}
#stage.cine .cine-chapnum{position:absolute;right:6%;top:50%;transform:translateY(-50%);font:900 560px/0.8 "Anton","Bebas Neue",sans-serif;color:transparent;-webkit-text-stroke:2px rgba(245,183,0,.22);letter-spacing:-.02em;z-index:1;pointer-events:none}
`;
    document.head.appendChild(st);
    const NS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("width", "0"); svg.setAttribute("height", "0");
    svg.style.position = "absolute";
    svg.innerHTML = `
<filter id="cineMB" x="-20%" y="-20%" width="140%" height="140%" color-interpolation-filters="sRGB"><feGaussianBlur id="cineMBb" stdDeviation="0 0"/></filter>
<filter id="cineRGB" x="-5%" y="-5%" width="110%" height="110%" color-interpolation-filters="sRGB">
 <feColorMatrix in="SourceGraphic" type="matrix" values="1 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 1 0" result="r"/>
 <feOffset id="cineRGBr" in="r" dx="0" dy="0" result="ro"/>
 <feColorMatrix in="SourceGraphic" type="matrix" values="0 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 1 0" result="gb"/>
 <feOffset id="cineRGBc" in="gb" dx="0" dy="0" result="co"/>
 <feBlend in="ro" in2="co" mode="screen"/>
</filter>`;
    document.body.appendChild(svg);
  }
  function setMB(dx, dy) {
    const b = document.getElementById("cineMBb");
    if (b) b.setAttribute("stdDeviation", `${dx.toFixed(1)} ${dy.toFixed(1)}`);
  }
  function setRGB(px) {
    const r = document.getElementById("cineRGBr"), c = document.getElementById("cineRGBc");
    if (r) r.setAttribute("dx", (-px).toFixed(1));
    if (c) c.setAttribute("dx", px.toFixed(1));
  }

  let grainURL = null;
  function grainTile() {
    if (grainURL) return grainURL;
    try {
      const c = document.createElement("canvas"); c.width = c.height = 256;
      const g = c.getContext("2d"); const img = g.createImageData(256, 256); const r = rngFor("cine-grain");
      for (let i = 0; i < img.data.length; i += 4) { const v = 70 + r() * 150; img.data[i] = img.data[i + 1] = img.data[i + 2] = v; img.data[i + 3] = 255; }
      g.putImageData(img, 0, 0); grainURL = c.toDataURL("image/png");
    } catch (_) { grainURL = ""; }
    return grainURL;
  }

  /* ---------------------------------------------------------- ghost (outgoing frame) */
  /* Frozen copy of the frame on screen (shared by the cinematic edit and the calm cinema layer, stage/calm.js):
     every stage child except `skip` classes, canvases repainted, playing <video> clips frozen into a canvas still. */
  C.cloneFrame = function (stage, cls, skip) {
    const g = document.createElement("div");
    g.className = cls;
    const skipSet = skip || [];
    const keep = (ch) => !(ch.classList && skipSet.some((k) => ch.classList.contains(k)));
    [...stage.children].filter(keep).forEach((ch) => g.appendChild(ch.cloneNode(true)));
    const live = [...stage.children].filter(keep);
    const src = live.flatMap((ch) => (ch.tagName === "CANVAS" ? [ch] : [...ch.querySelectorAll("canvas")]));
    const dst = [...g.querySelectorAll("canvas")];
    src.forEach((cv, i) => { try { if (dst[i]) dst[i].getContext("2d").drawImage(cv, 0, 0); } catch (_) {} });
    const vSrc = live.flatMap((ch) => (ch.tagName === "VIDEO" ? [ch] : [...ch.querySelectorAll("video")]));
    const vDst = [...g.querySelectorAll("video")];
    vSrc.forEach((v, i) => {
      const d = vDst[i];
      if (!d) return;
      const cv = document.createElement("canvas");
      cv.width = Math.max(2, v.videoWidth || 2); cv.height = Math.max(2, v.videoHeight || 2);
      cv.className = d.className; cv.style.cssText = d.style.cssText;
      try { cv.getContext("2d").drawImage(v, 0, 0, cv.width, cv.height); } catch (_) {}
      d.replaceWith(cv);
    });
    return g;
  };
  C.capture = function (stage, nextSlide) {
    C.ghostNode = null;
    if (!C.isOn(nextSlide) || !stage || !C.prevSlide || !stage.children.length) return null;
    const g = C.cloneFrame(stage, "cine-ghost", ["cine-ghost", "cine-post", "cine-fx", "cine-flyer"]);
    C.ghostNode = g;
    return g;
  };
  /* keep the frozen outgoing frame on screen while the next beat loads (no blank frame on the live stage) */
  C.hold = function (stage) {
    if (C.ghostNode && stage) { stage.classList.add("cine"); ensureDefs(); stage.appendChild(C.ghostNode); }
  };

  /* ---------------------------------------------------------- camera personalities per act */
  const ACT_CAM = {
    1: { name: "handheld", shake: 2.4, rot: 0.14, amp: 1.0, moves: ["push-in", "track", "pull-back", "push-in"] },
    2: { name: "subjective", shake: 1.0, rot: 0.05, amp: 1.1, moves: ["push-in", "dutch", "push-in", "crane"] },
    3: { name: "observational", shake: 0, rot: 0, amp: 0.8, moves: ["track", "pull-back", "track", "crane"] },
    4: { name: "symmetric", shake: 0.5, rot: 0, amp: 0.9, moves: ["push-in", "pull-back", "push-in"] },
    5: { name: "steady", shake: 0, rot: 0, amp: 0.85, moves: ["push-in", "crane", "pull-back"] },
  };
  function camPlan(slide, r, dir, prevMove) {
    const prof = ACT_CAM[Number(slide.act) || 1] || ACT_CAM[1];
    let moves = prof.moves.filter((m) => m !== prevMove);
    if (slide.cine_camera) moves = [String(slide.cine_camera)];
    const move = moves[Math.floor(r() * moves.length)] || "push-in";
    const photo = PHOTO_TPL.test(tplOf(slide));
    const a = prof.amp * (photo ? 0.6 : 1);
    const p = { move, prof, s0: 1.012, s1: 1.012, x0: 0, x1: 0, y0: 0, y1: 0, r0: 0, r1: 0 };
    if (move === "push-in") { p.s0 = 1.0; p.s1 = 1.0 + 0.05 * a; p.x0 = -dir * 10 * a; p.x1 = dir * 10 * a; }
    else if (move === "pull-back") { p.s0 = 1.0 + 0.055 * a; p.s1 = 1.004; p.y0 = -8 * a; p.y1 = 6 * a; }
    else if (move === "track") { p.s0 = p.s1 = 1.035; p.x0 = -dir * 26 * a; p.x1 = dir * 26 * a; }
    else if (move === "crane") { p.s0 = 1.03; p.s1 = 1.045; p.y0 = 20 * a; p.y1 = -18 * a; }
    else if (move === "dutch") { p.s0 = 1.03; p.s1 = 1.06; p.r0 = -0.55 * dir; p.r1 = 0.35 * dir; }
    else if (move === "lock") { p.s0 = p.s1 = 1.0; }
    return p;
  }
  function camAt(p, t, dur, seedPh) {
    const u = smoother(t / Math.max(1, dur));
    let sc = p.s0 + (p.s1 - p.s0) * u, x = p.x0 + (p.x1 - p.x0) * u, y = p.y0 + (p.y1 - p.y0) * u, rot = p.r0 + (p.r1 - p.r0) * u;
    const sh = p.prof.shake;
    if (sh) {
      x += sh * (Math.sin(t * 1.7 + seedPh) * 0.6 + Math.sin(t * 3.9 + seedPh * 2) * 0.3 + Math.sin(t * 7.3 + seedPh * 3) * 0.1);
      y += sh * (Math.sin(t * 1.3 + seedPh * 1.7) * 0.6 + Math.sin(t * 4.4 + seedPh) * 0.3 + Math.sin(t * 8.1) * 0.1);
      rot += p.prof.rot * Math.sin(t * 0.9 + seedPh);
    }
    return { sc, x, y, rot };
  }
  const camCss = (c) => `translate3d(${c.x.toFixed(2)}px,${c.y.toFixed(2)}px,0) rotate(${c.rot.toFixed(3)}deg) scale(${c.sc.toFixed(4)})`;

  /* ---------------------------------------------------------- kinetic typography */
  function splitWords(el) {
    const out = [];
    const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT, null);
    const nodes = [];
    while (walker.nextNode()) nodes.push(walker.currentNode);
    nodes.forEach((tn) => {
      const txt = tn.nodeValue;
      if (!txt || !txt.trim()) return;
      const frag = document.createDocumentFragment();
      txt.split(/(\s+)/).forEach((part) => {
        if (!part) return;
        if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
        const sp = document.createElement("span");
        sp.className = "cw"; sp.textContent = part;
        const emph = tn.parentElement && tn.parentElement.closest(".acc, .dng, .hl, em, strong, b");
        if (emph && emph !== el && el.contains(emph)) sp.dataset.emph = "1";
        frag.appendChild(sp); out.push(sp);
      });
      tn.parentNode.replaceChild(frag, tn);
    });
    return out;
  }
  /* time (s) at which each displayed word is spoken: matched against `say`, at the beat's speaking rate */
  function wordTimes(words, slide, dur, lead) {
    // narration clock: ~150 wpm (same model as the reel renderer); a "(pause)" adds 1.4 s at its position
    const raw = say(slide).replace(/\(pause\)/gi, " __pause__ ").split(/\s+/).filter(Boolean);
    const sw = [], at = [];
    let clock = 0;
    raw.forEach((w) => { if (w === "__pause__") { clock += 1.4; return; } sw.push(norm(w)); at.push(clock); clock += 1 / 2.5; });
    let k0 = 0, last = lead - 0.12;
    return words.map((w) => {
      const n = norm(w.textContent);
      let k = -1;
      if (n) {
        for (let j = k0; j < sw.length; j += 1) if (sw[j] === n || (n.length >= 4 && sw[j].startsWith(n.slice(0, 4)))) { k = j; break; }
      }
      let t;
      if (k >= 0) { t = lead + at[k]; k0 = k + 1; } else t = last + 0.16;
      t = Math.max(t, last + 0.07);
      last = t;
      return t;
    }).map((t) => {
      // every word (incl. the 0.5 s emphasis punch) must land before the reel cuts on the end of the narration
      const reelDur = Number(slide.reel_duration) || (clock + 0.45);
      return Math.min(t, Math.max(lead + 0.3, Math.min(dur * 0.78, reelDur - 0.8)));
    });
  }

  /* ---------------------------------------------------------- transition choice */
  function sharedWord(a, b) {
    const A = new Set(tokens(a).map(norm).filter((w) => w.length >= 3 && !STOP.has(w)));
    const B = tokens(b).map(norm);
    for (const w of B) if (A.has(w)) return w;
    return "";
  }
  C.pick = function (prev, cur, hist) {
    if (!prev) return { type: "none" };
    if (cur.cine_transition) return { type: String(cur.cine_transition) };
    const last = hist.slice(-2).map((h) => h.type);
    const r = rngFor(`${cur._seed || cur.say || ""}:cine-tr`);
    const chapterChange = (prev.chapter_title && cur.chapter_title && prev.chapter_title !== cur.chapter_title) || tplOf(cur) === "chapter_card";
    if (chapterChange) return { type: "burn" };
    if (cur.continues) return { type: "match" };
    if (/\(pause\)\s*$/i.test(say(prev))) return { type: "cut" };
    const shared = sharedWord(mainText(prev), mainText(cur));
    if (shared && !last.includes("carry")) return { type: "carry", word: shared };
    const sinceGlitch = (() => { for (let i = hist.length - 1, n = 0; i >= 0; i -= 1, n += 1) if (hist[i].type === "glitch") return n; return 99; })();
    if (NUMERIC_TPL.test(tplOf(cur)) && sinceGlitch >= 14 && (Number(cur.act) || 1) >= 2) return { type: "glitch" };
    const sinceLeak = (() => { for (let i = hist.length - 1, n = 0; i >= 0; i -= 1, n += 1) if (hist[i].type === "leak") return n; return 99; })();
    let pool;
    const v2 = String(cur.cine_kit || "") === "v2";
    if (PHOTO_TPL.test(tplOf(prev)) && PHOTO_TPL.test(tplOf(cur))) pool = v2 ? ["match", "whip", "zoom", "blur", "flash", "push"] : ["match", "whip", "zoom", "match"];
    else pool = v2 ? ["whip", "zoom", "mask", "ink", "push", "wipe", "blur", sinceLeak >= 6 ? "leak" : "zoom"] : ["whip", "zoom", "mask", "whip", "mask", sinceLeak >= 6 ? "leak" : "zoom"];
    pool = pool.filter((p) => !last.includes(p));
    if (!pool.length) pool = ["mask"];
    const type = pool[Math.floor(r() * pool.length)];
    const shape = ["circle", "diagonal", "bars"][Math.floor(r() * 3)];
    return { type, shape, vertical: type === "whip" && r() < 0.25 };
  };
  const TDUR = { none: 0, cut: 0, match: 0.32, whip: 0.5, zoom: 0.62, mask: 0.72, leak: 0.85, burn: 1.15, glitch: 0.4, carry: 0.8, dim: 1.3,
    /* viral-v2 additions (never chosen for a viral-v1 deck: v1 lint only allows the ten above) */
    flash: 0.45, blur: 0.6, ink: 0.85, push: 0.55, wipe: 0.6, punch: 0.3 };
  const TCUE = { whip: "whoosh-whip", zoom: "whoosh", mask: "swish", leak: "whoosh-silk", glitch: "glitch-zap", carry: "swoosh-reverse",
    flash: "shutter", blur: "whoosh-silk", ink: "swish", push: "whoosh", wipe: "swoosh-reverse", punch: "boom" };
  C.TRANSITIONS = Object.keys(TDUR).filter((k) => k !== "none");

  /* ---------------------------------------------------------- apply to a freshly built beat */
  /* Safe area (frame px) for content under the camera over the whole beat: inside the letterbox bars and
     pulled in so the push/track/dutch move never carries text past the frame edge. Used by Stage.fitText. */
  C._cam = null;
  C.safeRect = function (o) {
    const W = o.W || 1920, H = o.H || 1080;
    const lb = C._cam && C._cam.letterbox ? (o.letterbox || 118) : 0;
    const L = o.insetX, R = W - o.insetX, T = o.insetY + lb, B = H - o.insetY - lb;
    if (!C._cam) return lb ? { x0: L, y0: T, x1: R, y1: B } : null;
    const { cam, dur, ph } = C._cam;
    const cx = W / 2, cy = H / 2;
    let x0 = L, y0 = T, x1 = R, y1 = B;
    for (let i = 0; i <= 16; i += 1) {
      const c = camAt(cam, (dur * i) / 16, dur, ph);
      const rad = Math.abs(c.rot) * Math.PI / 180;
      const ex = rad * cy, ey = rad * cx;
      x0 = Math.max(x0, cx + (L + ex - cx - c.x) / c.sc); x1 = Math.min(x1, cx + (R - ex - cx - c.x) / c.sc);
      y0 = Math.max(y0, cy + (T + ey - cy - c.y) / c.sc); y1 = Math.min(y1, cy + (B - ey - cy - c.y) / c.sc);
    }
    return { x0, y0, x1, y1 };
  };
  C.apply = function (stage, content, slide, th, dur) {
    C._cam = null;
    if (!C.isOn(slide)) { C.prevSlide = null; C.ghostNode = null; return null; }
    ensureDefs();
    const hooks0 = Array.isArray(S._seekHooks) ? S._seekHooks.length : 0; // template hooks (time-warpable)
    const tname = tplOf(slide);
    const act = Number(slide.act) || 1;
    const r = rngFor(`${slide._seed || slide.say || tname}:cine`);
    stage.classList.add("cine", `cine-act-${act}`);
    const ghost = C.ghostNode && C.ghostNode.parentNode === stage ? C.ghostNode : (C.ghostNode ? (stage.appendChild(C.ghostNode), C.ghostNode) : null);

    // 1. strip chrome: transition overlays, fades, rails, frames/panels on cards
    stage.querySelectorAll(":scope > .fadein, :scope > .transition-overlay, :scope > .stage-chapter-rail, :scope > .stage-film-grain").forEach((e) => e.remove());
    content.querySelectorAll("*").forEach((e) => {
      if (e.closest("[data-cine-keep]")) return;
      const cs = getComputedStyle(e);
      const rct = e.getBoundingClientRect();
      if (rct.width < 140 || rct.height < 60) return;
      if (e.classList.contains("frame")) { if (!e.classList.contains("fullbleed") && rct.width < 1800) e.classList.add("cine-feather"); return; }
      const hasBorder = parseFloat(cs.borderTopWidth) > 0 && cs.borderTopStyle !== "none" && !/rgba\(0, 0, 0, 0\)/.test(cs.borderTopColor);
      const hasPanel = (cs.backgroundColor && cs.backgroundColor !== "rgba(0, 0, 0, 0)") || /gradient/.test(cs.backgroundImage);
      const panelish = hasBorder || cs.boxShadow !== "none" || (hasPanel && parseFloat(cs.borderTopLeftRadius) > 2);
      if (panelish && rct.width < 1880 && !/vp-|fullbleed/.test(e.className)) e.classList.add("cine-strip");
    });
    // readability floor for supporting text (mobile viewing): body ≥ 30px, captions/sources ≥ 23px
    content.querySelectorAll(".t-body, .t-caption, .t-label, .t-eyebrow, .src, [class*='source'], [class*='footer'], [class*='note']").forEach((e) => {
      if (e.closest("[data-cine-keep]")) return;
      const fs = parseFloat(getComputedStyle(e).fontSize) || 0;
      const isBody = e.classList.contains("t-body");
      const floor = isBody ? 30 : 23;
      if (fs && fs < floor && (e.textContent || "").trim()) e.style.fontSize = floor + "px";
    });

    // 1b. purposeful framing: a layout that only fills a strip of the frame (cards along the top, a short list…)
    //     is re-composed to the optical centre and enlarged, instead of leaving half the frame empty.
    if (!PHOTO_TPL.test(tname) && !content.querySelector("[data-cine-keep]") && !slide.cine_no_compose) {
      const sr0 = stage.getBoundingClientRect(); const k0 = 1920 / (sr0.width || 1920);
      let x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
      content.querySelectorAll(".t-hero,.t-h1,.t-h2,.t-body,.t-quote,.t-number,.t-eyebrow,.t-label,.frame,.card,img").forEach((e) => {
        if (e.closest(".fullbleed") || e.classList.contains("source")) return;
        const r0 = e.getBoundingClientRect(); if (r0.width < 4 || r0.height < 4) return;
        x0 = Math.min(x0, (r0.left - sr0.left) * k0); y0 = Math.min(y0, (r0.top - sr0.top) * k0);
        x1 = Math.max(x1, (r0.right - sr0.left) * k0); y1 = Math.max(y1, (r0.bottom - sr0.top) * k0);
      });
      const bw = x1 - x0, bh = y1 - y0;
      if (bw > 0 && bh > 0 && bh < 620 && (y0 + bh / 2) < 470) {
        const sc = Math.max(1, Math.min(1.3, 900 / bh, 1760 / bw));
        const cx = (x0 + x1) / 2, cy = (y0 + y1) / 2;
        // credit lines (.source / .note) are pinned to the frame edge: measure them before the move…
        const pinned = [...content.querySelectorAll(":scope > .source, :scope > .note")].map((e) => {
          const r = e.getBoundingClientRect();
          return [e, ((r.left + r.right) / 2 - sr0.left) * k0, ((r.top + r.bottom) / 2 - sr0.top) * k0];
        });
        const tx = 960 - cx, ty = 520 - cy;
        content.style.transformOrigin = `${cx.toFixed(0)}px ${cy.toFixed(0)}px`;
        content.style.scale = sc.toFixed(3);
        content.style.translate = `${tx.toFixed(1)}px ${ty.toFixed(1)}px`;
        // …then counter-transform them so the re-compose doesn't push them off the bottom of the frame
        pinned.forEach(([e, px, py]) => {
          const dx = (px - cx - tx) / sc + cx - px, dy = (py - cy - ty) / sc + cy - py;
          e.style.translate = `${dx.toFixed(1)}px ${dy.toFixed(1)}px`;
          if (sc !== 1) e.style.scale = (1 / sc).toFixed(4);
        });
      }
    }

    // 2. depth plate behind beats that would sit on a flat background
    const firstImg = content.querySelector("img[src]");
    const hasBgImg = Boolean(stage.querySelector(":scope > .bgimg, :scope > .depth")) || PHOTO_TPL.test(tname) || Boolean(content.querySelector(".fullbleed img"));
    const plateSrc = (firstImg && firstImg.getAttribute("src")) || C.lastImg;
    if (!hasBgImg && plateSrc && !slide.cine_no_plate) {
      const plate = document.createElement("div"); plate.className = "cine-plate";
      const im = document.createElement("img"); im.src = plateSrc; im.alt = ""; if (S.preblur) S.preblur(im); plate.appendChild(im);
      const bgEl = stage.querySelector(":scope > .bg");
      if (bgEl && bgEl.nextSibling) stage.insertBefore(plate, bgEl.nextSibling); else stage.insertBefore(plate, stage.firstChild);
    }
    if (firstImg) C.lastImg = firstImg.getAttribute("src") || C.lastImg;
    else { const b = stage.querySelector(".bgimg img"); if (b) C.lastImg = b.getAttribute("src") || C.lastImg; }

    // 3. camera rig: .cine-tx (transition transform) > .cine-world (camera) > all layers
    const tx = document.createElement("div"); tx.className = "cine-tx";
    const world = document.createElement("div"); world.className = "cine-world";
    tx.appendChild(world);
    [...stage.children].forEach((ch) => { if (ch !== ghost) world.appendChild(ch); });
    stage.appendChild(tx);
    if (ghost) stage.appendChild(ghost);

    // multiplane: background layers drift against the camera, photo subject split from its background
    const bgLayers = [...world.querySelectorAll(":scope > .bgimg, :scope > .cine-plate, :scope > .depth, :scope > .glow, :scope > .leak")];
    const vpPhoto = content.querySelector(".vp-canvas");
    let fg = null, fgImg = null, srcImg = null, shotWrap = null, fgShot = null, badge = null;
    const shot = slide.shot && typeof slide.shot === "object" ? slide.shot : null;
    if (vpPhoto && shot) {
      // authored framing inside one photo (continuous scene across beats): wrapper gets the camera, img stays put
      const im = vpPhoto.querySelector("img");
      if (im) {
        shotWrap = document.createElement("div"); shotWrap.className = "cine-shot";
        Object.assign(shotWrap.style, { position: "absolute", inset: "0", transformOrigin: "0 0" });
        im.parentNode.insertBefore(shotWrap, im); shotWrap.appendChild(im);
        Object.assign(im.style, { width: "100%", height: "100%", objectFit: "cover" });
        if (shot.badge) {
          badge = document.createElement("div"); badge.className = "cine-rec";
          badge.innerHTML = `<i></i>${String(shot.badge.text || "REC")}`;
          Object.assign(badge.style, { position: "absolute", left: (shot.badge.x ?? 50) + "%", top: (shot.badge.y ?? 50) + "%", transform: "translate(-50%,-50%)",
            font: "800 22px/1 Inter,Vazirmatn,sans-serif", color: "#fff", letterSpacing: ".12em", padding: "7px 11px", borderRadius: "6px",
            background: "rgba(0,0,0,.55)", display: "flex", alignItems: "center", gap: "7px", opacity: "0" });
          const dot = badge.querySelector("i");
          Object.assign(dot.style, { width: "10px", height: "10px", borderRadius: "50%", background: "#ff3b30", boxShadow: "0 0 12px #ff3b30" });
          if (shot.badge.screen) {
            // viewfinder overlay pinned to the frame (the phone's point of view), not to the photo
            Object.assign(badge.style, { left: "86px", top: "78px", transform: "none", background: "rgba(0,0,0,.35)", zIndex: "425" });
            stage.appendChild(badge);
          } else shotWrap.appendChild(badge);
        }
      }
    }
    if (vpPhoto && !slide.cine_no_split) {
      srcImg = vpPhoto.querySelector("img");
      if (srcImg) {
        fg = vpPhoto.cloneNode(true); fg.classList.add("cine-fg"); fg.classList.remove("fullbleed");
        fg.style.setProperty("--fx", (slide.focus_x ?? 50) + "%"); fg.style.setProperty("--fy", (slide.focus_y ?? 50) + "%");
        fgImg = fg.querySelector("img");
        fgShot = fg.querySelector(".cine-shot");
        vpPhoto.parentNode.insertBefore(fg, vpPhoto.nextSibling);
      }
    }
    const bokeh = document.createElement("div"); bokeh.className = "cine-bokeh";
    if (act <= 2 || r() < 0.4) {
      for (let i = 0; i < 7; i += 1) {
        const d = document.createElement("i"); const s = 18 + r() * 46;
        Object.assign(d.style, { left: (r() * 2000) + "px", top: (r() * 1150) + "px", width: s + "px", height: s + "px", opacity: (0.05 + r() * 0.12).toFixed(2) });
        bokeh.appendChild(d);
      }
      world.appendChild(bokeh);
    }

    const prevMove = (C.history[C.history.length - 1] || {}).move;
    const impactTpl = /^(title_card|hook_title|punch_in|chapter_card)$/.test(tname) || slide.cine_impact;
    const tr = C.pick(C.prevSlide, slide, C.history);
    if (tr.type === "whip" || tr.type === "burn") C.dir = tr.type === "burn" ? -C.dir : C.dir;
    const dir = C.dir;
    const cam = camPlan(slide, r, dir, prevMove);
    const ph = r() * 6.28;
    const T = ghost ? (TDUR[tr.type] ?? 0.5) : 0;

    // 4. kinetic typography (word by word on the narration)
    const lead = Math.max(0.25, Math.min(0.6, T * 0.7));
    const heads = [...content.querySelectorAll(TEXT_SEL)].filter((e) => !e.closest("[data-cine-keep]") && (e.textContent || "").trim()).slice(0, 2);
    if (!heads.length) { const h1 = content.querySelector(".t-h1"); if (h1 && !h1.closest("[data-cine-keep]")) heads.push(h1); }
    let words = [];
    heads.forEach((h) => {
      // the beat's words are choreographed here: neutralise the template's own per-span entrance tweens
      h.querySelectorAll("*").forEach((d) => {
        if (window.gsap) window.gsap.killTweensOf(d);
        ["opacity", "transform", "filter", "clipPath", "visibility", "translate", "scale"].forEach((k) => { d.style[k] = ""; });
      });
      words = words.concat(splitWords(h));
    });
    const wt = wordTimes(words, slide, dur, lead);
    const chapter = tname === "chapter_card";

    // 5. chapter title sequence: letterbox + giant outline numeral
    const post = document.createElement("div"); post.className = "cine-post";
    const vig = document.createElement("div"); vig.className = "cine-vignette"; post.appendChild(vig);
    const grain = document.createElement("div"); grain.className = "cine-grain";
    const gu = grainTile(); if (gu) grain.style.backgroundImage = `url(${gu})`;
    post.appendChild(grain);
    let lbT = null, lbB = null, chapNum = null;
    if (chapter || slide.cine_letterbox) {
      lbT = document.createElement("div"); lbT.className = "cine-letterbox top";
      lbB = document.createElement("div"); lbB.className = "cine-letterbox bot";
      post.append(lbT, lbB);
      if (chapter && slide.number) {
        chapNum = document.createElement("div"); chapNum.className = "cine-chapnum";
        chapNum.textContent = String(slide.number).padStart(2, "0");
        world.insertBefore(chapNum, world.querySelector(":scope > .content"));
      }
    }
    stage.appendChild(post);
    C._cam = { cam, dur, ph, letterbox: Boolean(lbT) };
    const fxl = document.createElement("div"); fxl.className = "cine-fx"; stage.appendChild(fxl);

    // 6. transition setup
    let flyer = null, fly = null, target = null;
    if (ghost && tr.type === "carry") {
      const gw = [...ghost.querySelectorAll(".cw")].find((w) => norm(w.textContent) === tr.word);
      target = words.find((w) => norm(w.textContent) === tr.word);
      if (gw && target) {
        const sr = stage.getBoundingClientRect(); const k = 1920 / (sr.width || 1920);
        const g0 = gw.getBoundingClientRect();
        // measure the target at rest under the camera at time T
        world.style.transform = camCss(camAt(cam, T, dur, ph));
        const t0 = target.getBoundingClientRect();
        world.style.transform = "";
        const gcs = getComputedStyle(gw), tcs = getComputedStyle(target);
        flyer = document.createElement("div"); flyer.className = "cine-flyer";
        flyer.textContent = gw.textContent;
        Object.assign(flyer.style, { font: gcs.font, color: gcs.color, letterSpacing: gcs.letterSpacing, textTransform: gcs.textTransform, left: "0px", top: "0px" });
        stage.appendChild(flyer);
        fly = {
          x0: (g0.left - sr.left) * k, y0: (g0.top - sr.top) * k, x1: (t0.left - sr.left) * k, y1: (t0.top - sr.top) * k,
          s1: (parseFloat(tcs.fontSize) || 1) / (parseFloat(gcs.fontSize) || 1), c1: tcs.color,
        };
        gw.style.visibility = "hidden";
        // the carried word lands exactly when the transition ends
        const idx = words.indexOf(target); if (idx >= 0) wt[idx] = Math.min(wt[idx], T);
      } else tr.type = "zoom";
    }
    if (ghost && (tr.type === "mask" || tr.type === "ink" || tr.type === "wipe")) ghost.classList.add("under");
    let wbar = null;
    if (ghost && tr.type === "flash") { fxl.style.mixBlendMode = "normal"; fxl.style.background = "#fff"; }
    if (ghost && tr.type === "wipe") {
      wbar = document.createElement("div");
      Object.assign(wbar.style, { position: "absolute", top: "-10%", bottom: "-10%", width: "26px", zIndex: "440", pointerEvents: "none", background: "var(--c-accent, #F5B700)", boxShadow: "0 0 60px var(--c-accent, #F5B700)", opacity: "0", transform: "skewX(-8deg)" });
      stage.appendChild(wbar);
    }
    const inkR = ghost && tr.type === "ink" ? rngFor(`${slide._seed || slide.say || ""}:ink`) : null;
    const inkPh = inkR ? [inkR() * 6.28, inkR() * 6.28, inkR() * 6.28, inkR() * 6.28] : null;
    const inkPts = inkR ? Array.from({ length: 72 }, (_, i) => { const a = (i / 72) * Math.PI * 2; return 1 + 0.09 * Math.sin(3 * a + inkPh[0]) + 0.05 * Math.sin(5 * a + inkPh[1]) + 0.03 * Math.sin(9 * a + inkPh[2]) + 0.015 * Math.sin(17 * a + inkPh[3]); }) : null;
    const inkC = inkR ? [30 + inkR() * 40, 35 + inkR() * 30] : null;
    if (ghost && (tr.type === "cut" || tr.type === "none")) ghost.style.display = "none";
    if (tr.type === "leak" || tr.type === "burn") {
      fxl.style.mixBlendMode = "screen";
      fxl.style.background = tr.type === "burn"
        ? "radial-gradient(40% 55% at 30% 60%,rgba(255,240,210,1),rgba(255,140,40,.85) 35%,rgba(180,40,10,.0) 70%),radial-gradient(35% 40% at 75% 35%,rgba(255,200,120,.9),rgba(255,90,20,0) 70%)"
        : "radial-gradient(60% 80% at 20% 40%,rgba(255,180,90,.85),rgba(255,120,40,0) 70%),radial-gradient(40% 60% at 85% 70%,rgba(255,90,60,.5),rgba(255,90,60,0) 70%)";
    }

    // sound cues: keep the beat's own data cues, drop stacked entrance whooshes; add motivated transition cues
    if (Array.isArray(S.cues)) S.cues = S.cues.filter((c) => !(c.t < 1.2 && /whoosh|tick|swish|sweep/.test(String(c.type))));
    const cue = (t, type, label) => { if (S.fx && S.fx.cue) S.fx.cue(t, type, "cine:" + label); };
    if (ghost) {
      if (TCUE[tr.type]) cue(0, TCUE[tr.type], tr.type);
      if (tr.type === "burn") { cue(-1.4, "riser-cinematic", "chapter riser (starts in previous beat)"); cue(T * 0.45, "boom", "chapter hit"); }
    }
    // authored sound design: slide.sfx = [{type, word|t, label}] → cue on the narration clock (ambience beds,
    // foley such as a phone tap, an "audio drop" before a refusal …) — listed in the cue sheet for the edit
    if (Array.isArray(slide.sfx) && S.sayClock) {
      const ck = S.sayClock(slide, lead);
      slide.sfx.forEach((x) => { if (!x || !x.type) return; const t0 = x.t != null ? Number(x.t) : (ck.t(x.word || "", 0) ?? 0); cue(t0, String(x.type), x.label || "sfx"); });
    }
    if (chapter && !(ghost && tr.type === "burn")) { const iw = wt.length ? wt[wt.length - 1] + 0.3 : 1.4; cue(iw, "boom", "title lands"); }

    // 6b. retention layer (all text comes from the narration or the slide's own fields):
    //   cine_slam  — pattern interrupt: a spoken word slams full-frame on its narration time (zoom punch + hit)
    //   cine_tease — "but here's the twist" tag: a phrase of the narration pinned top-left from when it's said
    //   chapter_card — YouTube-style chapter scrubber (segments, current one fills) + "CHAPTER n / N"
    const ck2 = S.sayClock ? S.sayClock(slide, lead) : null;
    const slams = (Array.isArray(slide.cine_slam) ? slide.cine_slam : (slide.cine_slam ? [slide.cine_slam] : [])).map((x) => {
      const o = typeof x === "string" ? { word: x } : (x || {});
      const t0 = o.t != null ? Number(o.t) : (ck2 ? ck2.t(String(o.word || ""), null) : null);
      if (t0 == null) return null;
      const el = document.createElement("div"); el.className = "cine-slam";
      el.textContent = String(o.text || o.word || "").toUpperCase();
      Object.assign(el.style, { position: "absolute", left: "0", right: "0", top: "50%", textAlign: "center", zIndex: "445", pointerEvents: "none",
        font: `900 ${o.size || 230}px/0.9 Anton,"Bebas Neue",Montserrat,sans-serif`, letterSpacing: ".01em", color: o.color === "white" ? "#F8FAFC" : "#F5B700",
        textShadow: "0 12px 60px rgba(0,0,0,.75), 0 0 2px rgba(0,0,0,.6)", opacity: "0", transformOrigin: "50% 50%" });
      const dimL = document.createElement("div");
      Object.assign(dimL.style, { position: "absolute", inset: "0", zIndex: "444", pointerEvents: "none", opacity: "0", background: "radial-gradient(ellipse 70% 45% at 50% 50%,rgba(3,5,9,.78),rgba(3,5,9,.35) 70%,rgba(3,5,9,.15))" });
      stage.append(dimL, el);
      cue(t0, "boom", "word slam: " + (o.word || ""));
      return { el, dimL, t0, hold: Number(o.hold) || 0.9 };
    }).filter(Boolean);
    let tease = null;
    if (slide.cine_tease && ck2) {
      const ph = String(slide.cine_tease);
      const firstW = ph.split(/\s+/)[0];
      const t0 = ck2.t(firstW, 0.4);
      const el = document.createElement("div"); el.className = "cine-tease";
      el.innerHTML = `<b style="display:inline-block;width:0;height:0;border-left:16px solid #fff;border-top:10px solid transparent;border-bottom:10px solid transparent;margin-right:14px;vertical-align:middle"></b>`;
      el.appendChild(document.createTextNode(ph));
      const tp = String(slide.cine_tease_pos || (slide.progress_chip ? "top-right-low" : "top-right"));
      const pos = tp === "bottom-right" ? { right: "86px", bottom: "150px" } : tp === "top-left" ? { left: "86px", top: "54px" } : tp === "top-right-low" ? { right: "86px", top: "118px" } : { right: "86px", top: "54px" };
      Object.assign(el.style, pos);
      Object.assign(el.style, { position: "absolute", zIndex: "446", pointerEvents: "none", font: "800 30px/1 Inter,Montserrat,sans-serif", maxWidth: "760px", whiteSpace: "nowrap", color: "#fff",
        background: "#E0242F", padding: "14px 22px 14px 20px", borderRadius: "8px", boxShadow: "0 14px 40px rgba(0,0,0,.45)", opacity: "0", transformOrigin: "0 50%" });
      stage.appendChild(el); cue(t0 - 0.8, "riser-cinematic", "tease tag (short riser into the question)");
      tease = { el, t0 };
    }
    let scrub = null;
    if (chapter && slide.chapter_total) {
      const n = Number(slide.chapter_total) || 5, cur = Number(slide.number) || 1;
      const wrap = document.createElement("div");
      Object.assign(wrap.style, { position: "absolute", left: "120px", right: "120px", bottom: "150px", zIndex: "447", pointerEvents: "none", opacity: "0" });
      const lab = document.createElement("div");
      Object.assign(lab.style, { font: "800 26px/1 Inter,sans-serif", letterSpacing: ".2em", color: "#F8FAFC", marginBottom: "16px", textShadow: "0 2px 12px rgba(0,0,0,.8)" });
      lab.innerHTML = `CHAPTER <span style="color:#F5B700">${cur}</span> / ${n}`;
      const bar = document.createElement("div"); Object.assign(bar.style, { display: "flex", gap: "8px", height: "8px" });
      const fills = [];
      for (let i = 1; i <= n; i += 1) {
        const sg = document.createElement("div"); Object.assign(sg.style, { flex: "1", background: "rgba(248,250,252,.28)", borderRadius: "2px", overflow: "hidden" });
        const f = document.createElement("div"); Object.assign(f.style, { height: "100%", background: "#E0242F", transformOrigin: "0 50%", transform: `scaleX(${i < cur ? 1 : 0})` });
        sg.appendChild(f); bar.appendChild(sg); fills.push(i === cur ? f : null);
      }
      wrap.className = "k-chrome-label"; wrap.append(lab, bar); stage.appendChild(wrap);
      scrub = { wrap, f: fills[cur - 1] };
    }
    // viral-v1 devices on any beat:
    //   cine_freeze     — "but wait": record-scratch freeze-frame on a spoken word (template time holds, frame
    //                     desaturates, pause bars + a red tag), then the beat resumes
    //   cine_subscribe  — one subscribe/like reminder chip, bottom-left, popping on a spoken word
    //   progress_chip   — small corner chip "n/N · chapter" on every beat (set once at project level)
    let freeze = null;
    if (slide.cine_freeze && ck2) {
      const o = typeof slide.cine_freeze === "string" ? { word: slide.cine_freeze } : slide.cine_freeze;
      const t0 = o.t != null ? Number(o.t) : ck2.t(String(o.word || ""), null);
      if (t0 != null) {
        const hold = Math.max(0.6, Number(o.hold) || 1.4);
        S._timeWarp = (t) => (t < t0 ? t : (t < t0 + hold ? t0 : t - hold));
        S._warpUntil = hooks0;
        const veil = document.createElement("div");
        Object.assign(veil.style, { position: "absolute", inset: "0", zIndex: "443", pointerEvents: "none", opacity: "0", backdropFilter: "grayscale(1) contrast(1.15) brightness(.8)", background: "rgba(10,12,18,.18)" });
        const tag = document.createElement("div");
        tag.innerHTML = `<span style="display:inline-block;width:12px;height:38px;background:#fff;margin-right:8px;vertical-align:middle"></span><span style="display:inline-block;width:12px;height:38px;background:#fff;margin-right:22px;vertical-align:middle"></span>`;
        tag.appendChild(document.createTextNode(String(o.text || "WAIT.").toUpperCase()));
        Object.assign(tag.style, { position: "absolute", left: "86px", top: "86px", zIndex: "446", pointerEvents: "none", font: "900 64px/1 Anton,'Bebas Neue',Montserrat,sans-serif", letterSpacing: ".04em", color: "#fff", background: "#E0242F", padding: "18px 30px", borderRadius: "8px", opacity: "0", transformOrigin: "0 50%", boxShadow: "0 18px 50px rgba(0,0,0,.5)" });
        stage.append(veil, tag);
        cue(t0 - 0.02, "vinyl-stop", "but wait — freeze frame");
        freeze = { veil, tag, t0, hold };
      }
    }
    let subChip = null;
    if (slide.cine_subscribe && ck2) {
      const o = typeof slide.cine_subscribe === "string" ? { word: slide.cine_subscribe } : (slide.cine_subscribe === true ? {} : slide.cine_subscribe);
      const t0 = o.t != null ? Number(o.t) : (ck2.t(String(o.word || ""), 1.0) ?? 1.0);
      const el = document.createElement("div");
      el.innerHTML = `<span style="display:inline-block;background:#E0242F;color:#fff;border-radius:6px;padding:12px 18px;margin-right:16px">&#9654;&nbsp; ${String(o.text || "SUBSCRIBE")}</span><span style="vertical-align:middle;opacity:.9">${String(o.sub || "if this helped")}</span>`;
      Object.assign(el.style, { position: "absolute", left: "86px", bottom: "86px", zIndex: "446", pointerEvents: "none", font: "900 28px/1 Inter,Montserrat,sans-serif", letterSpacing: ".06em", color: "#fff", background: "rgba(10,12,18,.82)", padding: "12px 22px 12px 12px", borderRadius: "14px", opacity: "0", boxShadow: "0 14px 40px rgba(0,0,0,.5)", transformOrigin: "0 100%" });
      stage.appendChild(el); cue(t0, "click-mech", "subscribe chip");
      subChip = { el, t0, hold: Number(o.hold) || 3.2 };
    }
    let pchip = null;
    if (slide.progress_chip && Array.isArray(slide._chapters) && slide._chapters.length && tname !== "chapter_map" && !chapter) {
      const N = slide._chapters.length, k = Number(slide._chapter_index) || 1;
      const el = document.createElement("div");
      const ttl = String((S.visibleLabel || ((x) => x))((slide._chapters[k - 1] || {}).short || (slide._chapters[k - 1] || {}).title || "", slide)).replace(/\*/g, "");
      const ttlHtml = ttl ? `<span style="opacity:.45;margin:0 10px">·</span>${ttl}` : "";
      el.innerHTML = `<span style="color:#F5B700">${k}</span><span style="opacity:.6">/${N}</span>${ttlHtml}`;
      const segs = document.createElement("div"); Object.assign(segs.style, { display: "flex", gap: "4px", height: "4px", marginTop: "8px" });
      for (let i = 1; i <= N; i += 1) { const g = document.createElement("div"); Object.assign(g.style, { flex: "1", borderRadius: "2px", background: i < k ? "#F5B700" : (i === k ? "#E0242F" : "rgba(248,250,252,.3)") }); segs.appendChild(g); }
      el.appendChild(segs);
      Object.assign(el.style, { position: "absolute", right: "86px", top: "50px", zIndex: "446", pointerEvents: "none", font: "800 20px/1 Inter,Montserrat,sans-serif", letterSpacing: ".12em", textTransform: "uppercase", color: "#F8FAFC", background: "rgba(8,10,16,.55)", padding: "10px 14px 10px", borderRadius: "8px", maxWidth: "520px", whiteSpace: "nowrap", overflow: "hidden", opacity: "0" });
      el.className = "k-chrome-label"; stage.appendChild(el); pchip = el;
    }
    S.onSeek((t) => {
      if (freeze) {
        const a = t - freeze.t0, on = a >= 0 && a < freeze.hold;
        const q = on ? Math.min(1, a / 0.06) * (1 - smooth((a - freeze.hold + 0.18) / 0.18)) : 0;
        freeze.veil.style.opacity = q.toFixed(3);
        const k = on ? easeOutBack(a / 0.25) : 0;
        freeze.tag.style.opacity = q.toFixed(3); freeze.tag.style.transform = `scale(${(0.6 + 0.4 * k).toFixed(3)}) rotate(-2deg)`;
      }
      if (subChip) { const a = t - subChip.t0; const q = a < 0 ? 0 : (a < subChip.hold ? easeOutBack(a / 0.35) : 1 - smooth((a - subChip.hold) / 0.3)); subChip.el.style.opacity = Math.min(1, Math.max(0, q)).toFixed(3); subChip.el.style.transform = `scale(${(0.7 + 0.3 * Math.max(0, Math.min(1.1, q))).toFixed(3)})`; }
      if (pchip) pchip.style.opacity = (0.95 * smooth((t - 0.4) / 0.5)).toFixed(3);
      slams.forEach((m) => {
        const a = t - m.t0;
        if (a < 0 || a > m.hold + 0.35) { m.el.style.opacity = "0"; m.dimL.style.opacity = "0"; return; }
        const pin = easeOutExpo(a / 0.22), out = smooth((a - m.hold) / 0.3);
        m.el.style.opacity = (Math.min(1, a / 0.08) * (1 - out)).toFixed(3);
        m.el.style.transform = `translateY(-50%) scale(${(2.1 - 1.1 * pin + 0.15 * out).toFixed(4)})`;
        m.el.style.filter = a < 0.22 ? `blur(${((1 - pin) * 14).toFixed(1)}px)` : (out > 0 ? `blur(${(out * 10).toFixed(1)}px)` : "none");
        m.dimL.style.opacity = (smooth(a / 0.15) * (1 - out)).toFixed(3);
      });
      if (tease) { const q = easeOutExpo((t - tease.t0) / 0.5); tease.el.style.opacity = q.toFixed(3); tease.el.style.transform = `translateX(${((1 - q) * 60).toFixed(1)}px) scaleX(${(0.85 + 0.15 * q).toFixed(3)})`; }
      if (scrub) { const q = smooth((t - 0.5) / 0.6); scrub.wrap.style.opacity = q.toFixed(3); if (scrub.f) scrub.f.style.transform = `scaleX(${easeInOutCubic((t - 0.8) / Math.max(1.2, dur - 1.6)).toFixed(4)})`; }
    });

    // 7. one seek hook drives camera, parallax, DOF, words, transition and post
    const bgImgs = bgLayers;
    const rack = stage.querySelector(".bgimg img, .cine-plate img");
    const firstWordT = wt.length ? wt[0] : 1;
    const impacts = impactTpl ? words.map((w, i) => (w.dataset.emph ? wt[i] + 0.12 : null)).filter((x) => x != null).slice(0, 1) : [];
    impacts.forEach((it) => cue(it, "boom", "impact on key word"));
    slams.forEach((m) => impacts.push(m.t0 + 0.02));
    S.onSeek((t) => {
      const c = camAt(cam, t, dur, ph);
      for (let i = 0; i < impacts.length; i += 1) {
        const dt = t - impacts[i];
        if (dt > 0 && dt < 0.5) { const k = Math.exp(-dt * 9) * 14; c.x += k * Math.sin(dt * 70); c.y += k * 0.7 * Math.cos(dt * 83); c.sc += 0.012 * Math.exp(-dt * 7); }
      }
      world.style.transform = camCss(c);
      // parallax: far layers counter-drift; near bokeh over-drifts
      const u = smoother(t / Math.max(1, dur));
      bgImgs.forEach((b, i) => {
        const f = i === 0 ? 1 : 0.6;
        b.style.translate = `${(-(cam.x1 - cam.x0) * 0.9 * u * f).toFixed(2)}px ${(-(cam.y1 - cam.y0) * 0.9 * u * f).toFixed(2)}px`;
        b.style.scale = "1.08";
      });
      bokeh.style.translate = `${((cam.x1 - cam.x0) * 1.8 * u + dir * 40 * u).toFixed(1)}px ${(-12 * u).toFixed(1)}px`;
      if (shotWrap) {
        const f = shot.from || { x: 50, y: 50, z: 1 }, g = shot.to || f;
        const su = shot.ease === "whip" ? easeInOutCubic(clamp(t / 0.7, 0, 1)) : smoother(t / Math.max(1, dur));
        const z = f.z + (g.z - f.z) * su, fx = f.x + (g.x - f.x) * su, fy = f.y + (g.y - f.y) * su;
        // keep the focus point (fx%,fy%) at the frame centre, clamped so the photo always covers the frame
        let ox = 960 - (fx / 100) * 1920 * z, oy = 540 - (fy / 100) * 1080 * z;
        ox = clamp(ox, 1920 - 1920 * z, 0); oy = clamp(oy, 1080 - 1080 * z, 0);
        const tf = `translate3d(${ox.toFixed(2)}px,${oy.toFixed(2)}px,0) scale(${z.toFixed(4)})`;
        shotWrap.style.transform = tf; if (srcImg) srcImg.style.transform = "none";
        if (fgShot) { fgShot.style.transform = tf; const fi = fgShot.querySelector("img"); if (fi) fi.style.transform = "none"; }
        if (shot.ease === "whip") { const v = Math.sin(Math.PI * clamp(t / 0.7, 0, 1)); vpPhoto.style.filter = `url(#cineMB)`; setMB(v * 60, 0); }
        if (badge) { const bp = clamp((t - 0.5) / 0.3, 0, 1); badge.style.opacity = (bp * (Math.floor(t * 2) % 2 === 0 ? 1 : 0.75)).toFixed(2); }
        const fb = fg && fg.querySelector(".cine-rec"); if (fb) fb.style.opacity = "0";
      }
      if (fg && fgImg && srcImg) {
        if (!shotWrap) fgImg.style.transform = srcImg.style.transform;
        fg.style.translate = `${((cam.x1 - cam.x0) * 0.45 * u + dir * 9 * u).toFixed(2)}px ${(-6 * u).toFixed(2)}px`;
        fg.style.scale = (1 + 0.018 * u).toFixed(4);
        if (!(shot && shot.ease === "whip" && t < 0.7)) vpPhoto.style.filter = `blur(${(1.2 + 1.4 * u).toFixed(2)}px)`;
      }
      // depth of field: background racks out of focus as the words arrive
      // (the plate is already 26 px soft: +3 px is invisible there, and re-blurring it every frame was the stage's
      // biggest per-frame cost, so only a sharp background racks; the value is quantised so a settled rack costs nothing)
      if (rack && !fg && !rack.closest(".cine-plate")) {
        const fp = smooth((t - firstWordT + 0.2) / 0.9);
        const f = fp <= 0.001 ? "none" : `blur(${(Math.round(fp * 32) / 10).toFixed(1)}px)`;
        if (rack.style.filter !== f) rack.style.filter = f;
      }
      // words
      for (let i = 0; i < words.length; i += 1) {
        const w = words[i], p = clamp((t - wt[i]) / (w.dataset.emph ? 0.5 : 0.42), 0, 1);
        if (w === target && fly && t < T) { w.style.opacity = "0"; continue; }
        const e = easeOutExpo(p);
        if (w.dataset.emph) {
          const s = 1.32 - 0.32 * easeOutBack(p);
          w.style.transform = `translate3d(0,${((1 - e) * 18).toFixed(1)}px,0) scale(${s.toFixed(3)})`;
        } else {
          w.style.transform = `translate3d(0,${((1 - e) * 30).toFixed(1)}px,0)`;
        }
        w.style.opacity = e.toFixed(3);
        w.style.filter = p < 1 ? `blur(${((1 - e) * 9).toFixed(1)}px)` : "none";
        if (chapter) w.style.letterSpacing = `${((1 - e) * 0.35).toFixed(3)}em`;
      }
      // post: grain at 12 fps steps, letterbox, chapter numeral drift
      const gi = Math.floor(t * 12);
      grain.style.transform = `translate(${((gi * 37) % 64) - 32}px,${((gi * 53) % 64) - 32}px)`;
      if (lbT) { const h = (smooth((t - T * 0.6) / 0.9) * 118).toFixed(1); lbT.style.height = h + "px"; lbB.style.height = h + "px"; }
      if (chapNum) { chapNum.style.opacity = (smooth((t - T) / 1.2) * 1).toFixed(3); chapNum.style.translate = `${(-30 * u).toFixed(1)}px 0`; }

      // transition
      if (!ghost) { tx.style.transform = ""; tx.style.filter = ""; tx.style.clipPath = ""; tx.style.opacity = ""; return; }
      const tt = T > 0 ? clamp(t / T, 0, 1) : 1;
      const done = tt >= 1;
      ghost.style.display = done || tr.type === "cut" || tr.type === "none" ? "none" : "";
      tx.style.transform = ""; tx.style.filter = ""; tx.style.clipPath = ""; tx.style.opacity = "";
      ghost.style.transform = ""; ghost.style.filter = ""; ghost.style.opacity = ""; ghost.style.clipPath = "";
      fxl.style.opacity = "0";
      if (flyer) flyer.style.display = done ? "none" : "";
      if (wbar) wbar.style.opacity = "0";
      if (done) { setMB(0, 0); setRGB(0); if (tr.type === "cut" && t < 0.35) tx.style.transform = `scale(${(1.035 - 0.035 * easeOutExpo(t / 0.35)).toFixed(4)})`; return; }
      const e = easeInOutCubic(tt);
      if (tr.type === "whip") {
        const v = Math.sin(Math.PI * tt);
        if (tr.vertical) {
          ghost.style.transform = `translate3d(0,${(dir * -1200 * e).toFixed(1)}px,0)`;
          tx.style.transform = `translate3d(0,${(dir * 1200 * (1 - e)).toFixed(1)}px,0)`;
          setMB(0, 70 * v);
        } else {
          ghost.style.transform = `translate3d(${(-dir * 2150 * e).toFixed(1)}px,0,0)`;
          tx.style.transform = `translate3d(${(dir * 2150 * (1 - e)).toFixed(1)}px,0,0)`;
          setMB(90 * v, 0);
        }
        ghost.style.filter = "url(#cineMB)"; tx.style.filter = "url(#cineMB)";
      } else if (tr.type === "zoom") {
        ghost.style.transform = `scale(${(1 + 2.4 * e * e).toFixed(4)})`;
        ghost.style.opacity = (1 - smooth((tt - 0.35) / 0.55)).toFixed(3);
        ghost.style.filter = `blur(${(e * 16).toFixed(1)}px)`;
        tx.style.transform = `scale(${(0.8 + 0.2 * easeOutExpo(tt)).toFixed(4)})`;
        tx.style.filter = `blur(${((1 - e) * 14).toFixed(1)}px)`;
      } else if (tr.type === "mask") {
        ghost.style.transform = `scale(${(1 + 0.06 * e).toFixed(4)})`;
        ghost.style.filter = `brightness(${(1 - 0.45 * e).toFixed(3)})`;
        const m = easeInOutCubic(tt);
        if (tr.shape === "circle") tx.style.clipPath = `circle(${(m * 120).toFixed(2)}% at ${dir > 0 ? 62 : 38}% 50%)`;
        else if (tr.shape === "diagonal") {
          const a = m * 160;
          tx.style.clipPath = dir > 0 ? `polygon(0 0, ${a}% 0, ${a - 40}% 100%, 0 100%)` : `polygon(${100 - a}% 0, 100% 0, 100% 100%, ${140 - a}% 100%)`;
        } else {
          const h = (m * 100).toFixed(2);
          tx.style.clipPath = `inset(${((100 - h) / 2).toFixed(2)}% 0 ${((100 - h) / 2).toFixed(2)}% 0)`;
        }
        tx.style.transform = `scale(${(1.08 - 0.08 * easeOutExpo(tt)).toFixed(4)})`;
      } else if (tr.type === "leak" || tr.type === "burn") {
        const peak = tr.type === "burn" ? 0.45 : 0.5;
        const k = tt < peak ? smooth(tt / peak) : 1 - smooth((tt - peak) / (1 - peak));
        fxl.style.opacity = (k * (tr.type === "burn" ? 1 : 0.85)).toFixed(3);
        fxl.style.transform = `translateX(${((tt - 0.5) * dir * 260).toFixed(1)}px) scale(${(1 + tt * 0.4).toFixed(3)})`;
        ghost.style.filter = `brightness(${(1 + k * 1.6).toFixed(3)}) saturate(${(1 + k * 0.4).toFixed(3)})`;
        ghost.style.opacity = (1 - smooth((tt - peak + 0.12) / 0.25)).toFixed(3);
        tx.style.filter = `brightness(${(1 + (1 - smooth(tt)) * 1.2).toFixed(3)})`;
        ghost.style.transform = `scale(${(1 + 0.05 * tt).toFixed(4)})`;
      } else if (tr.type === "glitch") {
        const sl = Math.floor(tt * 9);
        const rr = rngFor(`${slide._seed}:gl:${sl}`);
        setRGB(18 * (1 - tt) + 6);
        ghost.style.filter = "url(#cineRGB)";
        const y0 = Math.floor(rr() * 80), y1 = y0 + 6 + Math.floor(rr() * 18);
        ghost.style.transform = `translate3d(${((rr() - 0.5) * 60).toFixed(1)}px,0,0)`;
        ghost.style.clipPath = tt > 0.55 ? `inset(${y0}% 0 ${100 - y1}% 0)` : "";
        tx.style.opacity = tt > 0.45 ? "1" : "0";
        if (tt > 0.45) { tx.style.filter = "url(#cineRGB)"; }
      } else if (tr.type === "dim") {
        // the scene's light dims to black; the next scene rises out of that darkness
        ghost.style.filter = `brightness(${(1 - smooth(tt / 0.55)).toFixed(3)})`;
        ghost.style.opacity = tt < 0.55 ? "1" : "0";
        tx.style.filter = `brightness(${smooth((tt - 0.5) / 0.5).toFixed(3)})`;
      } else if (tr.type === "match") {
        ghost.style.opacity = (1 - smooth(tt)).toFixed(3);
        ghost.style.transform = `scale(${(1 + 0.03 * tt).toFixed(4)})`;
      } else if (tr.type === "flash") {
        // white flash: the old frame burns out, the cut happens under the peak
        const k = tt < 0.3 ? smooth(tt / 0.3) : 1 - smooth((tt - 0.3) / 0.7);
        fxl.style.opacity = k.toFixed(3); fxl.style.transform = "";
        ghost.style.display = tt < 0.3 ? "" : "none";
        ghost.style.filter = `brightness(${(1 + 2 * smooth(tt / 0.3)).toFixed(3)})`;
        tx.style.filter = `brightness(${(1 + 1.4 * (1 - smooth(tt))).toFixed(3)}) contrast(${(1 + 0.2 * (1 - tt)).toFixed(3)})`;
        tx.style.transform = `scale(${(1.05 - 0.05 * easeOutExpo(tt)).toFixed(4)})`;
      } else if (tr.type === "blur") {
        // cross-blur dissolve: both frames defocus through each other
        ghost.style.filter = `blur(${(e * 26).toFixed(1)}px)`;
        ghost.style.opacity = (1 - smooth((tt - 0.2) / 0.6)).toFixed(3);
        tx.style.filter = `blur(${((1 - e) * 26).toFixed(1)}px)`;
        tx.style.opacity = smooth(tt / 0.6).toFixed(3);
        tx.style.transform = `scale(${(1.04 - 0.04 * e).toFixed(4)})`;
      } else if (tr.type === "ink") {
        // organic ink / paint mask grows from a seeded point (deterministic wobbly edge)
        const m = easeInOutCubic(tt), R = m * 150;
        const pts = inkPts.map((k, i) => {
          const a = (i / inkPts.length) * Math.PI * 2;
          const w = k + 0.025 * Math.sin(a * 7 + tt * 5 + inkPh[3]);
          return `${(inkC[0] + Math.cos(a) * R * w * 0.62).toFixed(2)}% ${(inkC[1] + Math.sin(a) * R * w).toFixed(2)}%`;
        });
        tx.style.clipPath = `polygon(${pts.join(",")})`;
        ghost.style.filter = `brightness(${(1 - 0.5 * m).toFixed(3)})`;
        ghost.style.transform = `scale(${(1 + 0.05 * m).toFixed(4)})`;
      } else if (tr.type === "push") {
        // slide push: both frames travel together (reading direction), a slight dip in scale mid-move
        const dip = 1 - 0.05 * Math.sin(Math.PI * tt);
        ghost.style.transform = `translate3d(${(-dir * 1920 * e).toFixed(1)}px,0,0) scale(${dip.toFixed(4)})`;
        tx.style.transform = `translate3d(${(dir * 1920 * (1 - e)).toFixed(1)}px,0,0) scale(${dip.toFixed(4)})`;
      } else if (tr.type === "wipe") {
        // hard linear wipe with an accent edge bar
        const m = easeInOutCubic(tt) * 100;
        tx.style.clipPath = dir > 0 ? `inset(0 0 0 ${(100 - m).toFixed(2)}%)` : `inset(0 ${(100 - m).toFixed(2)}% 0 0)`;
        if (wbar) { wbar.style.opacity = (tt > 0.02 && tt < 0.98 ? 1 : 0).toString(); wbar.style.left = (dir > 0 ? 1920 * (1 - m / 100) - 13 : 1920 * (m / 100) - 13).toFixed(1) + "px"; }
      } else if (tr.type === "punch") {
        // zoom punch: hard cut, the new frame lands oversized and snaps to 1 with a jolt
        ghost.style.display = "none";
        const k = easeOutExpo(tt);
        const j = (1 - tt) * 14, f = Math.floor(t * 60);
        const jr = rngFor(`${slide._seed}:punch:${f}`);
        tx.style.transform = `translate3d(${((jr() - 0.5) * j).toFixed(1)}px,${((jr() - 0.5) * j).toFixed(1)}px,0) scale(${(1.16 - 0.16 * k).toFixed(4)})`;
      } else if (tr.type === "carry") {
        ghost.style.opacity = (1 - smooth(tt / 0.45)).toFixed(3);
        ghost.style.filter = `blur(${(smooth(tt / 0.5) * 10).toFixed(1)}px)`;
        tx.style.opacity = smooth((tt - 0.15) / 0.5).toFixed(3);
        if (flyer && fly) {
          const m = easeInOutCubic(tt);
          const x = fly.x0 + (fly.x1 - fly.x0) * m, y = fly.y0 + (fly.y1 - fly.y0) * m - Math.sin(Math.PI * m) * 40;
          const s = 1 + (fly.s1 - 1) * m;
          flyer.style.transform = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0) scale(${s.toFixed(4)})`;
          if (m > 0.5) flyer.style.color = fly.c1;
        }
      }
    });

    C.history.push({ type: tr.type, move: cam.move, tpl: tname });
    if (C.history.length > 40) C.history.shift();
    C.prevSlide = slide;
    C.ghostNode = null;
    return { transition: tr.type, transitionDur: T, camera: cam.move, act: ACT_CAM[act] ? ACT_CAM[act].name : "handheld", words: words.length };
  };

  /* reset the edit memory (new project / reel start) */
  C.reset = function () { C.prevSlide = null; C.ghostNode = null; C.history = []; C.dir = 1; C.lastImg = ""; };
})();
