/* Khordegir Studio — Red Eagle Mascot Layered SVG Rig & Deterministic Acting Engine (Puppet Schema v2).
   Matches the reference sheet (red plumage, black chest/legs, yellow hooked beak & talons,
   three-stripe wing motif, large white eyes with black pupils, thick clean black outlines, flat 2D).
   100% deterministic & frame-exact: every pose is evaluated purely from time t (no Math.random, no rAF state).
   Phase 1: 18-part tree, mass-spring-damper physics (stiffness/damping/mass), palette lock, 10 presets,
            per-sentence overrides, keyframed tone curves.
   Phase 2: 15 emotions + intensity + script tags + auto-emotion, 9 gestures + timing offsets,
            gaze smooth pursuit + saccades + emotion-modulated blink rate,
            secondary motion (feather jiggle, crest overlap, wing follow-through, volume-preserving squash). */
(function () {
  "use strict";

  const SVG_NS = "http://www.w3.org/2000/svg";
  const TOKENS = window.StageMotionTokens || {};
  const PAL = TOKENS.MASCOT_PALETTE || {
    redPrimary: "#EB1818",
    redHighlight: "#F72A2A",
    redShadow: "#A30E12",
    chestBlack: "#141418",
    chestHighlight: "#26262E",
    beakGold: "#F5A614",
    beakHighlight: "#F9BD32",
    beakShadow: "#C97808",
    mouthInterior: "#5A1014",
    tonguePink: "#E06C65",
    teethWhite: "#FFFFFF",
    scleraWhite: "#FFFFFF",
    pupilBlack: "#09090B",
    outline: "#09090B",
    sparkGold: "#F7AE1B",
    sweatWhite: "#F8FAFC",
  };
  const PUPPET_PARTS = TOKENS.PUPPET_PARTS || {};
  const VISEMES = TOKENS.VISEMES || {
    closed:  { jawOpen: 0.00, upperLift: 0.00, widthScale: 1.00, teeth: 0.00, tongue: 0.00, lipTuck: 0.00 },
    rest:    { jawOpen: 0.03, upperLift: 0.00, widthScale: 1.00, teeth: 0.00, tongue: 0.00, lipTuck: 0.00 },
    small:   { jawOpen: 0.24, upperLift: 0.08, widthScale: 0.96, teeth: 0.08, tongue: 0.20, lipTuck: 0.00 },
    open:    { jawOpen: 0.56, upperLift: 0.20, widthScale: 1.02, teeth: 0.14, tongue: 0.68, lipTuck: 0.00 },
    wide:    { jawOpen: 0.88, upperLift: 0.34, widthScale: 1.12, teeth: 0.20, tongue: 0.95, lipTuck: 0.00 },
    round_o: { jawOpen: 0.52, upperLift: 0.16, widthScale: 0.72, teeth: 0.00, tongue: 0.45, lipTuck: 0.00 },
    e_teeth: { jawOpen: 0.28, upperLift: 0.14, widthScale: 1.16, teeth: 0.96, tongue: 0.10, lipTuck: 0.00 },
    f_v:     { jawOpen: 0.14, upperLift: 0.05, widthScale: 1.02, teeth: 0.65, tongue: 0.00, lipTuck: 0.85 },
  };
  const EXPRESSIONS = TOKENS.EXPRESSIONS || {
    neutral: { browLRot: 12, browRRot: -12, browLY: 0, browRY: 0, eyeScaleX: 1, eyeScaleY: 1, upperLid: 0.04, lowerLid: 0.02, smugArc: 0, beakSmile: 0, headTilt: 0, headPitch: 0, crestTilt: 0, wingPose: "crossed", accent: "none", blinkMult: 1.0 },
  };
  const GESTURES = TOKENS.GESTURES || {
    point: { defaultDur: 1.15, pose: "point" },
    shrug: { defaultDur: 1.10, pose: "shrug" },
    facepalm: { defaultDur: 1.35, pose: "facepalm" },
    "wing-cross": { defaultDur: 1.20, pose: "crossed" },
    "thumbs-up": { defaultDur: 1.15, pose: "thumbs-up" },
    clap: { defaultDur: 1.25, pose: "clap" },
    salute: { defaultDur: 1.20, pose: "salute" },
    "chin-scratch": { defaultDur: 1.30, pose: "thinking" },
    "double-take": { defaultDur: 0.95, pose: "double-take" },
  };
  const ACTING = TOKENS.ACTING || {
    blinkDuration: 0.15,
    doubleBlinkGap: 0.17,
    minBlinkInterval: 2.3,
    maxBlinkInterval: 4.9,
    breathePeriod: 3.6,
    breatheAmpY: 4.5,
    breatheScale: 0.014,
    squashMax: 0.055,
    headBobMaxY: 8.5,
    headTiltMaxDeg: 5.5,
    gestureMinPhraseSec: 1.35,
    enterDur: 0.55,
    exitDur: 0.42,
    emphasisPeakThreshold: 0.62,
  };
  const TONE_LIMITS = TOKENS.TONE_LIMITS || {
    mouthMin: 0.0,
    mouthMax: 1.0,
    browYMin: -18,
    browYMax: 12,
    browRotMin: -14,
    browRotMax: 14,
    headTiltMin: -13,
    headTiltMax: 13,
    headNodMin: -15,
    headNodMax: 15,
    chestBounceMin: -10,
    chestBounceMax: 10,
    chestSquashMax: 0.072,
    wingAngleMin: -25,
    wingAngleMax: 25,
    idleSwayDegMax: 2.8,
  };
  const resolveToneConfig = TOKENS.resolveToneConfig || ((raw) => Object.assign({
    preset: "lively", mouthGain: 1, browGain: 1, headGain: 1, chestGain: 1, wingGain: 1, blinkRate: 1, idleSway: 1, springFreq: 14,
  }, (raw && typeof raw === "object") ? raw : {}));
  const CHARACTERS = TOKENS.CHARACTERS || {};
  const OUTFITS = TOKENS.OUTFITS || {};
  const SKINS = TOKENS.SKINS || {};
  const ACCESSORIES = TOKENS.ACCESSORIES || {};
  const LIGHTING_PRESETS = TOKENS.LIGHTING_PRESETS || {
    studio:        { intensity: 0,    rimColor: "#FFFFFF", tintColor: "transparent", tintAlpha: 0,    rimAlpha: 0 },
    "rim-light":   { intensity: 0.85, rimColor: "#F5B700", tintColor: "#0EA5E9",     tintAlpha: 0.06, rimAlpha: 0.75 },
    warm:          { intensity: 0.75, rimColor: "#FBBF24", tintColor: "#F59E0B",     tintAlpha: 0.14, rimAlpha: 0.45 },
    cool:          { intensity: 0.75, rimColor: "#38BDF8", tintColor: "#0EA5E9",     tintAlpha: 0.14, rimAlpha: 0.48 },
    "dramatic-noir":{ intensity: 0.9, rimColor: "#E2E8F0", tintColor: "#09090B",     tintAlpha: 0.24, rimAlpha: 0.70 },
    "sunset-gold": { intensity: 0.80, rimColor: "#FB923C", tintColor: "#F97316",     tintAlpha: 0.16, rimAlpha: 0.62 },
  };

  /* ------------------------------------------------ Phase 6 Item 22: Plugin API Registries */
  const CUSTOM_EMOTIONS = Object.create(null);
  const CUSTOM_GESTURES = Object.create(null);

  function sanitizePluginName(name) {
    return String(name || "").trim().toLowerCase().replace(/[^a-z0-9_\-]/g, "");
  }

  function registerEmotion(name, spec = {}) {
    const key = sanitizePluginName(name);
    if (!key) throw new Error("Emotion plugin name must be a non-empty alphanumeric/dash string");
    if (!spec || typeof spec !== "object") throw new Error("Emotion plugin spec must be an object");
    const base = EXPRESSIONS.neutral || {};
    const entry = {
      label: String(spec.label || key),
      labelEn: String(spec.labelEn || key),
      browLRot: clamp(Number(spec.browLRot ?? base.browLRot ?? 0), -32, 32),
      browRRot: clamp(Number(spec.browRRot ?? base.browRRot ?? 0), -32, 32),
      browLY: clamp(Number(spec.browLY ?? 0), -24, 16),
      browRY: clamp(Number(spec.browRY ?? 0), -24, 16),
      eyeScaleX: clamp(Number(spec.eyeScaleX ?? 1.0), 0.7, 1.3),
      eyeScaleY: clamp(Number(spec.eyeScaleY ?? 1.0), 0.65, 1.35),
      upperLid: clamp(Number(spec.upperLid ?? 0.05), 0, 0.9),
      lowerLid: clamp(Number(spec.lowerLid ?? 0.02), 0, 0.6),
      smugArc: clamp(Number(spec.smugArc ?? 0), 0, 1),
      beakSmile: clamp(Number(spec.beakSmile ?? 0), -1, 1),
      headTilt: clamp(Number(spec.headTilt ?? 0), -18, 18),
      headPitch: clamp(Number(spec.headPitch ?? 0), -14, 14),
      crestTilt: clamp(Number(spec.crestTilt ?? 0), -18, 18),
      wingPose: String(spec.wingPose || "crossed"),
      accent: String(spec.accent || "none"),
      blinkMult: clamp(Number(spec.blinkMult ?? 1.0), 0.35, 2.2),
      isPlugin: true,
    };
    CUSTOM_EMOTIONS[key] = entry;
    return entry;
  }

  function unregisterEmotion(name) {
    const key = sanitizePluginName(name);
    if (!key || !Object.prototype.hasOwnProperty.call(CUSTOM_EMOTIONS, key)) return false;
    delete CUSTOM_EMOTIONS[key];
    return true;
  }

  function registerGesture(name, specOrFn) {
    const key = sanitizePluginName(name);
    if (!key) throw new Error("Gesture plugin name must be a non-empty alphanumeric/dash string");
    if (typeof specOrFn === "function") {
      const entry = {
        label: key,
        labelEn: key,
        defaultDur: 1.1,
        pose: "custom",
        evaluate: specOrFn,
        isPlugin: true,
      };
      CUSTOM_GESTURES[key] = entry;
      return entry;
    }
    if (!specOrFn || typeof specOrFn !== "object") {
      throw new Error("Gesture plugin must be a spec object or deterministic evaluate(ctx) function");
    }
    const entry = {
      label: String(specOrFn.label || key),
      labelEn: String(specOrFn.labelEn || key),
      defaultDur: clamp(Number(specOrFn.defaultDur ?? 1.1), 0.25, 4.0),
      pose: String(specOrFn.pose || "custom"),
      headTilt: clamp(Number(specOrFn.headTilt ?? 0), -24, 24),
      headNod: clamp(Number(specOrFn.headNod ?? 0), -20, 20),
      wingAngle: clamp(Number(specOrFn.wingAngle ?? 0), -35, 35),
      wingLRot: clamp(Number(specOrFn.wingLRot ?? 0), -45, 45),
      wingRRot: clamp(Number(specOrFn.wingRRot ?? 0), -45, 45),
      browLift: clamp(Number(specOrFn.browLift ?? 0), -18, 18),
      bodyBounce: clamp(Number(specOrFn.bodyBounce ?? 0), -16, 16),
      crestTilt: clamp(Number(specOrFn.crestTilt ?? 0), -20, 20),
      evaluate: typeof specOrFn.evaluate === "function" ? specOrFn.evaluate : null,
      isPlugin: true,
    };
    CUSTOM_GESTURES[key] = entry;
    return entry;
  }

  function unregisterGesture(name) {
    const key = sanitizePluginName(name);
    if (!key || !Object.prototype.hasOwnProperty.call(CUSTOM_GESTURES, key)) return false;
    delete CUSTOM_GESTURES[key];
    return true;
  }

  function getEmotionSpec(name, puppet = null) {
    const key = sanitizePluginName(name);
    if (!key) return null;
    if (puppet && puppet.plugins && puppet.plugins.emotions && puppet.plugins.emotions[key]) {
      return puppet.plugins.emotions[key];
    }
    if (Object.prototype.hasOwnProperty.call(CUSTOM_EMOTIONS, key)) return CUSTOM_EMOTIONS[key];
    if (Object.prototype.hasOwnProperty.call(EXPRESSIONS, key)) return EXPRESSIONS[key];
    return null;
  }

  function getGestureSpec(name, puppet = null) {
    const key = sanitizePluginName(name);
    if (!key) return null;
    if (puppet && puppet.plugins && puppet.plugins.gestures && puppet.plugins.gestures[key]) {
      return puppet.plugins.gestures[key];
    }
    if (Object.prototype.hasOwnProperty.call(CUSTOM_GESTURES, key)) return CUSTOM_GESTURES[key];
    if (Object.prototype.hasOwnProperty.call(GESTURES, key)) return GESTURES[key];
    return null;
  }

  function listEmotions(puppet = null) {
    const set = new Set(Object.keys(EXPRESSIONS));
    Object.keys(CUSTOM_EMOTIONS).forEach((k) => set.add(k));
    if (puppet && puppet.plugins && puppet.plugins.emotions) {
      Object.keys(puppet.plugins.emotions).forEach((k) => set.add(k));
    }
    return Array.from(set).sort();
  }

  function listGestures(puppet = null) {
    const set = new Set(Object.keys(GESTURES));
    Object.keys(CUSTOM_GESTURES).forEach((k) => set.add(k));
    if (puppet && puppet.plugins && puppet.plugins.gestures) {
      Object.keys(puppet.plugins.gestures).forEach((k) => set.add(k));
    }
    return Array.from(set).sort();
  }

  const resolvePuppetConfig = TOKENS.resolvePuppetConfig || ((raw, leg) => ({
    version: 2,
    character: "red_eagle",
    outfit: "default",
    skin: "classic",
    preset: "lively",
    paletteLock: true,
    palette: Object.assign({}, PAL),
    tone: resolveToneConfig(leg),
    spring: { stiffness: 196, damping: 28, mass: 1.0 },
    limits: Object.assign({}, TONE_LIMITS),
    parts: {},
    secondary: { featherJiggle: 0.55, crestOverlap: 0.65, wingFollowThrough: 0.60, squashPreserveVolume: true },
    emotion: null,
    emotionIntensity: 1.0,
    autoEmotion: false,
    keyframes: [],
    sentences: [],
    gestures: [],
    gaze: { target: "auto", smoothPursuit: 10, saccadeScale: 1.0, timeline: [] },
    accessories: [],
    accessoryTimeline: [],
  }));
  const parseScriptTags = TOKENS.parseScriptTags || ((txt) => ({ cleanText: String(txt || ""), emotions: [], gestures: [], gaze: [], accessories: [] }));

  /* ------------------------------------------------ Deterministic PRNG (no Math.random) */
  function hashStr(str) {
    let h = 2166136261 >>> 0;
    const s = String(str || "mascot");
    for (let i = 0; i < s.length; i += 1) {
      h ^= s.charCodeAt(i);
      h = Math.imul(h, 16777619) >>> 0;
    }
    return h >>> 0;
  }

  function makeRng(seedKey) {
    let a = hashStr(seedKey);
    return function () {
      a |= 0;
      a = (a + 0x6D2B79F5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function clamp(v, lo, hi) { return Math.max(lo, Math.min(hi, v)); }
  function lerp(a, b, u) { return a + (b - a) * u; }
  function smoothstep(u) {
    const x = clamp(u, 0, 1);
    return x * x * (3 - 2 * x);
  }
  function smootherstep(u) {
    const x = clamp(u, 0, 1);
    return x * x * x * (10 - x * (15 - 6 * x));
  }

  function svgNode(tag, attrs = {}, parent = null) {
    const el = document.createElementNS(SVG_NS, tag);
    for (const k in attrs) {
      if (attrs[k] != null) el.setAttribute(k, String(attrs[k]));
    }
    if (attrs["stroke-width"] != null) {
      el.setAttribute("data-base-sw", String(attrs["stroke-width"]));
    }
    if (parent) parent.appendChild(el);
    return el;
  }

  function walkTree(node, fn) {
    if (!node) return;
    fn(node);
    const kids = node.children || [];
    for (let i = 0; i < kids.length; i += 1) {
      walkTree(kids[i], fn);
    }
  }

  /* ------------------------------------------------ Analytical 2nd-Order Mass-Spring-Damper */
  function computeDampingRatio(springCfg) {
    const k = clamp(Number(springCfg && springCfg.stiffness) || 196, 20, 900);
    const c = clamp(Number(springCfg && springCfg.damping) || 28, 2, 120);
    const m = clamp(Number(springCfg && springCfg.mass) || 1.0, 0.2, 5.0);
    return c / (2 * Math.sqrt(k * m));
  }

  function stepCriticalSpring(st, target, omega, dt) {
    const w = Math.max(2, Number(omega) || 14);
    const h = Math.max(1e-4, Math.min(0.1, Number(dt) || (1 / 30)));
    const delta = st.x - target;
    const temp = st.v + w * delta;
    const exp = Math.exp(-w * h);
    st.x = target + (delta + temp * h) * exp;
    st.v = (st.v - temp * w * h) * exp;
    return st.x;
  }

  /* Exact closed-form solver for m*x'' + c*x' + k*(x - target) = 0
     Handles underdamped (zeta < 1), critically damped (zeta == 1), and overdamped (zeta > 1). */
  function stepMassSpring(st, target, springCfg, dt, freqScale = 1.0) {
    const m = clamp(Number(springCfg && springCfg.mass) || 1.0, 0.2, 5.0);
    const k = clamp(Number(springCfg && springCfg.stiffness) || 196, 20, 900) * (freqScale * freqScale);
    const c = clamp(Number(springCfg && springCfg.damping) || 28, 2, 120) * freqScale;
    const h = Math.max(1e-4, Math.min(0.1, Number(dt) || (1 / 30)));

    const w0 = Math.sqrt(k / m);
    const zeta = c / (2 * Math.sqrt(k * m));
    const x0 = st.x - target;
    const v0 = st.v;

    if (Math.abs(zeta - 1.0) <= 1e-3) {
      // Critically damped
      const exp = Math.exp(-w0 * h);
      const A = x0;
      const B = v0 + w0 * x0;
      st.x = target + (A + B * h) * exp;
      st.v = (B - w0 * (A + B * h)) * exp;
    } else if (zeta < 1.0) {
      // Underdamped (lively bounce / overshoot)
      const wd = w0 * Math.sqrt(1 - zeta * zeta);
      const exp = Math.exp(-zeta * w0 * h);
      const cosT = Math.cos(wd * h);
      const sinT = Math.sin(wd * h);
      const A = x0;
      const B = (v0 + zeta * w0 * x0) / wd;
      st.x = target + exp * (A * cosT + B * sinT);
      st.v = exp * ((-zeta * w0 * A + wd * B) * cosT + (-zeta * w0 * B - wd * A) * sinT);
    } else {
      // Overdamped (heavy / slow settle)
      const s = Math.sqrt(zeta * zeta - 1);
      const r1 = -w0 * (zeta - s);
      const r2 = -w0 * (zeta + s);
      const denom = r1 - r2;
      const c1 = (v0 - r2 * x0) / denom;
      const c2 = (r1 * x0 - v0) / denom;
      const e1 = Math.exp(r1 * h);
      const e2 = Math.exp(r2 * h);
      st.x = target + c1 * e1 + c2 * e2;
      st.v = c1 * r1 * e1 + c2 * r2 * e2;
    }
    return st.x;
  }

  /* ------------------------------------------------ Fallback speech synthesis from `say` text */
  function buildTextVisemeTrack(sayText, fps = 30, duration = 6, seed = "say") {
    const parsed = parseScriptTags(sayText, duration);
    const txt = String(parsed.cleanText || "").trim();
    const totalFrames = Math.max(1, Math.round(duration * fps));
    const rng = makeRng(`${seed}:${txt.slice(0, 64)}`);
    const frames = [];
    const peaks = [];
    const phrases = [];

    if (!txt) {
      for (let i = 0; i < totalFrames; i += 1) {
        frames.push({ t: +(i / fps).toFixed(4), viseme: "rest", energy: 0, openness: 0, width: 1, stress: 0, is_speech: false });
      }
      return { version: 1, fps, duration, source: "silence", frames, peaks, phrases };
    }

    const words = txt.split(/\s+/).filter(Boolean);
    const estSpeechDur = clamp(words.length / 2.25 + 0.5, 1.2, Math.max(1.2, duration - 0.6));
    const startOffset = 0.25;
    const endSpeech = Math.min(duration - 0.25, startOffset + estSpeechDur);
    if (endSpeech - startOffset >= ACTING.gestureMinPhraseSec) {
      phrases.push({ start: +startOffset.toFixed(3), end: +endSpeech.toFixed(3) });
    }

    // Persian + English digraph-aware phoneme -> viseme tokenizer with coarticulation
    const tokens = [];
    const normTxt = txt.replace(/\s+/g, " ");
    for (let idx = 0; idx < normTxt.length; idx += 1) {
      const ch = normTxt[idx];
      const next = normTxt[idx + 1] || "";
      const pair = (ch + next).toLowerCase();
      if (ch === " " || /[،.؛!؟,;:?]/.test(ch)) {
        tokens.push({ vis: "closed", pause: true, dur: /[،.؛!؟.!?:;]/.test(ch) ? 2 : 1 });
        continue;
      }
      // Digraphs first (Persian & English)
      if (pair === "او" || pair === "oo" || pair === "ou" || pair === "ow" || pair === "oe") {
        tokens.push({ vis: "round_o", pause: false, dur: 2 });
        idx += 1;
        continue;
      }
      if (pair === "ای" || pair === "ee" || pair === "ea" || pair === "ie" || pair === "ey") {
        tokens.push({ vis: "e_teeth", pause: false, dur: 2 });
        idx += 1;
        continue;
      }
      if (pair === "ph" || pair === "th") {
        tokens.push({ vis: "f_v", pause: false, dur: 1 });
        idx += 1;
        continue;
      }
      if (pair === "sh" || pair === "ch") {
        tokens.push({ vis: "round_o", pause: false, dur: 1 });
        idx += 1;
        continue;
      }
      // Single letters (Persian + English)
      if (/[بپمbpm]/i.test(ch)) {
        tokens.push({ vis: "closed", pause: false, dur: 1 });
      } else if (/[فfv]/i.test(ch)) {
        tokens.push({ vis: "f_v", pause: false, dur: 1 });
      } else if (/[آ]/i.test(ch)) {
        tokens.push({ vis: "wide", pause: false, dur: 2 });
      } else if (/[اa]/i.test(ch)) {
        tokens.push({ vis: rng() < 0.42 ? "wide" : "open", pause: false, dur: 2 });
      } else if (/[وuoōw]/i.test(ch)) {
        tokens.push({ vis: "round_o", pause: false, dur: 2 });
      } else if (/[یieé]/i.test(ch)) {
        tokens.push({ vis: "e_teeth", pause: false, dur: 2 });
      } else if (/[سشزژصضجچsz]/i.test(ch)) {
        tokens.push({ vis: "e_teeth", pause: false, dur: 1 });
      } else if (/[هعخحغقکگh]/i.test(ch)) {
        tokens.push({ vis: "open", pause: false, dur: 1 });
      } else {
        tokens.push({ vis: rng() < 0.35 ? "open" : "small", pause: false, dur: 1 });
      }
    }
    if (!tokens.length) tokens.push({ vis: "open", pause: false, dur: 1 });

    // Build weighted timeline cursor across tokens
    const cumDur = [];
    let totalWeight = 0;
    for (let k = 0; k < tokens.length; k += 1) {
      totalWeight += tokens[k].dur;
      cumDur.push(totalWeight);
    }
    const tokenAtU = (uVal) => {
      const target = clamp(uVal, 0, 0.9999) * totalWeight;
      let lo = 0;
      let hi = cumDur.length - 1;
      while (lo < hi) {
        const mid = (lo + hi) >> 1;
        if (cumDur[mid] <= target) lo = mid + 1;
        else hi = mid;
      }
      return lo;
    };

    const activeSpan = Math.max(0.6, endSpeech - startOffset);
    const wordStep = activeSpan / Math.max(1, words.length);
    words.forEach((w, wi) => {
      if (/[!*؟]/.test(w) || (wi % 4 === 1 && w.length >= 4)) {
        peaks.push({ t: +(startOffset + (wi + 0.35) * wordStep).toFixed(3), strength: +(0.68 + rng() * 0.28).toFixed(3) });
      }
    });

    for (let i = 0; i < totalFrames; i += 1) {
      const t = i / fps;
      if (t < startOffset || t > endSpeech) {
        frames.push({ t: +t.toFixed(4), viseme: "rest", energy: 0.02, openness: 0, width: 1, stress: 0, is_speech: false });
        continue;
      }
      const u = (t - startOffset) / activeSpan;
      const tokIdx = tokenAtU(u);
      const tok = tokens[tokIdx];
      const nextTok = tokens[Math.min(tokens.length - 1, tokIdx + 1)];

      const inPause = Boolean(tok.pause);
      const isBilabial = tok.vis === "closed";
      const syllableEnv = inPause
        ? 0.06
        : isBilabial
          ? 0.26
          : 0.48 + 0.42 * Math.abs(Math.sin(u * words.length * Math.PI * 1.45));
      let stress = 0;
      for (const pk of peaks) {
        const dt = Math.abs(t - pk.t);
        if (dt < 0.18) stress = Math.max(stress, pk.strength * (1 - dt / 0.18));
      }
      const energy = clamp(syllableEnv + (inPause ? 0 : stress * 0.28), 0, 1);

      const vis = inPause ? "closed" : tok.vis;
      const spec = VISEMES[vis] || VISEMES.small;
      // Anticipatory width coarticulation: softly pre-shape width toward upcoming round_o / e_teeth vowel
      const nextSpec = nextTok ? (VISEMES[nextTok.vis] || spec) : spec;
      const coartWidth = (!inPause && (nextTok.vis === "round_o" || nextTok.vis === "e_teeth") && vis !== nextTok.vis)
        ? lerp(spec.widthScale, nextSpec.widthScale, 0.28)
        : spec.widthScale;

      frames.push({
        t: +t.toFixed(4),
        viseme: vis,
        energy: +energy.toFixed(3),
        openness: +spec.jawOpen.toFixed(3),
        width: +coartWidth.toFixed(3),
        stress: +stress.toFixed(3),
        is_speech: !inPause,
      });
    }

    return { version: 1, fps, duration, source: "say-fallback", frames, peaks, phrases };
  }

  /* ------------------------------------------------ Keyframes & Per-Sentence Overrides (Phase 1 Item 4) */
  function evaluateKeyframeChannel(keyframes, channel, t, baseVal) {
    if (!Array.isArray(keyframes) || !keyframes.length) return baseVal;
    const pts = [];
    for (let i = 0; i < keyframes.length; i += 1) {
      if (keyframes[i].gain === channel) pts.push(keyframes[i]);
    }
    if (!pts.length) return baseVal;
    if (t <= pts[0].t) return pts[0].value;
    if (t >= pts[pts.length - 1].t) return pts[pts.length - 1].value;
    for (let i = 0; i < pts.length - 1; i += 1) {
      const a = pts[i];
      const b = pts[i + 1];
      if (t >= a.t && t <= b.t) {
        const span = Math.max(1e-5, b.t - a.t);
        const rawU = (t - a.t) / span;
        const ease = b.ease || a.ease || "smooth";
        if (ease === "step") return a.value;
        const u = ease === "linear" ? rawU : smoothstep(rawU);
        return lerp(a.value, b.value, u);
      }
    }
    return baseVal;
  }

  function evaluateToneAt(puppet, t) {
    let effTone = Object.assign({}, puppet.tone);
    let effSpring = Object.assign({}, puppet.spring);
    let effIntensity = puppet.emotionIntensity ?? 1.0;
    let sentenceMatch = null;

    // 1. Active per-sentence override (start <= t <= end)
    const sentences = puppet.sentences || [];
    for (let i = 0; i < sentences.length; i += 1) {
      const sent = sentences[i];
      if (t >= sent.start && t <= sent.end) {
        sentenceMatch = sent;
        if (sent.preset || sent.tone) {
          const sentTone = resolveToneConfig(Object.assign(
            {},
            effTone,
            sent.preset ? { preset: sent.preset } : {},
            (sent.tone && typeof sent.tone === "object") ? sent.tone : {},
          ));
          effTone = sentTone;
        }
        if (sent.spring && typeof sent.spring === "object") {
          effSpring = Object.assign({}, effSpring, sent.spring);
        }
        if (sent.emotionIntensity != null && Number.isFinite(Number(sent.emotionIntensity))) {
          effIntensity = clamp(Number(sent.emotionIntensity), 0, 1.5);
        }
        break;
      }
    }

    // 2. Keyframed curves override individual gains cleanly over time
    const kfs = puppet.keyframes || [];
    if (kfs.length) {
      const gainKeys = ["mouthGain", "browGain", "headGain", "chestGain", "wingGain", "blinkRate", "idleSway"];
      for (let i = 0; i < gainKeys.length; i += 1) {
        const gk = gainKeys[i];
        const v = evaluateKeyframeChannel(kfs, gk, t, effTone[gk]);
        effTone[gk] = clamp(v, gk === "blinkRate" ? 0.3 : 0, 2.0);
      }
      effIntensity = clamp(evaluateKeyframeChannel(kfs, "emotionIntensity", t, effIntensity), 0, 1.5);
      effSpring.stiffness = clamp(evaluateKeyframeChannel(kfs, "stiffness", t, effSpring.stiffness), 40, 600);
      effSpring.damping = clamp(evaluateKeyframeChannel(kfs, "damping", t, effSpring.damping), 4, 65);
    }

    return { tone: effTone, spring: effSpring, emotionIntensity: effIntensity, sentence: sentenceMatch };
  }

  /* ------------------------------------------------ Emotion Engine (Phase 2 Item 5 + Phase 6 Plugin API) */
  function normalizeExpressionTimeline(slide, puppet, scriptParsed) {
    const baseRaw = String((puppet && puppet.emotion) || slide.expression || "neutral").toLowerCase();
    const baseExpr = getEmotionSpec(baseRaw, puppet) ? baseRaw : "neutral";
    const baseIntensity = clamp(Number((puppet && puppet.emotionIntensity) ?? 1.0), 0, 1.5);
    const rawList = Array.isArray(slide.expression_timeline)
      ? slide.expression_timeline
      : Array.isArray(slide.expressions)
        ? slide.expressions
        : [];

    const cues = [{ t: 0, expression: baseExpr, blend: 0.35, intensity: baseIntensity }];

    rawList.forEach((item) => {
      if (!item || typeof item !== "object") return;
      const tVal = Number(item.t ?? item.at ?? item.time ?? 0);
      const expr = String(item.expression || item.preset || "neutral").toLowerCase();
      if (!Number.isFinite(tVal) || !getEmotionSpec(expr, puppet)) return;
      cues.push({
        t: Math.max(0, tVal),
        expression: expr,
        blend: clamp(Number(item.blend ?? 0.35), 0.05, 1.5),
        intensity: clamp(Number(item.intensity ?? baseIntensity), 0, 1.5),
      });
    });

    // Merge script tag emotions ([smug], [angry:1.3], ...)
    if (scriptParsed && Array.isArray(scriptParsed.emotions)) {
      scriptParsed.emotions.forEach((em) => {
        if (getEmotionSpec(em.expression, puppet)) {
          cues.push({
            t: Math.max(0, Number(em.t) || 0),
            expression: em.expression,
            blend: clamp(Number(em.blend ?? 0.32), 0.05, 1.5),
            intensity: clamp(Number(em.intensity ?? baseIntensity), 0, 1.5),
          });
        }
      });
    }

    // Merge per-sentence emotion overrides
    if (puppet && Array.isArray(puppet.sentences)) {
      puppet.sentences.forEach((sent) => {
        const em = String(sent.emotion || "").toLowerCase();
        if (getEmotionSpec(em, puppet)) {
          cues.push({
            t: Math.max(0, Number(sent.start) || 0),
            expression: em,
            blend: 0.28,
            intensity: clamp(Number(sent.emotionIntensity ?? baseIntensity), 0, 1.5),
          });
        }
      });
    }

    cues.sort((a, b) => a.t - b.t);
    return cues;
  }

  function inferAutoEmotion(pro) {
    if (!pro || !pro.is_speaking) return null;
    const loud = clamp(Number(pro.loudness || 0), 0, 1);
    const pitch = clamp(Number(pro.pitch_norm || 0), -1, 1);
    const emph = clamp(Number(pro.emphasis || 0), 0, 1);
    if (loud > 0.62 && pitch > 0.35) return { name: emph > 0.65 ? "surprised" : "happy", weight: clamp(loud * 0.65, 0, 0.72) };
    if (loud > 0.60 && pitch < -0.22) return { name: "angry", weight: clamp(loud * 0.68, 0, 0.75) };
    if (loud < 0.28 && pitch < -0.25) return { name: "sad", weight: 0.48 };
    if (pitch > 0.45) return { name: "happy", weight: 0.45 };
    return null;
  }

  function evaluateExpressionAt(cues, t, globalIntensity = 1.0, autoPro = null, puppet = null) {
    const neu = EXPRESSIONS.neutral;
    if (!cues || !cues.length) return Object.assign({}, neu, { name: "neutral", accentStrength: 1, blinkMult: 1.0 });

    let cur = cues[0];
    let prev = cues[0];
    for (let i = 0; i < cues.length; i += 1) {
      if (cues[i].t <= t) {
        prev = cur;
        cur = cues[i];
      } else {
        break;
      }
    }
    const targetSpec = getEmotionSpec(cur.expression, puppet) || neu;
    const prevSpec = getEmotionSpec(prev.expression, puppet) || neu;
    const blendDur = cur.blend || 0.35;
    const dt = t - cur.t;
    const u = cur === prev ? 1 : smootherstep(dt / Math.max(0.05, blendDur));

    const prevInt = clamp(Number(prev.intensity ?? 1.0), 0, 1.5);
    const curInt = clamp(Number(cur.intensity ?? 1.0), 0, 1.5);
    const effInt = clamp(lerp(prevInt, curInt, u) * (globalIntensity != null ? globalIntensity : 1.0), 0, 1.5);

    const out = {
      name: cur.expression,
      wingPose: targetSpec.wingPose || "crossed",
      accent: targetSpec.accent || "none",
      accentStrength: clamp(u * Math.min(1.2, effInt), 0, 1),
      blinkMult: lerp(prevSpec.blinkMult || 1.0, targetSpec.blinkMult || 1.0, u),
      intensity: effInt,
    };

    const numFields = [
      "browLRot", "browRRot", "browLY", "browRY",
      "eyeScaleX", "eyeScaleY", "upperLid", "lowerLid",
      "smugArc", "beakSmile", "headTilt", "headPitch", "crestTilt",
    ];
    for (let i = 0; i < numFields.length; i += 1) {
      const k = numFields[i];
      const blended = lerp(prevSpec[k] ?? neu[k] ?? 0, targetSpec[k] ?? neu[k] ?? 0, u);
      const neuVal = neu[k] ?? 0;
      out[k] = neuVal + (blended - neuVal) * effInt;
    }

    // Optional Auto-Emotion from voice prosody
    if (autoPro) {
      const auto = inferAutoEmotion(autoPro);
      const aSpec = auto ? getEmotionSpec(auto.name, puppet) : null;
      if (auto && aSpec) {
        const w = auto.weight;
        for (let i = 0; i < numFields.length; i += 1) {
          const k = numFields[i];
          out[k] = lerp(out[k], aSpec[k] ?? neu[k] ?? 0, w);
        }
        out.blinkMult = lerp(out.blinkMult, aSpec.blinkMult || 1.0, w);
        if (out.name === "neutral" && w >= 0.42) {
          out.name = auto.name;
          out.accent = aSpec.accent || out.accent;
        }
      }
    }
    return out;
  }

  /* ------------------------------------------------ Gesture Library (Phase 2 Item 6 + Phase 6 Plugin API) */
  function buildGestureTimeline(puppet, scriptParsed, peaks) {
    const list = [];
    const pushG = (item) => {
      if (!item) return;
      const gName = String(item.gesture || item.name || item.type || "").toLowerCase();
      const gSpec = getGestureSpec(gName, puppet);
      if (!gSpec) return;
      const offset = clamp(Number(item.offset || 0), -1.0, 1.0);
      const tVal = Math.max(0, (Number(item.t) || 0) + offset);
      list.push({
        t: tVal,
        gesture: gName,
        duration: clamp(Number(item.duration || gSpec.defaultDur || 1.1), 0.25, 4.0),
        intensity: clamp(Number(item.intensity ?? 1.0), 0.1, 1.5),
      });
    };

    if (puppet && Array.isArray(puppet.gestures)) {
      puppet.gestures.forEach(pushG);
    }
    if (scriptParsed && Array.isArray(scriptParsed.gestures)) {
      scriptParsed.gestures.forEach(pushG);
    }
    if (puppet && Array.isArray(puppet.sentences)) {
      puppet.sentences.forEach((sent) => {
        if (sent.gesture && GESTURES[String(sent.gesture).toLowerCase()]) {
          pushG({
            t: Number(sent.start) || 0,
            gesture: sent.gesture,
            duration: Math.min(2.2, Math.max(0.7, (Number(sent.end) - Number(sent.start)) * 0.65)),
            offset: sent.gestureOffset || 0,
          });
        }
      });
    }
    // Optional automatic subtle shrug/point on very strong emphasis peaks if puppet.autoGesture === true
    if (puppet && puppet.autoGesture && Array.isArray(peaks)) {
      peaks.forEach((pk, idx) => {
        if ((pk.strength || 0) >= 0.85) {
          const near = list.some((g) => Math.abs(g.t - pk.t) < 1.2);
          if (!near) pushG({ t: pk.t, gesture: idx % 2 === 0 ? "point" : "shrug", duration: 0.95, intensity: 0.85 });
        }
      });
    }

    list.sort((a, b) => a.t - b.t);
    return list;
  }

  function evaluateGestureAt(gestureCues, t) {
    let active = null;
    for (let i = 0; i < gestureCues.length; i += 1) {
      const g = gestureCues[i];
      if (t >= g.t && t <= g.t + g.duration) {
        active = g;
      }
    }
    if (!active) {
      return { name: null, progress: 0, weight: 0, intensity: 0 };
    }
    const p = clamp((t - active.t) / Math.max(0.05, active.duration), 0, 1);
    // Smooth anticipation (0..0.18), hold/action (0.18..0.78), recovery (0.78..1.0)
    let w;
    if (p < 0.18) w = smootherstep(p / 0.18);
    else if (p > 0.78) w = 1 - smootherstep((p - 0.78) / 0.22);
    else w = 1;
    return {
      name: active.gesture,
      progress: p,
      weight: w * active.intensity,
      intensity: active.intensity,
    };
  }

  /* ------------------------------------------------ Blink & Gaze Systems (Phase 2 Item 7) */
  function buildBlinkSchedule(seed, duration, peaks, phrases, pauses, blinkRate = 1.0, exprCues = null) {
    const baseRate = clamp(Number(blinkRate) || 1.0, 0.3, 2.0);
    // Modulate blink rate by primary emotion's blinkMult (e.g. scared blinks faster, shocked/bored slower)
    let emoMult = 1.0;
    if (Array.isArray(exprCues) && exprCues.length) {
      let sum = 0;
      for (let i = 0; i < exprCues.length; i += 1) {
        const sp = EXPRESSIONS[exprCues[i].expression];
        sum += (sp && sp.blinkMult) ? sp.blinkMult : 1.0;
      }
      emoMult = sum / exprCues.length;
    }
    const rate = clamp(baseRate * emoMult, 0.25, 2.6);
    const rng = makeRng(`${seed}:blinks`);
    const blinks = [];
    const minInterval = ACTING.minBlinkInterval / rate;
    const maxInterval = ACTING.maxBlinkInterval / rate;
    let cursor = 0.65 + rng() * 1.1;
    const maxT = Math.max(duration + 8, 30);

    const addIfSpaced = (tVal, dur, meta = {}) => {
      if (!Number.isFinite(tVal) || tVal < 0.08) return;
      const near = blinks.some((b) => Math.abs(b.t - tVal) < 0.48);
      if (!near) blinks.push(Object.assign({ t: tVal, dur }, meta));
    };

    (phrases || []).forEach((ph) => {
      if (ph && Number.isFinite(ph.end) && rng() < clamp(0.72 * rate, 0.2, 0.96)) {
        addIfSpaced(ph.end + 0.03 + rng() * 0.06, ACTING.blinkDuration * 0.95, { isPhraseEnd: true });
      }
    });

    (pauses || []).forEach((ps) => {
      if (ps && Number.isFinite(ps.start) && Number.isFinite(ps.end)) {
        const span = ps.end - ps.start;
        if (span >= 0.24 && rng() < clamp(0.68 * rate, 0.2, 0.95)) {
          const offset = Math.min(0.22, span * (0.28 + rng() * 0.32));
          addIfSpaced(ps.start + offset, ACTING.blinkDuration, { isPause: true });
        }
      }
    });

    (peaks || []).forEach((pk) => {
      if ((pk.strength || 0) >= ACTING.emphasisPeakThreshold) {
        addIfSpaced(pk.t + 0.02, ACTING.blinkDuration * 0.9, { isEmphasis: true });
      }
    });

    while (cursor < maxT) {
      const near = blinks.some((b) => Math.abs(b.t - cursor) < 0.65);
      if (!near) {
        blinks.push({ t: cursor, dur: ACTING.blinkDuration });
        if (rng() < 0.22) {
          blinks.push({ t: cursor + ACTING.doubleBlinkGap, dur: ACTING.blinkDuration * 0.9 });
          cursor += 0.35;
        }
      }
      cursor += lerp(minInterval, maxInterval, rng());
    }
    blinks.sort((a, b) => a.t - b.t);
    return blinks;
  }

  function evaluateBlinkAt(blinks, t) {
    let close = 0;
    for (let i = 0; i < blinks.length; i += 1) {
      const b = blinks[i];
      const dt = t - b.t;
      if (dt >= 0 && dt <= b.dur) {
        const p = dt / b.dur;
        const val = p < 0.38 ? smoothstep(p / 0.38) : 1 - smoothstep((p - 0.38) / 0.62);
        close = Math.max(close, val);
      }
    }
    return close;
  }

  function buildSaccadeSchedule(seed, duration) {
    const rng = makeRng(`${seed}:saccades`);
    const shifts = [{ t: 0, dx: 0, dy: 0 }];
    let cursor = 0.45 + rng() * 0.9;
    const maxT = Math.max(duration + 8, 30);
    while (cursor < maxT) {
      const angle = rng() * Math.PI * 2;
      const mag = 1.5 + rng() * 4.2;
      shifts.push({
        t: cursor,
        dx: Math.cos(angle) * mag,
        dy: Math.sin(angle) * (mag * 0.65),
      });
      cursor += 0.8 + rng() * 1.65;
    }
    return shifts;
  }

  function resolveLookAtOffset(lookAt, exprName, side) {
    const flipSign = side === "left" ? -1 : 1;
    if (Array.isArray(lookAt) && lookAt.length >= 2) {
      return { x: flipSign * clamp(Number(lookAt[0]) || 0, -1, 1) * 11, y: clamp(Number(lookAt[1]) || 0, -1, 1) * 8 };
    }
    if (lookAt && typeof lookAt === "object" && lookAt.x != null && lookAt.y != null) {
      return { x: flipSign * clamp(Number(lookAt.x) || 0, -1, 1) * 11, y: clamp(Number(lookAt.y) || 0, -1, 1) * 8 };
    }
    const key = String(lookAt || "auto").toLowerCase();
    if (key === "left") return { x: flipSign * -10, y: 0 };
    if (key === "right") return { x: flipSign * 10, y: 0 };
    if (key === "up") return { x: 0, y: -8 };
    if (key === "down") return { x: 0, y: 7 };
    if (key === "slide") return { x: flipSign * (side === "left" ? 9 : -9), y: -1 };
    if (key === "other") return { x: flipSign * (side === "left" ? 11 : -11), y: 0.5 };
    if (key === "camera" || key === "center") return { x: 0, y: 0 };
    if (exprName === "thinking" || exprName === "confused") return { x: -7, y: -7 };
    if (exprName === "embarrassed" || exprName === "scared") return { x: 8, y: 2 };
    if (exprName === "sad" || exprName === "bored") return { x: 0, y: 5 };
    return { x: flipSign * (side === "left" ? 3 : -3), y: 0 };
  }

  function buildGazeTimeline(cfg, puppet, scriptParsed) {
    const base = (puppet && puppet.gaze && puppet.gaze.target && puppet.gaze.target !== "auto")
      ? puppet.gaze.target
      : (cfg.look_at || "auto");
    const cues = [{ t: 0, target: base }];
    if (puppet && puppet.gaze && Array.isArray(puppet.gaze.timeline)) {
      puppet.gaze.timeline.forEach((g) => {
        if (g && typeof g === "object" && g.target != null) {
          cues.push({ t: Math.max(0, Number(g.t) || 0), target: g.target });
        }
      });
    }
    if (scriptParsed && Array.isArray(scriptParsed.gaze)) {
      scriptParsed.gaze.forEach((g) => cues.push({ t: Math.max(0, Number(g.t) || 0), target: g.target }));
    }
    if (puppet && Array.isArray(puppet.sentences)) {
      puppet.sentences.forEach((sent) => {
        if (sent.look_at != null) {
          cues.push({ t: Math.max(0, Number(sent.start) || 0), target: sent.look_at });
        }
      });
    }
    cues.sort((a, b) => a.t - b.t);
    return cues;
  }

  function evaluateGazeTargetAt(gazeCues, t) {
    if (!gazeCues || !gazeCues.length) return "auto";
    let cur = gazeCues[0].target;
    for (let i = 0; i < gazeCues.length; i += 1) {
      if (gazeCues[i].t <= t) cur = gazeCues[i].target;
      else break;
    }
    return cur;
  }

  /* ------------------------------------------------ Phase 4 Item 13: Timed Accessory Swaps */
  function evaluateAccessoriesAt(puppet, scriptParsed, t) {
    const active = new Set(Array.isArray(puppet && puppet.accessories) ? puppet.accessories : []);
    const cues = [];
    if (puppet && Array.isArray(puppet.accessoryTimeline)) {
      puppet.accessoryTimeline.forEach((c) => { if (c && typeof c === "object") cues.push(c); });
    }
    if (scriptParsed && Array.isArray(scriptParsed.accessories)) {
      scriptParsed.accessories.forEach((c) => { if (c && typeof c === "object") cues.push(c); });
    }
    cues.sort((a, b) => (Number(a.t) || 0) - (Number(b.t) || 0));
    for (let i = 0; i < cues.length; i += 1) {
      const c = cues[i];
      if ((Number(c.t) || 0) > t) break;
      if (c.outfit && OUTFITS[c.outfit]) {
        active.clear();
        OUTFITS[c.outfit].accessories.forEach((a) => active.add(a));
      }
      if (Array.isArray(c.accessories)) {
        active.clear();
        c.accessories.forEach((a) => active.add(a));
      }
      if (Array.isArray(c.add)) c.add.forEach((a) => active.add(a));
      if (Array.isArray(c.remove)) c.remove.forEach((a) => active.delete(a));
    }
    return Array.from(active).sort();
  }

  /* ------------------------------------------------ Phase 4 Item 12: Dialogue Turn-Taking & Listener Reactions */
  function buildDialogueVisemeTrack(dialogue, speakerId, fps = 30, duration = 6, seed = "dlg") {
    const turns = (dialogue && Array.isArray(dialogue.turns)) ? dialogue.turns : [];
    const totalFrames = Math.max(1, Math.round(duration * fps));
    const frames = new Array(totalFrames);
    for (let i = 0; i < totalFrames; i += 1) {
      frames[i] = { t: +(i / fps).toFixed(4), viseme: "rest", energy: 0, openness: 0, width: 1, stress: 0, is_speech: false };
    }
    const peaks = [];
    const phrases = [];

    turns.forEach((turn, idx) => {
      if (turn.speaker !== speakerId) return;
      const tStart = Math.max(0, Number(turn.start) || 0);
      const tEnd = Math.min(duration, Math.max(tStart + 0.15, Number(turn.end) || (tStart + 2.5)));
      const tDur = tEnd - tStart;
      const sub = buildTextVisemeTrack(turn.say || "سلام", fps, tDur, `${seed}:turn:${idx}`);
      const startFrame = Math.floor(tStart * fps);
      for (let j = 0; j < sub.frames.length; j += 1) {
        const dstIdx = startFrame + j;
        if (dstIdx >= 0 && dstIdx < totalFrames) {
          const sf = sub.frames[j];
          frames[dstIdx] = Object.assign({}, sf, { t: +(dstIdx / fps).toFixed(4) });
        }
      }
      (sub.peaks || []).forEach((pk) => peaks.push({ t: +(tStart + pk.t).toFixed(3), strength: pk.strength }));
      (sub.phrases || []).forEach((ph) => phrases.push({ start: +(tStart + ph.start).toFixed(3), end: +(tStart + ph.end).toFixed(3) }));
    });

    return { version: 1, fps, duration, source: "dialogue-turns", frames, peaks, phrases };
  }

  function evaluateDialogueAt(dialogue, speakerId, t) {
    if (!dialogue || !Array.isArray(dialogue.turns) || !dialogue.turns.length || !speakerId) {
      return { active: false, isSpeakingTurn: true, isListening: false, reaction: null, nodY: 0, tilt: 0, browOffset: 0, exprName: null, exprWeight: 0 };
    }
    let curTurn = null;
    for (let i = 0; i < dialogue.turns.length; i += 1) {
      const tr = dialogue.turns[i];
      if (t >= tr.start && t <= tr.end) {
        curTurn = tr;
        break;
      }
    }
    if (!curTurn) {
      return { active: true, isSpeakingTurn: false, isListening: true, reaction: "listening", nodY: 0, tilt: 0, browOffset: 0, exprName: null, exprWeight: 0 };
    }
    if (curTurn.speaker === speakerId) {
      return {
        active: true,
        isSpeakingTurn: true,
        isListening: false,
        reaction: null,
        nodY: 0,
        tilt: 0,
        browOffset: 0,
        exprName: curTurn.expression || null,
        exprWeight: 1.0,
      };
    }

    // Character is actively listening to the other speaker — compute deterministic sympathetic reaction
    if (dialogue.listenerReactions === false) {
      return { active: true, isSpeakingTurn: false, isListening: true, reaction: "listening", nodY: 0, tilt: 0, browOffset: 0, exprName: null, exprWeight: 0 };
    }
    const react = String(curTurn.listenerReaction || curTurn.listener_reaction || "nodding").toLowerCase();
    const dt = Math.max(0, t - curTurn.start);
    const nodWave = Math.max(0, Math.sin(dt * 3.8));
    let nodY = 0;
    let tilt = 0;
    let browOffset = 0;
    let exprName = null;
    let exprWeight = 0.42;

    if (react === "nodding") {
      nodY = nodWave * 5.8;
      browOffset = -2.2 * nodWave;
      exprName = "happy";
      exprWeight = 0.30;
    } else if (react === "interested") {
      nodY = nodWave * 3.8;
      tilt = 4.2;
      browOffset = -4.5;
      exprName = "happy";
      exprWeight = 0.36;
    } else if (react === "skeptical") {
      tilt = -5.5;
      browOffset = 3.2;
      exprName = "sarcastic";
      exprWeight = 0.55;
    } else if (react === "surprised") {
      browOffset = -8.0;
      tilt = -3.0;
      exprName = "surprised";
      exprWeight = 0.55;
    } else if (react === "laughing") {
      nodY = Math.sin(dt * 8.5) * 4.2;
      browOffset = -4.0;
      exprName = "happy";
      exprWeight = 0.72;
    } else if (react === "thoughtful") {
      tilt = -4.8;
      nodY = nodWave * 2.5;
      exprName = "thinking";
      exprWeight = 0.52;
    } else {
      nodY = nodWave * 2.2;
      exprWeight = 0;
    }

    return {
      active: true,
      isSpeakingTurn: false,
      isListening: true,
      reaction: react,
      nodY,
      tilt,
      browOffset,
      exprName,
      exprWeight,
    };
  }

  /* ------------------------------------------------ Track & Prosody Samplers */
  function sampleTrackAt(track, t) {
    const frames = (track && track.frames) || [];
    if (!frames.length) {
      return { viseme: "rest", energy: 0, jawOpen: 0.03, upperLift: 0, widthScale: 1, teeth: 0, tongue: 0, lipTuck: 0, stress: 0, is_speech: false };
    }
    const fps = Number(track.fps) || 30;
    const idxF = clamp(t * fps, 0, frames.length - 1);
    const i0 = Math.floor(idxF);
    const i1 = Math.min(frames.length - 1, i0 + 1);
    const frac = idxF - i0;
    const f0 = frames[i0];
    const f1 = frames[i1];
    const v0 = VISEMES[f0.viseme] || VISEMES.rest;
    const v1 = VISEMES[f1.viseme] || VISEMES.rest;
    const u = smoothstep(frac);

    const e = lerp(Number(f0.energy || 0), Number(f1.energy || 0), u);
    const st = lerp(Number(f0.stress || 0), Number(f1.stress || 0), u);
    const open0 = f0.openness != null ? Number(f0.openness) : v0.jawOpen;
    const open1 = f1.openness != null ? Number(f1.openness) : v1.jawOpen;
    const width0 = f0.width != null ? Number(f0.width) : v0.widthScale;
    const width1 = f1.width != null ? Number(f1.width) : v1.widthScale;
    const teeth0 = f0.teeth != null ? Number(f0.teeth) : v0.teeth;
    const teeth1 = f1.teeth != null ? Number(f1.teeth) : v1.teeth;
    const tongue0 = f0.tongue != null ? Number(f0.tongue) : v0.tongue;
    const tongue1 = f1.tongue != null ? Number(f1.tongue) : v1.tongue;
    const tuck0 = f0.lip_tuck != null ? Number(f0.lip_tuck) : v0.lipTuck;
    const tuck1 = f1.lip_tuck != null ? Number(f1.lip_tuck) : v1.lipTuck;
    const silenceGate = e < 0.035 && !f0.is_speech && !f1.is_speech ? 0 : 1;

    return {
      viseme: frac < 0.5 ? f0.viseme : f1.viseme,
      phoneme: frac < 0.5 ? (f0.phoneme || null) : (f1.phoneme || null),
      energy: e,
      jawOpen: lerp(open0, open1, u) * silenceGate,
      upperLift: lerp(v0.upperLift, v1.upperLift, u) * silenceGate,
      widthScale: lerp(width0, width1, u),
      teeth: lerp(teeth0, teeth1, u),
      tongue: lerp(tongue0, tongue1, u) * silenceGate,
      lipTuck: lerp(tuck0, tuck1, u),
      stress: st,
      is_speech: Boolean(f0.is_speech || f1.is_speech),
    };
  }

  function createSpringBank() {
    return {
      mouthOpen: { x: 0, v: 0 },
      mouthWidth: { x: 1, v: 0 },
      upperLift: { x: 0, v: 0 },
      lipTuck: { x: 0, v: 0 },
      browY: { x: 0, v: 0 },
      browRot: { x: 0, v: 0 },
      headTilt: { x: 0, v: 0 },
      headNodY: { x: 0, v: 0 },
      chestBounceY: { x: 0, v: 0 },
      chestSquash: { x: 0, v: 0 },
      wingEnergy: { x: 0, v: 0 },
      idleWeight: { x: 1, v: 0 },
      // Phase 2 Gaze smooth pursuit & Secondary motion channels
      gazeX: { x: 0, v: 0 },
      gazeY: { x: 0, v: 0 },
      crestOverlap: { x: 0, v: 0 },
      featherJiggle: { x: 0, v: 0 },
      wingFollow: { x: 0, v: 0 },
    };
  }

  function synthesizeProsodyFromVisemes(visTrack, seed = "prosody") {
    const frames = (visTrack && Array.isArray(visTrack.frames)) ? visTrack.frames : [];
    const fps = Number((visTrack && visTrack.fps) || 30);
    const duration = Number((visTrack && visTrack.duration) || (frames.length / fps) || 6);
    const rng = makeRng(`${seed}:syn-prosody`);
    const outFrames = [];
    const pauses = [];
    let pauseStart = null;

    for (let i = 0; i < frames.length; i += 1) {
      const f = frames[i];
      const t = Number(f.t ?? (i / fps));
      const loud = clamp(Number(f.energy || 0), 0, 1);
      const speaking = Boolean(f.is_speech && loud >= 0.045);
      const stress = clamp(Number(f.stress || 0), 0, 1);
      const pNorm = speaking ? clamp(Math.sin(t * 2.8 + rng() * 0.02) * 0.35 + stress * 0.55 - 0.12, -1, 1) : 0;
      const prevP = i > 0 ? outFrames[i - 1].pitch_norm : 0;
      const pDelta = speaking ? clamp((pNorm - prevP) * 3.0, -1, 1) : 0;
      const rms = loud * 0.32;
      const db = rms > 1e-5 ? clamp(20 * Math.log10(rms), -80, 0) : -80;

      if (!speaking && pauseStart === null) pauseStart = t;
      else if (speaking && pauseStart !== null) {
        if (t - pauseStart >= 0.14) pauses.push({ start: +pauseStart.toFixed(3), end: +t.toFixed(3) });
        pauseStart = null;
      }

      outFrames.push({
        t: +t.toFixed(4),
        rms: +rms.toFixed(5),
        db: +db.toFixed(2),
        loudness: +loud.toFixed(4),
        f0_hz: speaking ? +(165 * Math.pow(2, (pNorm * 6) / 12)).toFixed(2) : 0,
        pitch_norm: +pNorm.toFixed(4),
        pitch_delta: +pDelta.toFixed(4),
        pitch_conf: speaking ? 0.8 : 0,
        is_speaking: speaking,
        is_pause: !speaking,
        emphasis: +stress.toFixed(4),
      });
    }
    if (pauseStart !== null && duration - pauseStart >= 0.14) {
      pauses.push({ start: +pauseStart.toFixed(3), end: +duration.toFixed(3) });
    }
    const peaks = ((visTrack && visTrack.peaks) || []).map((pk) => ({
      t: Number(pk.t || 0),
      strength: Number(pk.strength || 0.7),
      pitch_norm: 0.35,
    }));
    const phrases = ((visTrack && visTrack.phrases) || []).map((ph) => ({
      start: Number(ph.start || 0),
      end: Number(ph.end || 0),
      duration: +(Number(ph.end || 0) - Number(ph.start || 0)).toFixed(3),
      has_emphasis: peaks.some((pk) => pk.t >= ph.start && pk.t <= ph.end),
    }));
    return {
      version: 1,
      fps,
      duration,
      median_f0_hz: 165,
      p95_rms: 0.32,
      peaks,
      phrases,
      pauses,
      frames: outFrames,
    };
  }

  function sampleProsodyAt(prosodyTrack, t) {
    const frames = (prosodyTrack && Array.isArray(prosodyTrack.frames)) ? prosodyTrack.frames : [];
    if (!frames.length) {
      return { rms: 0, db: -80, loudness: 0, f0_hz: 0, pitch_norm: 0, pitch_delta: 0, is_speaking: false, is_pause: true, emphasis: 0 };
    }
    const fps = Number(prosodyTrack.fps) || 30;
    const idxF = clamp(t * fps, 0, frames.length - 1);
    const i0 = Math.floor(idxF);
    const i1 = Math.min(frames.length - 1, i0 + 1);
    const u = smoothstep(idxF - i0);
    const a = frames[i0];
    const b = frames[i1];
    const speaking = Boolean(a.is_speaking || b.is_speaking);
    return {
      rms: lerp(Number(a.rms || 0), Number(b.rms || 0), u),
      db: lerp(Number(a.db ?? -80), Number(b.db ?? -80), u),
      loudness: lerp(Number(a.loudness || 0), Number(b.loudness || 0), u),
      f0_hz: speaking ? lerp(Number(a.f0_hz || 0), Number(b.f0_hz || 0), u) : 0,
      pitch_norm: lerp(Number(a.pitch_norm || 0), Number(b.pitch_norm || 0), u),
      pitch_delta: lerp(Number(a.pitch_delta || 0), Number(b.pitch_delta || 0), u),
      is_speaking: speaking,
      is_pause: !speaking,
      emphasis: lerp(Number(a.emphasis || 0), Number(b.emphasis || 0), u),
    };
  }

  function computeToneTargets(lip, pro, tone, limits, inLongEmphasis, peakSign) {
    const lim = limits || TONE_LIMITS;
    const loudness = clamp(Number(pro.loudness ?? lip.energy ?? 0), 0, 1);
    const pitchNorm = clamp(Number(pro.pitch_norm || 0), -1, 1);
    const pitchDelta = clamp(Number(pro.pitch_delta || 0), -1, 1);
    const emphasis = clamp(Math.max(Number(pro.emphasis || 0), Number(lip.stress || 0)), 0, 1);
    const speaking = Boolean(pro.is_speaking || lip.is_speech) && loudness >= 0.035;

    const isBilabialClosed = lip.viseme === "closed" || lip.viseme === "rest";
    const mouthOpen = (speaking && !isBilabialClosed)
      ? clamp(
          lip.jawOpen * (0.56 + 0.44 * loudness) * (0.68 + 0.32 * tone.mouthGain) + loudness * 0.24 * tone.mouthGain,
          lim.mouthMin,
          lim.mouthMax,
        )
      : 0;
    const mouthWidth = speaking
      ? clamp(lip.viseme === "closed" ? 1.07 : Number(lip.widthScale ?? 1.0), 0.68, 1.24)
      : 1.0;
    const upperLift = (speaking && !isBilabialClosed)
      ? clamp(Number(lip.upperLift || 0), -0.15, 1.0)
      : (speaking && lip.viseme === "closed" ? -0.08 : 0);
    const lipTuck = speaking ? clamp(Number(lip.lipTuck || 0), 0, 1) : 0;

    const browY = clamp(
      (-pitchNorm * 13.5 - emphasis * 4.2) * tone.browGain,
      lim.browYMin,
      lim.browYMax,
    );
    const browRot = clamp(
      (-pitchNorm * 10.5 - emphasis * 2.5) * tone.browGain,
      lim.browRotMin,
      lim.browRotMax,
    );

    const headNodY = clamp(
      (emphasis * 11.0 - Math.max(0, pitchDelta) * 3.0) * tone.headGain,
      lim.headNodMin,
      lim.headNodMax,
    );
    const headTilt = clamp(
      (peakSign * emphasis * 8.0 + pitchNorm * 3.4) * tone.headGain,
      lim.headTiltMin,
      lim.headTiltMax,
    );

    const chestBounceY = clamp(
      (loudness * 6.0 + emphasis * 3.8) * tone.chestGain,
      lim.chestBounceMin,
      lim.chestBounceMax,
    );
    const chestSquash = clamp(
      (loudness * 0.040 + emphasis * 0.026) * tone.chestGain,
      0,
      lim.chestSquashMax,
    );

    const wingEnergy = (inLongEmphasis && speaking)
      ? clamp((0.45 + loudness * 0.55) * tone.wingGain, 0, 1.35)
      : 0;

    const idleWeight = speaking ? 0.22 : 1.0;

    return {
      mouthOpen,
      mouthWidth,
      upperLift,
      lipTuck,
      browY,
      browRot,
      headNodY,
      headTilt,
      chestBounceY,
      chestSquash,
      wingEnergy,
      idleWeight,
      loudness,
      pitchNorm,
      pitchDelta,
      emphasis,
      speaking,
    };
  }

  function stepSpringBank(bank, targets, springCfg, limits, dt, gazeTarget, secondaryCfg, smoothPursuit) {
    const lim = limits || TONE_LIMITS;
    const sec = secondaryCfg || { featherJiggle: 0.55, crestOverlap: 0.65, wingFollowThrough: 0.60 };
    const prevHeadV = bank.headTilt.v;
    const prevChestV = bank.chestBounceY.v;

    const mouthOpen = clamp(stepMassSpring(bank.mouthOpen, targets.mouthOpen, springCfg, dt, 1.48), lim.mouthMin, lim.mouthMax);
    const mouthWidth = clamp(stepCriticalSpring(bank.mouthWidth, targets.mouthWidth ?? 1.0, 22, dt), 0.68, 1.24);
    const upperLift = clamp(stepCriticalSpring(bank.upperLift, targets.upperLift ?? 0, 24, dt), -0.18, 1.0);
    const lipTuck = clamp(stepCriticalSpring(bank.lipTuck, targets.lipTuck ?? 0, 24, dt), 0, 1);
    const browY = clamp(stepMassSpring(bank.browY, targets.browY, springCfg, dt, 1.0), lim.browYMin, lim.browYMax);
    const browRot = clamp(stepMassSpring(bank.browRot, targets.browRot, springCfg, dt, 1.0), lim.browRotMin, lim.browRotMax);
    const headNodY = clamp(stepMassSpring(bank.headNodY, targets.headNodY, springCfg, dt, 0.90), lim.headNodMin, lim.headNodMax);
    const headTilt = clamp(stepMassSpring(bank.headTilt, targets.headTilt, springCfg, dt, 0.85), lim.headTiltMin, lim.headTiltMax);
    const chestBounceY = clamp(stepMassSpring(bank.chestBounceY, targets.chestBounceY, springCfg, dt, 0.95), lim.chestBounceMin, lim.chestBounceMax);
    const chestSquash = clamp(stepMassSpring(bank.chestSquash, targets.chestSquash, springCfg, dt, 1.05), 0, lim.chestSquashMax);
    const wingEnergy = clamp(stepMassSpring(bank.wingEnergy, targets.wingEnergy, springCfg, dt, 0.72), 0, 1.35);
    const idleWeight = clamp(stepMassSpring(bank.idleWeight, targets.idleWeight, springCfg, dt, 0.45), 0, 1);

    // Phase 2 Item 7: Gaze smooth pursuit spring
    const gOmega = clamp(Number(smoothPursuit) || 10, 2, 30);
    const gx = clamp(stepCriticalSpring(bank.gazeX, gazeTarget ? gazeTarget.x : 0, gOmega, dt), -13, 13);
    const gy = clamp(stepCriticalSpring(bank.gazeY, gazeTarget ? gazeTarget.y : 0, gOmega, dt), -10, 10);

    // Phase 2 Item 8: Secondary motion springs (crest overlap, feather jiggle, wing follow-through)
    const crestTarget = (headTilt * 0.75 + chestBounceY * 0.65) * clamp(sec.crestOverlap, 0, 2.0);
    const crestOverlap = clamp(
      stepMassSpring(bank.crestOverlap, crestTarget, { stiffness: 110, damping: 11, mass: 1.1 }, dt, 1.0),
      -14,
      14,
    );

    const headAcc = clamp(((bank.headTilt.v - prevHeadV) + (bank.chestBounceY.v - prevChestV)) * 0.045, -10, 10);
    const jiggleTarget = (headAcc + targets.emphasis * 3.5) * clamp(sec.featherJiggle, 0, 2.0);
    const featherJiggle = clamp(
      stepMassSpring(bank.featherJiggle, jiggleTarget, { stiffness: 280, damping: 12, mass: 0.75 }, dt, 1.0),
      -8,
      8,
    );

    const wingFollowTarget = (wingEnergy * 10 + chestBounceY * 0.55) * clamp(sec.wingFollowThrough, 0, 2.0);
    const wingFollow = clamp(
      stepMassSpring(bank.wingFollow, wingFollowTarget, { stiffness: 95, damping: 10.5, mass: 1.15 }, dt, 1.0),
      -18,
      18,
    );

    return {
      mouthOpen,
      mouthWidth,
      upperLift,
      lipTuck,
      browY,
      browRot,
      headNodY,
      headTilt,
      chestBounceY,
      chestSquash,
      wingEnergy,
      idleWeight,
      gazeX: gx,
      gazeY: gy,
      crestOverlap,
      featherJiggle,
      wingFollow,
    };
  }

  function bakeDeterministicSprings(track, prosody, puppet, exprCues, gazeCues, side, duration, fps, seed) {
    const totalFrames = Math.max(2, Math.ceil((duration + 0.5) * fps));
    const dt = 1 / fps;
    const bank = createSpringBank();
    const peaks = (prosody && Array.isArray(prosody.peaks) && prosody.peaks.length) ? prosody.peaks : (track.peaks || []);
    const phrases = (prosody && Array.isArray(prosody.phrases) && prosody.phrases.length) ? prosody.phrases : (track.phrases || []);
    const rng = makeRng(`${seed}:peak-dirs`);
    const peakSigns = peaks.map((_, idx) => ((idx % 2 === 0 ? 1 : -1) * (rng() < 0.78 ? 1 : -1)));

    // Start gaze smooth-pursuit spring already aimed at t=0 look_at target so frame 0 is dead-on
    const initExpr = evaluateExpressionAt(exprCues, 0, puppet.emotionIntensity ?? 1.0, null);
    const initGaze = resolveLookAtOffset(evaluateGazeTargetAt(gazeCues, 0), initExpr.name, side);
    bank.gazeX.x = initGaze.x;
    bank.gazeY.x = initGaze.y;

    const baked = new Array(totalFrames);
    for (let i = 0; i < totalFrames; i += 1) {
      const t = i * dt;
      const lip = sampleTrackAt(track, t);
      const pro = sampleProsodyAt(prosody, t);
      const dyn = evaluateToneAt(puppet, t);

      let inLongEmphasis = false;
      for (let p = 0; p < phrases.length; p += 1) {
        const ph = phrases[p];
        const phDur = ph.end - ph.start;
        if (t >= ph.start && t <= ph.end && phDur >= Math.min(ACTING.gestureMinPhraseSec, 1.15) && (ph.has_emphasis !== false || pro.loudness > 0.30)) {
          inLongEmphasis = true;
          break;
        }
      }

      let peakSign = 1;
      for (let p = 0; p < peaks.length; p += 1) {
        if (Math.abs(t - peaks[p].t) <= 0.35) {
          peakSign = peakSigns[p] || 1;
          break;
        }
      }

      const expr = evaluateExpressionAt(exprCues, t, dyn.emotionIntensity, puppet.autoEmotion ? pro : null);
      const gazeName = evaluateGazeTargetAt(gazeCues, t);
      const gazeTarget = resolveLookAtOffset(gazeName, expr.name, side);

      const targets = computeToneTargets(lip, pro, dyn.tone, puppet.limits, inLongEmphasis, peakSign);
      const sp = stepSpringBank(
        bank,
        targets,
        dyn.spring,
        puppet.limits,
        dt,
        gazeTarget,
        puppet.secondary,
        puppet.gaze ? puppet.gaze.smoothPursuit : 10,
      );
      baked[i] = sp;
    }
    return baked;
  }

  function sampleBakedSpring(baked, fps, t) {
    if (!baked || !baked.length) {
      return {
        mouthOpen: 0, mouthWidth: 1, upperLift: 0, lipTuck: 0,
        browY: 0, browRot: 0, headNodY: 0, headTilt: 0,
        chestBounceY: 0, chestSquash: 0, wingEnergy: 0, idleWeight: 1,
        gazeX: 0, gazeY: 0, crestOverlap: 0, featherJiggle: 0, wingFollow: 0,
      };
    }
    const idxF = clamp(t * fps, 0, baked.length - 1);
    const i0 = Math.floor(idxF);
    const i1 = Math.min(baked.length - 1, i0 + 1);
    const u = idxF - i0;
    const a = baked[i0];
    const b = baked[i1];
    return {
      mouthOpen: lerp(a.mouthOpen, b.mouthOpen, u),
      mouthWidth: lerp(a.mouthWidth ?? 1, b.mouthWidth ?? 1, u),
      upperLift: lerp(a.upperLift || 0, b.upperLift || 0, u),
      lipTuck: lerp(a.lipTuck || 0, b.lipTuck || 0, u),
      browY: lerp(a.browY, b.browY, u),
      browRot: lerp(a.browRot, b.browRot, u),
      headNodY: lerp(a.headNodY, b.headNodY, u),
      headTilt: lerp(a.headTilt, b.headTilt, u),
      chestBounceY: lerp(a.chestBounceY, b.chestBounceY, u),
      chestSquash: lerp(a.chestSquash, b.chestSquash, u),
      wingEnergy: lerp(a.wingEnergy, b.wingEnergy, u),
      idleWeight: lerp(a.idleWeight, b.idleWeight, u),
      gazeX: lerp(a.gazeX || 0, b.gazeX || 0, u),
      gazeY: lerp(a.gazeY || 0, b.gazeY || 0, u),
      crestOverlap: lerp(a.crestOverlap || 0, b.crestOverlap || 0, u),
      featherJiggle: lerp(a.featherJiggle || 0, b.featherJiggle || 0, u),
      wingFollow: lerp(a.wingFollow || 0, b.wingFollow || 0, u),
    };
  }

  /* ------------------------------------------------ Layered 18-Part SVG Rig Builder (Studio-Grade Red Eagle & Cast) */
  function buildEagleSVG(parent, opts = {}) {
    const uid = String(opts.uid || "0");
    const svg = svgNode("svg", {
      class: "mascot-svg",
      viewBox: "0 0 640 720",
      width: "100%",
      height: "100%",
      overflow: "visible",
    }, parent);

    const defs = svgNode("defs", {}, svg);

    // Universal studio shading gradients & filters (transparent overlays so Brand Palette Lock & all 5 characters/7 skins stay 100% true!)
    const dropFilter = svgNode("filter", { id: `mDropShadow_${uid}`, x: "-14%", y: "-10%", width: "128%", height: "124%" }, defs);
    svgNode("feDropShadow", { dx: "0", dy: "8", stdDeviation: "7", "flood-color": "#05070E", "flood-opacity": "0.34" }, dropFilter);

    const rimBlur = svgNode("filter", { id: `mRimBlur_${uid}`, x: "-20%", y: "-20%", width: "140%", height: "140%" }, defs);
    svgNode("feGaussianBlur", { stdDeviation: "4.5" }, rimBlur);

    const addLinearGrad = (id, x1, y1, x2, y2, stops) => {
      const g = svgNode("linearGradient", { id, x1, y1, x2, y2 }, defs);
      stops.forEach(([off, col, op]) => {
        svgNode("stop", { offset: off, "stop-color": col, "stop-opacity": op }, g);
      });
      return g;
    };
    const addRadialGrad = (id, cx, cy, r, stops) => {
      const g = svgNode("radialGradient", { id, cx, cy, r }, defs);
      stops.forEach(([off, col, op]) => {
        svgNode("stop", { offset: off, "stop-color": col, "stop-opacity": op }, g);
      });
      return g;
    };

    addRadialGrad(`mShadowGrad_${uid}`, "50%", "50%", "50%", [
      ["0%", "#02040A", "0.56"],
      ["58%", "#02040A", "0.28"],
      ["100%", "#02040A", "0"],
    ]);
    addLinearGrad(`mHeadShade_${uid}`, "18%", "6%", "86%", "94%", [
      ["0%", "#FFFFFF", "0.26"],
      ["30%", "#FFF5F5", "0.06"],
      ["66%", "#120610", "0.00"],
      ["100%", "#16030C", "0.30"],
    ]);
    addRadialGrad(`mFaceGlow_${uid}`, "50%", "36%", "46%", [
      ["0%", "#FFF5F0", "0.20"],
      ["52%", "#FFE4E6", "0.06"],
      ["100%", "#FFE4E6", "0"],
    ]);
    addLinearGrad(`mBodyShade_${uid}`, "16%", "8%", "88%", "92%", [
      ["0%", "#FFFFFF", "0.18"],
      ["38%", "#FFFFFF", "0.00"],
      ["72%", "#04060E", "0.10"],
      ["100%", "#020308", "0.38"],
    ]);
    addLinearGrad(`mWingShade_${uid}`, "12%", "8%", "88%", "92%", [
      ["0%", "#FFFFFF", "0.24"],
      ["42%", "#FFFFFF", "0.00"],
      ["100%", "#12040A", "0.28"],
    ]);
    addLinearGrad(`mBeakGloss_${uid}`, "24%", "4%", "76%", "96%", [
      ["0%", "#FFFDF5", "0.56"],
      ["34%", "#FFF8D6", "0.12"],
      ["68%", "#78350F", "0.00"],
      ["100%", "#4A1800", "0.28"],
    ]);
    addRadialGrad(`mMouthDepth_${uid}`, "50%", "32%", "64%", [
      ["0%", "#120206", "0.55"],
      ["56%", "#2A0610", "0.22"],
      ["100%", "#6E162B", "0.00"],
    ]);
    addLinearGrad(`mTongueGrad_${uid}`, "50%", "0%", "50%", "100%", [
      ["0%", "#FFD1DC", "0.34"],
      ["48%", "#FF8DA1", "0.00"],
      ["100%", "#5E0D22", "0.36"],
    ]);
    addLinearGrad(`mEyeScleraShade_${uid}`, "50%", "0%", "50%", "100%", [
      ["0%", "#0F172A", "0.18"],
      ["24%", "#94A3B8", "0.04"],
      ["46%", "#FFFFFF", "0.00"],
      ["82%", "#E2E8F0", "0.12"],
      ["100%", "#CBD5E1", "0.26"],
    ]);
    addRadialGrad(`mIrisGrad_${uid}`, "46%", "40%", "56%", [
      ["0%", "#FEF08A", "1"],
      ["34%", "#F59E0B", "1"],
      ["74%", "#B45309", "1"],
      ["100%", "#3B1506", "1"],
    ]);
    addRadialGrad(`mBlushGrad_${uid}`, "50%", "50%", "50%", [
      ["0%", "#FF9EB5", "0.68"],
      ["58%", "#FF708D", "0.26"],
      ["100%", "#FF708D", "0"],
    ]);
    addLinearGrad(`mLensSheen_${uid}`, "12%", "8%", "88%", "92%", [
      ["0%", "#FFFFFF", "0.42"],
      ["38%", "#FFFFFF", "0.08"],
      ["52%", "#FFFFFF", "0.00"],
      ["100%", "#38BDF8", "0.14"],
    ]);

    // Sleeker pear-rounded studio head with graceful twin curved cheek feather wisps
    const headSilhouetteD =
      "M 210,162 C 220,104 264,74 320,74 C 376,74 420,104 430,162 C 438,176 440,188 438,198 C 452,208 452,222 438,232 C 450,244 446,260 426,266 C 416,308 378,338 320,338 C 262,338 224,308 214,266 C 194,260 190,244 202,232 C 188,222 188,208 202,198 C 200,188 202,176 210,162 Z";

    const bodySilhouetteD =
      "M 212,336 C 190,400 194,498 238,538 C 274,562 366,562 402,538 C 446,498 450,400 428,336 Z";

    // Larger, warmer, slightly uplifted expressive studio almond-oval eyes
    const eyePathL = "M 216,186 C 216,148 242,135 272,137 C 297,139 310,159 310,185 C 310,213 292,229 262,227 C 234,225 216,211 216,186 Z";
    const eyePathR = "M 424,186 C 424,148 398,135 368,137 C 343,139 330,159 330,185 C 330,213 348,229 378,227 C 406,225 424,211 424,186 Z";

    const clipHead = svgNode("clipPath", { id: `mHeadClip_${uid}` }, defs);
    svgNode("path", { d: headSilhouetteD }, clipHead);

    const clipBody = svgNode("clipPath", { id: `mBodyClip_${uid}` }, defs);
    svgNode("path", { d: bodySilhouetteD }, clipBody);

    const clipEyeL = svgNode("clipPath", { id: `mEyeClipL_${uid}` }, defs);
    svgNode("path", { d: eyePathL }, clipEyeL);

    const clipEyeR = svgNode("clipPath", { id: `mEyeClipR_${uid}` }, defs);
    svgNode("path", { d: eyePathR }, clipEyeR);

    const clipMouth = svgNode("clipPath", { id: `mMouthClip_${uid}` }, defs);
    const mouthClipPath = svgNode("path", { d: "M 284,254 Q 320,246 356,254 C 354,274 342,290 320,292 C 298,290 286,274 284,254 Z" }, clipMouth);

    const rootG = svgNode("g", { class: "m-root", filter: `url(#mDropShadow_${uid})` }, svg);

    // Soft layered ground contact shadow
    const shadow = svgNode("ellipse", {
      cx: "320", cy: "676", rx: "162", ry: "22",
      fill: `url(#mShadowGrad_${uid})`,
    }, rootG);
    svgNode("ellipse", { cx: "252", cy: "666", rx: "48", ry: "8", fill: "rgba(2,4,10,0.34)" }, rootG);
    svgNode("ellipse", { cx: "388", cy: "666", rx: "48", ry: "8", fill: "rgba(2,4,10,0.34)" }, rootG);

    // 1. Sculpted Fanned Tail Feathers (behind legs & body)
    const tailG = svgNode("g", { class: "m-tail", "data-part": "tail" }, rootG);
    svgNode("path", {
      d: "M 244,486 C 204,504 176,528 164,552 C 180,554 196,552 208,546 C 194,564 186,580 184,592 C 208,582 232,566 254,548 Z",
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, tailG);
    svgNode("path", {
      d: "M 244,486 C 204,504 176,528 164,552 C 180,554 196,552 208,546 C 194,564 186,580 184,592 C 208,582 232,566 254,548 Z",
      fill: `url(#mWingShade_${uid})`,
    }, tailG);
    svgNode("path", {
      d: "M 234,516 Q 204,536 184,550",
      fill: "none", stroke: PAL.redShadow, "data-pal-stroke": "redShadow", "stroke-width": "4", "stroke-linecap": "round", opacity: "0.8",
    }, tailG);
    svgNode("path", {
      d: "M 396,486 C 436,504 464,528 476,552 C 460,554 444,552 432,546 C 446,564 454,580 456,592 C 432,582 408,566 386,548 Z",
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, tailG);
    svgNode("path", {
      d: "M 396,486 C 436,504 464,528 476,552 C 460,554 444,552 432,546 C 446,564 454,580 456,592 C 432,582 408,566 386,548 Z",
      fill: `url(#mWingShade_${uid})`,
    }, tailG);
    svgNode("path", {
      d: "M 406,516 Q 436,536 456,550",
      fill: "none", stroke: PAL.redShadow, "data-pal-stroke": "redShadow", "stroke-width": "4", "stroke-linecap": "round", opacity: "0.8",
    }, tailG);

    // 2. Sleek Swept Three-Feather Wing Mantle Crest (streamlined iconic motif) + Tortoise Shell
    const crestWingG = svgNode("g", { class: "m-crest-wing", "data-part": "crest" }, rootG);
    const eagleCrestPaths = svgNode("g", { class: "m-crest-eagle" }, crestWingG);
    const crestD =
      "M 404,358 C 444,334 484,296 510,262 C 504,292 492,316 476,334 C 498,324 514,318 526,316 C 510,346 490,366 468,380 C 488,376 502,376 512,378 C 488,408 450,428 402,430 Z";
    svgNode("path", {
      d: crestD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.8", "stroke-linejoin": "round",
    }, eagleCrestPaths);
    svgNode("path", { d: crestD, fill: `url(#mWingShade_${uid})` }, eagleCrestPaths);
    svgNode("path", {
      d: "M 426,364 C 454,342 478,318 494,294",
      fill: "none", stroke: PAL.redHighlight, "data-pal-stroke": "redHighlight", "stroke-width": "4.2", "stroke-linecap": "round", opacity: "0.78",
    }, eagleCrestPaths);
    svgNode("path", {
      d: "M 426,378 C 458,360 482,344 504,328 M 430,402 C 460,390 480,382 496,380",
      fill: "none", stroke: PAL.redShadow, "data-pal-stroke": "redShadow", "stroke-width": "4.5", "stroke-linecap": "round", opacity: "0.82",
    }, eagleCrestPaths);

    // Phase 4 Item 12: Barnaby Tortoise sculpted hexagonal dome shell (hidden on red_eagle)
    const speciesTortoiseShell = svgNode("g", { class: "m-species-tortoise-shell", opacity: "0", display: "none" }, crestWingG);
    const shellD = "M 164,502 C 154,376 212,292 320,292 C 428,292 486,376 476,502 C 442,548 198,548 164,502 Z";
    svgNode("path", {
      d: shellD,
      fill: PAL.chestBlack, "data-pal-fill": "chestBlack", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "7", "stroke-linejoin": "round",
    }, speciesTortoiseShell);
    svgNode("path", { d: shellD, fill: `url(#mBodyShade_${uid})` }, speciesTortoiseShell);
    svgNode("path", {
      d: "M 260,334 L 320,310 L 380,334 L 394,404 L 320,432 L 246,404 Z M 198,420 L 246,404 L 266,492 M 442,420 L 394,404 L 374,492",
      fill: "none", stroke: PAL.chestHighlight, "data-pal-stroke": "chestHighlight", "stroke-width": "5.5", "stroke-linejoin": "round", opacity: "0.9",
    }, speciesTortoiseShell);
    svgNode("path", {
      d: "M 278,342 L 320,326 L 362,342",
      fill: "none", stroke: "rgba(255,255,255,0.28)", "stroke-width": "4", "stroke-linecap": "round",
    }, speciesTortoiseShell);

    // 3. Tapered Feathered Thighs & Sculpted Golden Eagle Talons
    const legsG = svgNode("g", { class: "m-legs", "data-part": "legs" }, rootG);
    // Left feathered thigh + fluffy ankle cuff
    svgNode("path", {
      d: "M 232,494 C 224,536 232,572 246,606 L 240,616 L 258,610 L 266,618 L 274,610 L 290,616 L 286,604 C 296,574 300,536 296,498 Z",
      fill: PAL.chestBlack, "data-pal-fill": "chestBlack", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, legsG);
    // Left sculpted ankle + 3-toed talon
    const footLD =
      "M 252,608 L 250,628 C 234,634 214,644 200,654 C 194,658 198,668 210,666 C 224,664 238,658 248,654 C 236,664 228,672 232,678 C 238,684 252,676 266,662 C 276,670 288,674 294,668 C 298,662 290,650 280,640 L 278,608 Z";
    svgNode("path", {
      d: footLD,
      fill: PAL.beakGold, "data-pal-fill": "beakGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6", "stroke-linejoin": "round",
    }, legsG);
    svgNode("path", { d: footLD, fill: `url(#mBeakGloss_${uid})` }, legsG);
    svgNode("path", {
      d: "M 218,652 Q 238,644 254,640 M 244,666 Q 256,658 264,650",
      fill: "none", stroke: PAL.beakHighlight, "data-pal-stroke": "beakHighlight", "stroke-width": "3.2", "stroke-linecap": "round", opacity: "0.75",
    }, legsG);

    // Right feathered thigh + fluffy ankle cuff
    svgNode("path", {
      d: "M 408,494 C 416,536 408,572 394,606 L 400,616 L 382,610 L 374,618 L 366,610 L 350,616 L 354,604 C 344,574 340,536 344,498 Z",
      fill: PAL.chestBlack, "data-pal-fill": "chestBlack", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, legsG);
    // Right sculpted ankle + 3-toed talon
    const footRD =
      "M 388,608 L 390,628 C 406,634 426,644 440,654 C 446,658 442,668 430,666 C 416,664 402,658 392,654 C 404,664 412,672 408,678 C 402,684 388,676 374,662 C 364,670 352,674 346,668 C 342,662 350,650 360,640 L 362,608 Z";
    svgNode("path", {
      d: footRD,
      fill: PAL.beakGold, "data-pal-fill": "beakGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6", "stroke-linejoin": "round",
    }, legsG);
    svgNode("path", { d: footRD, fill: `url(#mBeakGloss_${uid})` }, legsG);
    svgNode("path", {
      d: "M 422,652 Q 402,644 386,640 M 396,666 Q 384,658 376,650",
      fill: "none", stroke: PAL.beakHighlight, "data-pal-stroke": "beakHighlight", "stroke-width": "3.2", "stroke-linecap": "round", opacity: "0.75",
    }, legsG);

    // 4. Sleek Athletic Bird Torso & Volumetric Chest Plumage
    const bodyG = svgNode("g", { class: "m-body", "data-part": "body" }, rootG);
    svgNode("path", {
      d: bodySilhouetteD,
      fill: PAL.chestBlack, "data-pal-fill": "chestBlack", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "7", "stroke-linejoin": "round",
    }, bodyG);

    // Clipped body volumetric shading, subtle breast plumage shield & neck ambient occlusion
    const bodyShadeG = svgNode("g", { "clip-path": `url(#mBodyClip_${uid})`, "pointer-events": "none" }, bodyG);
    svgNode("rect", { x: "180", y: "330", width: "280", height: "240", fill: `url(#mBodyShade_${uid})` }, bodyShadeG);
    // Subtle stylized chest plumage shield highlight
    svgNode("path", {
      d: "M 254,394 C 254,458 278,504 320,520 C 362,504 386,458 386,394 C 364,412 342,418 320,420 C 298,418 276,412 254,394 Z",
      fill: PAL.chestHighlight, "data-pal-fill": "chestHighlight", opacity: "0.42",
    }, bodyShadeG);
    // Soft feather chevron sheen lines on chest
    svgNode("path", {
      d: "M 288,452 Q 320,468 352,452 M 298,480 Q 320,492 342,480",
      fill: "none", stroke: "rgba(255,255,255,0.14)", "stroke-width": "3.5", "stroke-linecap": "round",
    }, bodyShadeG);
    // Soft contact shadow cast beneath neck ruff onto chest
    svgNode("path", {
      d: "M 206,368 C 234,424 282,442 320,442 C 358,442 406,424 434,368 L 434,332 L 206,332 Z",
      fill: "rgba(2,4,10,0.34)",
    }, bodyShadeG);

    // Subtle owl belly plumage markings (only shown for Vesper Owl)
    const speciesOwlBelly = svgNode("g", { class: "m-species-owl-belly", opacity: "0", display: "none", "clip-path": `url(#mBodyClip_${uid})` }, bodyG);
    svgNode("path", {
      d: "M 268,444 Q 278,456 288,444 M 310,454 Q 320,466 330,454 M 352,444 Q 362,456 372,444 M 286,482 Q 296,494 306,482 M 334,482 Q 344,494 354,482 M 310,508 Q 320,518 330,508",
      fill: "none", stroke: PAL.redPrimary, "data-pal-stroke": "redPrimary", "stroke-width": "5", "stroke-linecap": "round", opacity: "0.38",
    }, speciesOwlBelly);

    // Plush Layered Scalloped Neck Feather Ruff
    const neckRuffG = svgNode("g", { class: "m-neck-ruff" }, bodyG);
    const ruffD =
      "M 218,292 C 194,322 192,358 214,384 C 224,394 238,386 244,372 C 250,398 266,412 278,408 C 288,404 294,390 296,382 C 304,408 312,424 320,424 C 328,424 336,408 344,382 C 346,390 352,404 362,408 C 374,412 390,398 396,372 C 402,386 416,394 426,384 C 448,358 446,322 422,292 Z";
    svgNode("path", {
      d: ruffD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.8", "stroke-linejoin": "round",
    }, neckRuffG);
    svgNode("path", { d: ruffD, fill: `url(#mHeadShade_${uid})` }, neckRuffG);
    svgNode("path", {
      d: "M 232,344 Q 252,368 274,382 M 408,344 Q 388,368 366,382 M 320,364 L 320,404",
      fill: "none", stroke: PAL.redShadow, "data-pal-stroke": "redShadow", "stroke-width": "4.2", "stroke-linecap": "round", opacity: "0.68",
    }, neckRuffG);
    svgNode("path", {
      d: "M 224,334 Q 240,350 256,360 M 280,354 Q 300,368 312,382",
      fill: "none", stroke: "rgba(255,255,255,0.22)", "stroke-width": "3.2", "stroke-linecap": "round",
    }, neckRuffG);

    // 5. Expressive Feathered Wings & Pose Library
    const armsCrossedG = svgNode("g", { class: "m-arms-crossed" }, bodyG);
    // Feathered crimson folded forearms (pop cleanly over the dark obsidian chest across all 5 characters!)
    const foldLD = "M 192,366 C 158,396 168,448 216,462 L 364,452 C 392,448 398,418 372,404 L 240,398 C 222,394 210,378 192,366 Z";
    svgNode("path", {
      d: foldLD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.8", "stroke-linejoin": "round",
    }, armsCrossedG);
    svgNode("path", { d: foldLD, fill: `url(#mWingShade_${uid})` }, armsCrossedG);

    const foldRD = "M 448,366 C 482,396 472,448 424,462 L 276,452 C 248,448 242,418 268,404 L 400,398 C 418,394 430,378 448,366 Z";
    svgNode("path", {
      d: foldRD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.8", "stroke-linejoin": "round",
    }, armsCrossedG);
    svgNode("path", { d: foldRD, fill: `url(#mWingShade_${uid})` }, armsCrossedG);
    // Crisp specular edge & feather tuck lines on folded wings
    svgNode("path", {
      d: "M 278,418 Q 338,416 392,410",
      fill: "none", stroke: "rgba(255,255,255,0.28)", "stroke-width": "3.6", "stroke-linecap": "round",
    }, armsCrossedG);
    svgNode("path", {
      d: "M 294,438 Q 338,438 380,432 M 224,444 Q 252,444 276,440",
      fill: "none", stroke: PAL.redShadow, "data-pal-stroke": "redShadow", "stroke-width": "3.4", "stroke-linecap": "round", opacity: "0.75",
    }, armsCrossedG);
    // Left sculpted shoulder wing mantle
    const shLD = "M 198,350 C 156,378 148,434 176,468 C 190,474 202,466 210,456 C 208,472 218,482 232,478 C 244,474 248,460 244,446 C 228,418 218,384 198,350 Z";
    svgNode("path", {
      d: shLD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, armsCrossedG);
    svgNode("path", { d: shLD, fill: `url(#mWingShade_${uid})` }, armsCrossedG);
    svgNode("path", {
      d: "M 188,378 C 174,404 172,428 184,448",
      fill: "none", stroke: PAL.redHighlight, "data-pal-stroke": "redHighlight", "stroke-width": "3.8", "stroke-linecap": "round", opacity: "0.72",
    }, armsCrossedG);
    // Right sculpted shoulder wing mantle
    const shRD = "M 442,350 C 484,378 492,434 464,468 C 450,474 438,466 430,456 C 432,472 422,482 408,478 C 396,474 392,460 396,446 C 412,418 422,384 442,350 Z";
    svgNode("path", {
      d: shRD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, armsCrossedG);
    svgNode("path", { d: shRD, fill: `url(#mWingShade_${uid})` }, armsCrossedG);
    svgNode("path", {
      d: "M 452,378 C 466,404 468,428 456,448",
      fill: "none", stroke: PAL.redShadow, "data-pal-stroke": "redShadow", "stroke-width": "3.8", "stroke-linecap": "round", opacity: "0.68",
    }, armsCrossedG);

    // Open / Expressive Gesturing Wings (layered plumage with covert sheen — zero spiky pincers!)
    const wingsOpenG = svgNode("g", { class: "m-wings-open", opacity: "0" }, bodyG);
    const wingL = svgNode("g", { class: "m-wing-l", "data-part": "wing_l" }, wingsOpenG);
    const openLD =
      "M 210,362 C 154,376 110,418 110,468 C 112,484 128,486 144,474 C 138,494 148,506 164,496 C 176,488 184,476 190,468 C 190,480 202,482 210,468 C 218,448 220,410 210,362 Z";
    svgNode("path", {
      d: openLD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.8", "stroke-linejoin": "round",
    }, wingL);
    svgNode("path", { d: openLD, fill: `url(#mWingShade_${uid})` }, wingL);
    // Secondary covert feather scallop accent on upper wing
    svgNode("path", {
      d: "M 200,378 C 166,388 140,410 128,438 C 148,436 166,428 180,418 C 176,432 186,438 198,428 Z",
      fill: PAL.redHighlight, "data-pal-fill": "redHighlight", opacity: "0.42",
    }, wingL);
    svgNode("path", {
      d: "M 192,382 C 156,396 134,424 128,454 M 196,410 C 172,424 156,448 152,472",
      fill: "none", stroke: "rgba(255,255,255,0.28)", "stroke-width": "3.4", "stroke-linecap": "round",
    }, wingL);

    const wingR = svgNode("g", { class: "m-wing-r", "data-part": "wing_r" }, wingsOpenG);
    const openRD =
      "M 430,362 C 486,376 530,418 530,468 C 528,484 512,486 496,474 C 502,494 492,506 476,496 C 464,488 456,476 450,468 C 450,480 438,482 430,468 C 422,448 420,410 430,362 Z";
    svgNode("path", {
      d: openRD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.8", "stroke-linejoin": "round",
    }, wingR);
    svgNode("path", { d: openRD, fill: `url(#mWingShade_${uid})` }, wingR);
    svgNode("path", {
      d: "M 440,378 C 474,388 500,410 512,438 C 492,436 474,428 460,418 C 464,432 454,438 442,428 Z",
      fill: PAL.redHighlight, "data-pal-fill": "redHighlight", opacity: "0.34",
    }, wingR);
    svgNode("path", {
      d: "M 448,382 C 484,396 506,424 512,454 M 444,410 C 468,424 484,448 488,472",
      fill: "none", stroke: PAL.redShadow, "data-pal-stroke": "redShadow", "stroke-width": "3.6", "stroke-linecap": "round", opacity: "0.72",
    }, wingR);

    // Thinking / Chin-Scratch Pose (feathered wing plumage matching character across all 5 species!)
    const wingThinkG = svgNode("g", { class: "m-wing-think", opacity: "0" }, bodyG);
    const thinkLD = "M 212,374 C 160,398 158,464 202,488 C 218,488 232,474 238,458 L 236,424 Z";
    svgNode("path", {
      d: thinkLD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, wingThinkG);
    svgNode("path", { d: thinkLD, fill: `url(#mWingShade_${uid})` }, wingThinkG);
    const thinkArmD = "M 226,456 C 240,420 256,382 272,354 C 282,336 302,330 314,342 C 320,350 310,372 294,394 L 270,464 C 254,472 236,468 226,456 Z";
    svgNode("path", {
      d: thinkArmD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, wingThinkG);
    svgNode("path", { d: thinkArmD, fill: `url(#mWingShade_${uid})` }, wingThinkG);
    svgNode("path", {
      d: "M 248,434 Q 268,392 292,356",
      fill: "none", stroke: "rgba(255,255,255,0.24)", "stroke-width": "3.2", "stroke-linecap": "round",
    }, wingThinkG);
    const thinkRD = "M 432,374 C 474,400 478,458 442,484 C 428,486 416,472 414,452 L 420,412 Z";
    svgNode("path", {
      d: thinkRD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, wingThinkG);
    svgNode("path", { d: thinkRD, fill: `url(#mWingShade_${uid})` }, wingThinkG);

    // Phase 2 Item 6: Dedicated Gesture Pose Props (point, thumbs-up, facepalm, salute, clap)
    const gesturesG = svgNode("g", { class: "m-gestures" }, bodyG);
    const gestPointG = svgNode("g", { class: "m-gest-point", opacity: "0" }, gesturesG);
    const gPtD = "M 426,374 C 464,354 504,336 558,322 C 574,318 582,334 568,344 L 516,364 C 510,382 496,396 476,404 L 428,424 Z";
    svgNode("path", {
      d: gPtD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, gestPointG);
    svgNode("path", { d: gPtD, fill: `url(#mWingShade_${uid})` }, gestPointG);

    const gestThumbG = svgNode("g", { class: "m-gest-thumb", opacity: "0" }, gesturesG);
    const gThD = "M 424,394 L 490,366 C 492,340 498,314 506,306 C 514,298 526,304 526,320 L 526,352 C 546,358 556,374 548,396 C 542,410 526,418 506,420 L 438,434 Z";
    svgNode("path", {
      d: gThD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, gestThumbG);
    svgNode("path", { d: gThD, fill: `url(#mWingShade_${uid})` }, gestThumbG);

    const gestFacepalmG = svgNode("g", { class: "m-gest-facepalm", opacity: "0" }, gesturesG);
    const gFpD = "M 206,374 C 176,340 198,254 266,204 C 288,188 326,196 322,222 C 318,248 282,276 244,332 L 236,418 Z";
    svgNode("path", {
      d: gFpD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, gestFacepalmG);
    svgNode("path", { d: gFpD, fill: `url(#mWingShade_${uid})` }, gestFacepalmG);

    const gestSaluteG = svgNode("g", { class: "m-gest-salute", opacity: "0" }, gesturesG);
    const gSaD = "M 434,376 C 482,340 494,254 456,174 L 386,154 C 374,152 372,168 386,176 L 434,196 C 446,248 442,306 416,358 Z";
    svgNode("path", {
      d: gSaD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, gestSaluteG);
    svgNode("path", { d: gSaD, fill: `url(#mWingShade_${uid})` }, gestSaluteG);

    const gestClapG = svgNode("g", { class: "m-gest-clap", opacity: "0" }, gesturesG);
    const gestClapL = svgNode("path", {
      d: "M 208,388 C 242,374 274,368 292,374 C 304,386 308,408 300,424 L 222,446 Z",
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, gestClapG);
    const gestClapR = svgNode("path", {
      d: "M 432,388 C 398,374 366,368 348,374 C 336,386 332,408 340,424 L 418,446 Z",
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, gestClapG);

    // 6. Charismatic Sculpted Head Group (pivoted at neck base 320,312)
    // IMPORTANT: headG.children[0] MUST remain the primary head path with data-pal-fill="redPrimary" & stroke-width="7.5"
    const headG = svgNode("g", { class: "m-head", "data-part": "head" }, bodyG);
    svgNode("path", {
      d: headSilhouetteD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "7.5", "stroke-linejoin": "round",
    }, headG);

    // Swept 3-Feather Heroic Crown Plume (open outer silhouette stroke -> 100% seamless forehead blend with ZERO scar line!)
    const crownPlumeG = svgNode("g", { class: "m-crown-plume" }, headG);
    const plumeFillD =
      "M 272,88 C 288,52 314,32 346,22 C 334,46 330,60 338,65 C 358,42 384,32 410,38 C 390,58 380,72 384,80 C 400,72 416,74 426,84 C 410,98 394,106 376,104 C 344,108 302,106 272,88 Z";
    const plumeOutlineD =
      "M 275,86 C 288,52 314,32 346,22 C 334,46 330,60 338,65 C 358,42 384,32 410,38 C 390,58 380,72 384,80 C 400,72 416,74 426,84 C 412,96 398,104 382,104";
    svgNode("path", {
      d: plumeFillD,
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: "none",
    }, crownPlumeG);
    svgNode("path", { d: plumeFillD, fill: `url(#mHeadShade_${uid})` }, crownPlumeG);
    svgNode("path", {
      d: plumeOutlineD,
      fill: "none", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.8", "stroke-linecap": "round", "stroke-linejoin": "round",
    }, crownPlumeG);
    svgNode("path", {
      d: "M 294,74 C 306,56 320,42 334,35",
      fill: "none", stroke: "rgba(255,255,255,0.38)", "stroke-width": "4.2", "stroke-linecap": "round",
    }, crownPlumeG);
    svgNode("path", {
      d: "M 352,66 C 368,54 384,47 396,46",
      fill: "none", stroke: "rgba(255,255,255,0.24)", "stroke-width": "3.2", "stroke-linecap": "round",
    }, crownPlumeG);

    // Clipped studio cel-shading, warm inner-face radiance, crown specular gloss, cheek blushes & dynamic beak cast shadow
    const headShadeG = svgNode("g", { class: "m-head-shading", "clip-path": `url(#mHeadClip_${uid})`, "pointer-events": "none" }, headG);
    svgNode("rect", { x: "176", y: "66", width: "290", height: "285", fill: `url(#mHeadShade_${uid})` }, headShadeG);
    svgNode("ellipse", { cx: "320", cy: "178", rx: "112", ry: "82", fill: `url(#mFaceGlow_${uid})` }, headShadeG);
    // Warm top-left studio rim highlight on forehead dome
    svgNode("path", {
      d: "M 238,128 C 258,98 292,84 332,82",
      fill: "none", stroke: "rgba(255,255,255,0.38)", "stroke-width": "6.2", "stroke-linecap": "round",
    }, headShadeG);
    // Soft feather tuft highlights along cheek wisps
    svgNode("path", {
      d: "M 212,214 Q 204,224 214,234 M 428,214 Q 436,224 426,234",
      fill: "none", stroke: "rgba(255,255,255,0.20)", "stroke-width": "3.4", "stroke-linecap": "round",
    }, headShadeG);
    // Soft core shadow along right jaw & under cheeks
    svgNode("path", {
      d: "M 224,296 C 264,332 374,334 422,286 C 436,272 444,248 444,226 L 456,348 L 194,348 Z",
      fill: "rgba(18, 4, 10, 0.20)",
    }, headShadeG);
    // Soft rosy cheek blushes (modulated dynamically by expression)
    const cheekBlushL = svgNode("ellipse", { cx: "234", cy: "240", rx: "29", ry: "15.5", fill: `url(#mBlushGrad_${uid})`, opacity: "0.24" }, headShadeG);
    const cheekBlushR = svgNode("ellipse", { cx: "406", cy: "240", rx: "29", ry: "15.5", fill: `url(#mBlushGrad_${uid})`, opacity: "0.24" }, headShadeG);
    // Dynamic soft shadow cast beneath the beak (tracks jaw open smoothly in renderPose!)
    const beakShadowEl = svgNode("ellipse", { cx: "320", cy: "290", rx: "36", ry: "11", fill: "rgba(24,4,8,0.22)" }, headShadeG);

    // Phase 4 Item 12: Upgraded Species-Distinct Head Silhouettes (hidden on red_eagle)
    const speciesOwlHead = svgNode("g", { class: "m-species-owl-head", opacity: "0", display: "none" }, headG);
    svgNode("path", {
      d: "M 226,128 C 204,96 188,68 184,48 C 216,60 244,76 268,94 Z M 414,128 C 436,96 452,68 456,48 C 424,60 396,76 372,94 Z",
      fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linejoin": "round",
    }, speciesOwlHead);
    svgNode("path", {
      d: "M 200,66 L 234,94 M 440,66 L 406,94",
      fill: "none", stroke: PAL.redHighlight, "data-pal-stroke": "redHighlight", "stroke-width": "4", "stroke-linecap": "round", opacity: "0.7",
    }, speciesOwlHead);
    svgNode("ellipse", { cx: "268", cy: "186", rx: "60", ry: "56", fill: PAL.chestHighlight, "data-pal-fill": "chestHighlight", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "4.5", opacity: "0.78" }, speciesOwlHead);
    svgNode("ellipse", { cx: "372", cy: "186", rx: "60", ry: "56", fill: PAL.chestHighlight, "data-pal-fill": "chestHighlight", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "4.5", opacity: "0.78" }, speciesOwlHead);

    const speciesPigeonHead = svgNode("g", { class: "m-species-pigeon-head", opacity: "0", display: "none" }, headG);
    svgNode("path", {
      d: "M 224,306 Q 320,342 416,306 L 408,342 Q 320,374 232,342 Z",
      fill: PAL.chestHighlight, "data-pal-fill": "chestHighlight", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5", "stroke-linejoin": "round",
    }, speciesPigeonHead);
    svgNode("path", {
      d: "M 250,324 Q 320,346 390,324",
      fill: "none", stroke: "rgba(255,255,255,0.38)", "stroke-width": "4.5", "stroke-linecap": "round",
    }, speciesPigeonHead);
    svgNode("ellipse", { cx: "320", cy: "206", rx: "28", ry: "13", fill: PAL.scleraWhite, "data-pal-fill": "scleraWhite", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "4.5" }, speciesPigeonHead);

    const speciesHummerHead = svgNode("g", { class: "m-species-hummer-head", opacity: "0", display: "none" }, headG);
    svgNode("path", {
      d: "M 244,290 Q 320,336 396,290 L 380,344 Q 320,372 260,344 Z",
      fill: PAL.chestHighlight, "data-pal-fill": "chestHighlight", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5", "stroke-linejoin": "round",
    }, speciesHummerHead);
    svgNode("path", {
      d: "M 272,312 Q 320,336 368,312 M 286,332 Q 320,348 354,332",
      fill: "none", stroke: "rgba(255,255,255,0.34)", "stroke-width": "3.5", "stroke-linecap": "round",
    }, speciesHummerHead);
    svgNode("path", {
      d: "M 318,74 L 352,32 L 340,78 L 378,52 L 352,92 Z",
      fill: PAL.redHighlight, "data-pal-fill": "redHighlight", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "4.8", "stroke-linejoin": "round",
    }, speciesHummerHead);

    // Eyes Group (bright, soulful, luminous honey-amber iris + triple catchlights + graceful winged upper lashes!)
    const eyesG = svgNode("g", { class: "m-eyes" }, headG);

    const buildEye = (sideKey, cx, cy, clipId) => {
      const partEye = sideKey === "L" ? "eye_l" : "eye_r";
      const partPupil = sideKey === "L" ? "pupil_l" : "pupil_r";
      const partLid = sideKey === "L" ? "lid_l" : "lid_r";
      const eyeWrap = svgNode("g", { class: `m-eye-${sideKey}`, "data-part": partEye }, eyesG);
      const scleraPath = sideKey === "L" ? eyePathL : eyePathR;

      // Crisp white sclera + soft volumetric sclera shading
      svgNode("path", { d: scleraPath, fill: PAL.scleraWhite, "data-pal-fill": "scleraWhite" }, eyeWrap);

      const clipped = svgNode("g", { "clip-path": `url(#${clipId})` }, eyeWrap);
      svgNode("path", { d: scleraPath, fill: `url(#mEyeScleraShade_${uid})` }, clipped);

      // Soulful layered honey-amber iris + glossy pupil + triple studio catchlights
      const pupilG = svgNode("g", { class: `m-pupil-${sideKey}`, "data-part": partPupil }, clipped);
      const pupilInner = svgNode("g", { class: `m-pupil-inner-${sideKey}` }, pupilG);
      svgNode("circle", { cx, cy: cy + 2, r: "23.6", fill: "#1B100A" }, pupilInner);
      svgNode("circle", { cx, cy: cy + 2, r: "20.8", fill: `url(#mIrisGrad_${uid})` }, pupilInner);
      // Warm inner golden iris glow ring
      svgNode("circle", { cx, cy: cy + 2, r: "16.2", fill: "none", stroke: "#FEF08A", "stroke-width": "1.6", opacity: "0.42" }, pupilInner);
      svgNode("circle", { cx, cy: cy + 2, r: "12.8", fill: PAL.pupilBlack, "data-pal-fill": "pupilBlack" }, pupilInner);
      // Warm lower iris bounce arc
      svgNode("path", {
        d: `M ${(cx - 12).toFixed(1)},${(cy + 12.5).toFixed(1)} Q ${cx},${(cy + 20.5).toFixed(1)} ${(cx + 12).toFixed(1)},${(cy + 12.5).toFixed(1)}`,
        fill: "none", stroke: "#FEF3C7", "stroke-width": "2.8", "stroke-linecap": "round", opacity: "0.78",
      }, pupilInner);
      // Primary glossy studio key catchlight + secondary & tertiary sparkle catchlights
      svgNode("ellipse", {
        cx: cx - 7.2, cy: cy - 6.8, rx: "7.0", ry: "5.5",
        fill: "#FFFFFF", transform: `rotate(-22 ${cx - 7.2} ${cy - 6.8})`,
      }, pupilInner);
      svgNode("circle", { cx: cx + 7.8, cy: cy + 7.2, r: "3.0", fill: "#FFFFFF", opacity: "0.94" }, pupilInner);
      svgNode("circle", { cx: cx - 12.5, cy: cy + 2.5, r: "1.6", fill: "#FEF3C7", opacity: "0.75" }, pupilInner);

      // Eyelids positioned cleanly OUTSIDE the sclera when resting (upperClose = 0 -> bottom edge at cy-48 = 135 < 137!)
      const lidG = svgNode("g", { class: `m-lid-${sideKey}`, "data-part": partLid }, clipped);
      const upperLid = svgNode("rect", {
        x: cx - 60, y: cy - 136, width: "120", height: "88", rx: "28",
        fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6",
      }, lidG);
      const lowerLid = svgNode("rect", {
        x: cx - 60, y: cy + 45, width: "120", height: "74", rx: "28",
        fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6",
      }, lidG);

      // Clean eye rim + expressive studio winged upper lash line
      const rim = svgNode("path", {
        d: scleraPath,
        fill: "none", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.8", "stroke-linejoin": "round",
      }, eyeWrap);
      svgNode("path", {
        d: sideKey === "L"
          ? "M 209,164 C 216,168 220,164 224,154 C 236,138 258,134 280,138 C 296,141 306,154 310,170"
          : "M 431,164 C 424,168 420,164 416,154 C 404,138 382,134 360,138 C 344,141 334,154 330,170",
        fill: "none", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "8.4", "stroke-linecap": "round", "stroke-linejoin": "round",
      }, eyeWrap);
      // Secondary delicate outer lash feather accent
      svgNode("path", {
        d: sideKey === "L"
          ? "M 212,175 Q 217,174 220,168"
          : "M 428,175 Q 423,174 420,168",
        fill: "none", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "4.6", "stroke-linecap": "round",
      }, eyeWrap);

      // Happy/Smug smiling crescent arc
      const happyArc = svgNode("path", {
        d: sideKey === "L"
          ? "M 226,190 Q 264,158 302,188"
          : "M 338,188 Q 376,158 414,190",
        fill: "none", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "7.5", "stroke-linecap": "round", opacity: "0",
      }, eyeWrap);

      return { eyeWrap, pupilG, pupilInner, lidG, upperLid, lowerLid, rim, happyArc, cx, cy };
    };

    const eyeL = buildEye("L", 266, 183, `mEyeClipL_${uid}`);
    const eyeR = buildEye("R", 374, 183, `mEyeClipR_${uid}`);

    // Soft smiling cheek highlights placed cleanly BELOW the eye sclera (never crossing white eye rim!)
    const smileCheekL = svgNode("ellipse", {
      class: "m-smile-cheek-l",
      cx: "238", cy: "242", rx: "21", ry: "8.5",
      fill: "rgba(255, 224, 232, 0.34)", opacity: "0", "pointer-events": "none",
    }, headG);
    const smileCheekR = svgNode("ellipse", {
      class: "m-smile-cheek-r",
      cx: "402", cy: "242", rx: "21", ry: "8.5",
      fill: "rgba(255, 224, 232, 0.34)", opacity: "0", "pointer-events": "none",
    }, headG);

    // Warm, Friendly Charismatic Sculpted Eyebrows (gently lifted arch at neutral; angry/determined still furrow strongly!)
    const browL = svgNode("path", {
      class: "m-brow-l", "data-part": "brow_l",
      d: "M 212,135 C 238,113 278,112 306,130 C 310,134 307,142 300,141 C 276,127 242,128 218,144 C 210,147 206,139 212,135 Z",
      fill: PAL.outline, "data-pal-fill": "outline", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "2.4", "stroke-linejoin": "round",
    }, headG);
    const browR = svgNode("path", {
      class: "m-brow-r", "data-part": "brow_r",
      d: "M 428,135 C 402,113 362,112 334,130 C 330,134 333,142 340,141 C 364,127 398,128 422,144 C 430,147 434,139 428,135 Z",
      fill: PAL.outline, "data-pal-fill": "outline", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "2.4", "stroke-linejoin": "round",
    }, headG);

    // 7. True 4-Layer Hinged Studio Eagle Beak Group (Back->Front: lowerBeakG -> mouthCavG -> upperBeakG)
    const beakG = svgNode("g", { class: "m-beak" }, headG);

    // Layer 1 (BACK): Outer Golden Lower Mandible Cup — frames the dark mouth cavity with a crisp golden rim!
    const lowerBeakG = svgNode("g", { class: "m-lower-beak", "data-part": "beak_lower" }, beakG);
    const lowerBeakD0 = "M 280,254 C 282,272 298,288 320,290 C 342,288 358,272 360,254 Z";
    const lowerBeakPath = svgNode("path", {
      d: lowerBeakD0,
      fill: PAL.beakGold, "data-pal-fill": "beakGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.8", "stroke-linejoin": "round",
    }, lowerBeakG);
    const lowerBeakGlossPath = svgNode("path", {
      d: lowerBeakD0,
      fill: `url(#mBeakGloss_${uid})`,
      "pointer-events": "none",
    }, lowerBeakG);

    // Layer 2 (MIDDLE, inset cleanly inside lowerBeakG): Velvet Burgundy Mouth Interior + Arched Tongue + Stylized Inner Rim
    const mouthCavG = svgNode("g", { class: "m-mouth-cav", "clip-path": `url(#mMouthClip_${uid})`, opacity: "0" }, beakG);
    const mouthBg = svgNode("path", {
      d: "M 284,254 Q 320,246 356,254 C 354,274 342,290 320,292 C 298,290 286,274 284,254 Z",
      fill: PAL.mouthInterior, "data-pal-fill": "mouthInterior",
    }, mouthCavG);
    const mouthDepthEl = svgNode("path", {
      d: "M 284,254 Q 320,246 356,254 C 354,274 342,290 320,292 C 298,290 286,274 284,254 Z",
      fill: `url(#mMouthDepth_${uid})`,
      "pointer-events": "none",
    }, mouthCavG);
    const tongueEl = svgNode("g", { class: "m-tongue" }, mouthCavG);
    const tonguePath = svgNode("path", {
      d: "M 290,308 C 298,284 312,282 320,290 C 328,282 342,284 350,308 Q 320,328 290,308 Z",
      fill: PAL.tonguePink, "data-pal-fill": "tonguePink", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "3.4", "stroke-linejoin": "round",
    }, tongueEl);
    const tongueShadePath = svgNode("path", {
      d: "M 290,308 C 298,284 312,282 320,290 C 328,282 342,284 350,308 Q 320,328 290,308 Z",
      fill: `url(#mTongueGrad_${uid})`,
      "pointer-events": "none",
    }, tongueEl);
    const tongueHiPath = svgNode("path", {
      d: "M 304,296 Q 320,289 336,296",
      fill: "none", stroke: "rgba(255,245,247,0.42)", "stroke-width": "2.8", "stroke-linecap": "round",
    }, tongueEl);
    // Stylized curved upper inner-beak highlight strip (used cleanly for e_teeth & f_v — never blocky human teeth!)
    const teethEl = svgNode("path", {
      d: "M 288,262 Q 320,276 352,262 L 347,274 Q 320,286 293,274 Z",
      fill: PAL.teethWhite, "data-pal-fill": "teethWhite", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "2.8", "stroke-linejoin": "round", opacity: "0",
    }, mouthCavG);
    const mouthInnerOutline = svgNode("path", {
      d: "M 284,254 Q 320,246 356,254 C 354,274 342,290 320,292 C 298,290 286,274 284,254 Z",
      fill: "none", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "3.4", "stroke-linejoin": "round",
    }, mouthCavG);

    // Layer 3 (FRONT): Sleek, Handsome Hooked Upper Eagle Beak (hinges symmetrically upward on open vowels!)
    const upperBeakG = svgNode("g", { class: "m-upper-beak", "data-part": "beak_upper" }, beakG);
    const upperBeakD =
      "M 275,253 C 279,216 300,203 320,203 C 340,203 361,216 365,253 C 351,264 335,270 320,282 C 305,270 289,264 275,253 Z";
    const upperBeakPath = svgNode("path", {
      d: upperBeakD,
      fill: PAL.beakGold, "data-pal-fill": "beakGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.2", "stroke-linejoin": "round",
    }, upperBeakG);
    const upperBeakGlossPath = svgNode("path", { d: upperBeakD, fill: `url(#mBeakGloss_${uid})`, "pointer-events": "none" }, upperBeakG);
    // Warm creamy-gold bridge highlight + subtle curved sheen
    svgNode("path", {
      d: "M 296,222 C 309,210 331,210 344,222",
      fill: "none", stroke: "rgba(255,254,240,0.78)", "stroke-width": "5.0", "stroke-linecap": "round",
    }, upperBeakG);
    svgNode("ellipse", { cx: "313", cy: "238", rx: "6.5", ry: "12", fill: "rgba(255,255,255,0.30)", transform: "rotate(-10 313 238)" }, upperBeakG);
    svgNode("path", {
      d: "M 304,264 Q 320,276 336,264",
      fill: "none", stroke: PAL.beakShadow, "data-pal-stroke": "beakShadow", "stroke-width": "3.6", "stroke-linecap": "round", opacity: "0.72",
    }, upperBeakG);
    // Delicate natural teardrop eagle nostrils
    svgNode("ellipse", { cx: "302", cy: "231", rx: "2.3", ry: "3.5", fill: PAL.outline, "data-pal-fill": "outline", opacity: "0.68", transform: "rotate(-18 302 231)" }, upperBeakG);
    svgNode("ellipse", { cx: "338", cy: "231", rx: "2.3", ry: "3.5", fill: PAL.outline, "data-pal-fill": "outline", opacity: "0.68", transform: "rotate(18 338 231)" }, upperBeakG);
    // Subtle smile corner dimples (appear warmly on happy/proud/e_teeth)
    const beakSmileDimples = svgNode("path", {
      d: "M 271,249 Q 274,254 277,255 M 369,249 Q 366,254 363,255",
      fill: "none", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "3.8", "stroke-linecap": "round", opacity: "0.45",
    }, upperBeakG);

    // 8. Studio-Grade Costume & Accessory Slots (Part #18 — 13 polished accessories)
    const accessoriesG = svgNode("g", { class: "m-accessories", "data-part": "accessories" }, headG);

    // Hats slot: snugly fitted onto the rounded skull dome (crown plume tucks automatically!)
    const accTopHat = svgNode("g", { class: "m-acc-top_hat", opacity: "0" }, accessoriesG);
    svgNode("path", { d: "M 248,92 C 254,50 258,14 262,-6 Q 320,-14 378,-6 C 382,14 386,50 392,92 Z", fill: PAL.chestBlack, "data-pal-fill": "chestBlack", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.8", "stroke-linejoin": "round" }, accTopHat);
    svgNode("path", { d: "M 266,2 L 272,76", fill: "none", stroke: "rgba(255,255,255,0.22)", "stroke-width": "7", "stroke-linecap": "round" }, accTopHat);
    svgNode("path", { d: "M 251,68 Q 320,76 389,68 L 392,90 Q 320,98 248,90 Z", fill: PAL.beakGold, "data-pal-fill": "beakGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "4.5" }, accTopHat);
    svgNode("path", { d: "M 206,96 Q 320,114 434,96 C 440,88 434,78 422,80 Q 320,94 218,80 C 206,78 200,88 206,96 Z", fill: PAL.chestBlack, "data-pal-fill": "chestBlack", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.8", "stroke-linejoin": "round" }, accTopHat);

    const accCrown = svgNode("g", { class: "m-acc-crown", opacity: "0" }, accessoriesG);
    const crownD = "M 246,96 L 234,32 L 282,62 L 320,18 L 358,62 L 406,32 L 394,96 Q 320,108 246,96 Z";
    svgNode("path", { d: crownD, fill: PAL.beakGold, "data-pal-fill": "beakGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.8", "stroke-linejoin": "round" }, accCrown);
    svgNode("path", { d: crownD, fill: `url(#mBeakGloss_${uid})` }, accCrown);
    svgNode("circle", { cx: "320", cy: "68", r: "10", fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "3.8" }, accCrown);
    svgNode("circle", { cx: "317", cy: "65", r: "3", fill: "#FFFFFF", opacity: "0.8" }, accCrown);
    svgNode("circle", { cx: "276", cy: "74", r: "6.5", fill: "#38BDF8", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "3.2" }, accCrown);
    svgNode("circle", { cx: "364", cy: "74", r: "6.5", fill: "#38BDF8", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "3.2" }, accCrown);

    const accCap = svgNode("g", { class: "m-acc-cap", opacity: "0" }, accessoriesG);
    svgNode("path", { d: "M 218,108 C 228,46 412,46 422,108 Q 320,118 218,108 Z", fill: PAL.chestBlack, "data-pal-fill": "chestBlack", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.8", "stroke-linejoin": "round" }, accCap);
    svgNode("path", { d: "M 248,76 Q 284,58 320,58", fill: "none", stroke: "rgba(255,255,255,0.22)", "stroke-width": "5", "stroke-linecap": "round" }, accCap);
    svgNode("path", { d: "M 216,106 Q 338,104 466,114 C 470,126 446,134 410,128 Q 312,120 216,118 Z", fill: PAL.beakGold, "data-pal-fill": "beakGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.4", "stroke-linejoin": "round" }, accCap);

    const accBeanie = svgNode("g", { class: "m-acc-beanie", opacity: "0" }, accessoriesG);
    svgNode("path", { d: "M 214,112 C 222,36 418,36 426,112 Z", fill: PAL.beakGold, "data-pal-fill": "beakGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.8" }, accBeanie);
    svgNode("path", { d: "M 272,54 Q 266,80 264,102 M 320,48 L 320,102 M 368,54 Q 374,80 376,102", fill: "none", stroke: PAL.beakShadow, "data-pal-stroke": "beakShadow", "stroke-width": "3.5", "stroke-linecap": "round", opacity: "0.55" }, accBeanie);
    svgNode("rect", { x: "208", y: "94", width: "224", height: "30", rx: "15", fill: PAL.chestBlack, "data-pal-fill": "chestBlack", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.4" }, accBeanie);
    svgNode("circle", { cx: "320", cy: "36", r: "19", fill: PAL.sweatWhite, "data-pal-fill": "sweatWhite", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.2" }, accBeanie);

    // Eyewear slot: glasses, sunglasses, monocle
    const accGlasses = svgNode("g", { class: "m-acc-glasses", opacity: "0" }, accessoriesG);
    svgNode("rect", { x: "216", y: "144", width: "96", height: "80", rx: "24", fill: `url(#mLensSheen_${uid})`, stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6" }, accGlasses);
    svgNode("rect", { x: "328", y: "144", width: "96", height: "80", rx: "24", fill: `url(#mLensSheen_${uid})`, stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6" }, accGlasses);
    svgNode("path", { d: "M 312,178 Q 320,172 328,178", fill: "none", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.8", "stroke-linecap": "round" }, accGlasses);

    const accSunglasses = svgNode("g", { class: "m-acc-sunglasses", opacity: "0" }, accessoriesG);
    svgNode("path", { d: "M 212,158 C 212,148 222,144 242,144 L 296,144 C 308,144 314,152 312,168 L 306,204 C 302,218 288,224 260,224 C 232,224 218,214 214,196 Z", fill: PAL.chestBlack, "data-pal-fill": "chestBlack", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.8", "stroke-linejoin": "round" }, accSunglasses);
    svgNode("path", { d: "M 428,158 C 428,148 418,144 398,144 L 344,144 C 332,144 326,152 328,168 L 334,204 C 338,218 352,224 380,224 C 408,224 422,214 426,196 Z", fill: PAL.chestBlack, "data-pal-fill": "chestBlack", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.8", "stroke-linejoin": "round" }, accSunglasses);
    svgNode("path", { d: "M 312,162 Q 320,156 328,162", fill: "none", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6" }, accSunglasses);
    svgNode("path", { d: "M 230,188 L 258,156 M 248,196 L 268,172 M 346,188 L 374,156 M 364,196 L 384,172", fill: "none", stroke: "rgba(255,255,255,0.42)", "stroke-width": "5", "stroke-linecap": "round" }, accSunglasses);

    const accMonocle = svgNode("g", { class: "m-acc-monocle", opacity: "0" }, accessoriesG);
    svgNode("circle", { cx: "372", cy: "184", r: "46", fill: `url(#mLensSheen_${uid})`, stroke: PAL.beakGold, "data-pal-stroke": "beakGold", "stroke-width": "5.8" }, accMonocle);
    svgNode("circle", { cx: "372", cy: "184", r: "41", fill: "none", stroke: PAL.beakHighlight, "data-pal-stroke": "beakHighlight", "stroke-width": "2", opacity: "0.7" }, accMonocle);
    svgNode("path", { d: "M 418,186 C 440,236 436,282 418,324", fill: "none", stroke: PAL.beakGold, "data-pal-stroke": "beakGold", "stroke-width": "3.6", "stroke-dasharray": "5 4", "stroke-linecap": "round" }, accMonocle);

    // Neckwear slot: bowtie, necktie, scarf
    const accBowtie = svgNode("g", { class: "m-acc-bowtie", opacity: "0" }, accessoriesG);
    svgNode("path", { d: "M 274,322 C 288,328 304,336 314,344 C 304,352 288,360 274,366 C 266,354 266,334 274,322 Z M 366,322 C 352,328 336,336 326,344 C 336,352 352,360 366,366 C 374,354 374,334 366,322 Z", fill: PAL.beakGold, "data-pal-fill": "beakGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.2", "stroke-linejoin": "round" }, accBowtie);
    svgNode("rect", { x: "308", y: "332", width: "24", height: "24", rx: "9", fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5" }, accBowtie);

    const accNecktie = svgNode("g", { class: "m-acc-necktie", opacity: "0" }, accessoriesG);
    svgNode("path", { d: "M 304,334 L 336,334 L 330,356 L 342,424 L 320,448 L 298,424 L 310,356 Z", fill: PAL.beakGold, "data-pal-fill": "beakGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.2", "stroke-linejoin": "round" }, accNecktie);
    svgNode("path", { d: "M 308,376 L 332,364 M 304,404 L 336,390", fill: "none", stroke: PAL.beakShadow, "data-pal-stroke": "beakShadow", "stroke-width": "4", "stroke-linecap": "round", opacity: "0.7" }, accNecktie);

    const accScarf = svgNode("g", { class: "m-acc-scarf", opacity: "0" }, accessoriesG);
    svgNode("path", { d: "M 218,312 Q 320,350 422,312 L 414,354 Q 320,388 226,354 Z", fill: PAL.beakGold, "data-pal-fill": "beakGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.8", "stroke-linejoin": "round" }, accScarf);
    svgNode("path", { d: "M 358,342 L 398,342 L 410,428 L 364,424 Z", fill: PAL.beakHighlight, "data-pal-fill": "beakHighlight", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.4", "stroke-linejoin": "round" }, accScarf);
    svgNode("path", { d: "M 244,336 Q 320,362 396,336", fill: "none", stroke: PAL.beakShadow, "data-pal-stroke": "beakShadow", "stroke-width": "3.8", "stroke-linecap": "round", opacity: "0.6" }, accScarf);

    // Props slot: studio headphones, broadcast mic, coffee_mug
    const accHeadphones = svgNode("g", { class: "m-acc-headphones", opacity: "0" }, accessoriesG);
    svgNode("path", { d: "M 196,204 C 188,104 242,60 320,60 C 398,60 452,104 444,204", fill: "none", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "20", "stroke-linecap": "round" }, accHeadphones);
    svgNode("path", { d: "M 196,204 C 188,104 242,60 320,60 C 398,60 452,104 444,204", fill: "none", stroke: PAL.chestBlack, "data-pal-stroke": "chestBlack", "stroke-width": "11", "stroke-linecap": "round" }, accHeadphones);
    svgNode("path", { d: "M 246,74 C 276,62 316,58 356,64", fill: "none", stroke: "rgba(255,255,255,0.28)", "stroke-width": "4", "stroke-linecap": "round" }, accHeadphones);
    // Cushioned left & right ear-cups with gold studio trim
    svgNode("rect", { x: "184", y: "174", width: "22", height: "72", rx: "11", fill: PAL.chestBlack, "data-pal-fill": "chestBlack", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5" }, accHeadphones);
    svgNode("rect", { x: "172", y: "182", width: "24", height: "56", rx: "11", fill: PAL.beakGold, "data-pal-fill": "beakGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.2" }, accHeadphones);
    svgNode("rect", { x: "434", y: "174", width: "22", height: "72", rx: "11", fill: PAL.chestBlack, "data-pal-fill": "chestBlack", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5" }, accHeadphones);
    svgNode("rect", { x: "444", y: "182", width: "24", height: "56", rx: "11", fill: PAL.beakGold, "data-pal-fill": "beakGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.2" }, accHeadphones);

    const accMic = svgNode("g", { class: "m-acc-mic", opacity: "0" }, accessoriesG);
    svgNode("path", { d: "M 442,232 C 434,284 396,308 356,306", fill: "none", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linecap": "round" }, accMic);
    svgNode("ellipse", { cx: "346", cy: "306", rx: "16", ry: "11", fill: PAL.chestBlack, "data-pal-fill": "chestBlack", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "4.8" }, accMic);
    svgNode("path", { d: "M 338,302 Q 346,298 354,302", fill: "none", stroke: "rgba(255,255,255,0.28)", "stroke-width": "2.4", "stroke-linecap": "round" }, accMic);

    const accCoffeeMug = svgNode("g", { class: "m-acc-coffee_mug", opacity: "0" }, accessoriesG);
    svgNode("path", { d: "M 480,364 C 502,364 502,398 480,398", fill: "none", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "6.5", "stroke-linecap": "round" }, accCoffeeMug);
    svgNode("rect", { x: "424", y: "350", width: "58", height: "62", rx: "11", fill: PAL.sweatWhite, "data-pal-fill": "sweatWhite", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "5.5" }, accCoffeeMug);
    svgNode("rect", { x: "430", y: "372", width: "46", height: "18", rx: "4", fill: PAL.beakGold, "data-pal-fill": "beakGold", opacity: "0.85" }, accCoffeeMug);
    svgNode("path", { d: "M 442,338 Q 449,322 440,306 M 460,336 Q 469,320 460,304", fill: "none", stroke: PAL.sweatWhite, "data-pal-stroke": "sweatWhite", "stroke-width": "3.8", "stroke-linecap": "round", opacity: "0.8" }, accCoffeeMug);
    // Cute wing-tip gripping the mug handle
    svgNode("path", { d: "M 476,374 C 492,372 496,388 480,392 Z", fill: PAL.redPrimary, "data-pal-fill": "redPrimary", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "4.2", "stroke-linejoin": "round" }, accCoffeeMug);

    const accessoryMap = {
      top_hat: accTopHat,
      crown: accCrown,
      cap: accCap,
      beanie: accBeanie,
      glasses: accGlasses,
      sunglasses: accSunglasses,
      monocle: accMonocle,
      bowtie: accBowtie,
      necktie: accNecktie,
      scarf: accScarf,
      headphones: accHeadphones,
      mic: accMic,
      coffee_mug: accCoffeeMug,
    };

    // 9. Refined Comic Expression Accents
    const accentG = svgNode("g", { class: "m-accents" }, headG);
    const accQuestion = svgNode("g", { opacity: "0" }, accentG);
    const q1 = svgNode("text", { x: "136", y: "122", fill: PAL.sparkGold, "data-pal-fill": "sparkGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "3", "font-size": "60", "font-weight": "900", "font-family": "sans-serif", transform: "rotate(-14 136 122)" }, accQuestion);
    q1.textContent = "?";
    const q2 = svgNode("text", { x: "178", y: "98", fill: PAL.sparkGold, "data-pal-fill": "sparkGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "2.5", "font-size": "44", "font-weight": "900", "font-family": "sans-serif", transform: "rotate(-6 178 98)" }, accQuestion);
    q2.textContent = "?";

    const accSweat = svgNode("g", { opacity: "0" }, accentG);
    svgNode("path", { d: "M 458,118 C 470,94 486,104 476,126 C 470,138 454,132 458,118 Z", fill: PAL.sweatWhite, "data-pal-fill": "sweatWhite", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "3.8" }, accSweat);
    svgNode("path", { d: "M 478,154 C 494,140 504,152 492,166 C 484,174 472,164 478,154 Z", fill: PAL.sweatWhite, "data-pal-fill": "sweatWhite", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "3.8" }, accSweat);

    const accShock = svgNode("g", { opacity: "0" }, accentG);
    svgNode("path", { d: "M 464,124 L 496,62 L 518,76 L 476,132 Z", fill: PAL.sparkGold, "data-pal-fill": "sparkGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "3.8", "stroke-linejoin": "round" }, accShock);
    svgNode("path", { d: "M 490,148 L 540,116 L 550,140 L 494,160 Z", fill: PAL.sparkGold, "data-pal-fill": "sparkGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "3.8", "stroke-linejoin": "round" }, accShock);

    const accSparkle = svgNode("g", { opacity: "0" }, accentG);
    svgNode("path", { d: "M 484,96 L 491,118 L 514,125 L 491,132 L 484,154 L 477,132 L 454,125 L 477,118 Z", fill: PAL.sparkGold, "data-pal-fill": "sparkGold", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "3.6", "stroke-linejoin": "round" }, accSparkle);
    svgNode("path", { d: "M 518,74 L 522,86 L 534,90 L 522,94 L 518,106 L 514,94 L 502,90 L 514,86 Z", fill: "#FEF3C7", stroke: PAL.outline, "data-pal-stroke": "outline", "stroke-width": "2.6", "stroke-linejoin": "round" }, accSparkle);

    // Phase 5 Item 16: Silhouette-Hugging Soft Studio Rim-Light Overlay (never mutates data-pal-fill!)
    const lightingG = svgNode("g", { class: "m-lighting-overlay", opacity: "0", "pointer-events": "none" }, svg);
    const lightRimEl = svgNode("path", {
      class: "m-light-rim",
      d: "M 222,128 C 254,84 294,74 338,76 C 384,78 418,104 434,152 C 446,188 448,224 436,264",
      fill: "none",
      stroke: "#F5B700",
      "stroke-width": "7.5",
      "stroke-linecap": "round",
      filter: `url(#mRimBlur_${uid})`,
      opacity: "0",
    }, lightingG);
    const lightTintEl = svgNode("ellipse", {
      class: "m-light-tint",
      cx: "320",
      cy: "320",
      rx: "200",
      ry: "260",
      fill: "#F59E0B",
      filter: `url(#mRimBlur_${uid})`,
      opacity: "0",
    }, lightingG);

    // Phase 6 Item 19: Deterministic 18-Part Pivot Crosshairs Overlay
    const debugPivotsG = svgNode("g", { class: "m-debug-pivots", opacity: "0", display: "none", "pointer-events": "none" }, svg);
    const pivotMarkers = {};
    const defaultPivotCoords = {
      body: [320, 540], head: [320, 312], beak_upper: [320, 240], beak_lower: [320, 260],
      eye_l: [268, 184], eye_r: [372, 184], pupil_l: [268, 186], pupil_r: [372, 186],
      lid_l: [268, 184], lid_r: [372, 184], brow_l: [262, 138], brow_r: [378, 138],
      crest: [404, 390], wing_l: [206, 372], wing_r: [434, 372], tail: [320, 510],
      legs: [320, 614], accessories: [320, 200],
    };
    Object.keys(defaultPivotCoords).forEach((pk) => {
      const [px, py] = defaultPivotCoords[pk];
      const pg = svgNode("g", { class: `m-pivot-pin m-pivot-${pk}`, "data-pivot-part": pk, transform: `translate(${px}, ${py})` }, debugPivotsG);
      svgNode("circle", { cx: "0", cy: "0", r: "6", fill: "rgba(15,23,42,0.8)", stroke: "#22D3EE", "stroke-width": "2" }, pg);
      svgNode("line", { x1: "-10", y1: "0", x2: "10", y2: "0", stroke: "#22D3EE", "stroke-width": "1.6" }, pg);
      svgNode("line", { x1: "0", y1: "-10", x2: "0", y2: "10", stroke: "#22D3EE", "stroke-width": "1.6" }, pg);
      const lbl = svgNode("text", { x: "9", y: "-7", fill: "#F8FAFC", stroke: "#09090B", "stroke-width": "0.8", "font-size": "11", "font-family": "monospace", "font-weight": "700" }, pg);
      lbl.textContent = pk;
      pivotMarkers[pk] = pg;
    });

    // 18-part canonical map matching PUPPET_PARTS
    const parts = {
      body: bodyG,
      head: headG,
      beak_upper: upperBeakG,
      beak_lower: lowerBeakG,
      eye_l: eyeL.eyeWrap,
      eye_r: eyeR.eyeWrap,
      pupil_l: eyeL.pupilG,
      pupil_r: eyeR.pupilG,
      lid_l: eyeL.lidG,
      lid_r: eyeR.lidG,
      brow_l: browL,
      brow_r: browR,
      crest: crestWingG,
      wing_l: wingL,
      wing_r: wingR,
      tail: tailG,
      legs: legsG,
      accessories: accessoriesG,
    };

    const speciesLayers = {
      eagleCrestPaths,
      crownPlumeG,
      tortoiseShell: speciesTortoiseShell,
      owlHead: speciesOwlHead,
      owlBelly: speciesOwlBelly,
      pigeonHead: speciesPigeonHead,
      hummerHead: speciesHummerHead,
    };

    return {
      svg, rootG, shadow, tailG, crestWingG, legsG, bodyG, neckRuffG,
      armsCrossedG, wingsOpenG, wingL, wingR, wingThinkG,
      gesturesG, gestPointG, gestThumbG, gestFacepalmG, gestSaluteG, gestClapG, gestClapL, gestClapR,
      headG, crownPlumeG, cheekBlushL, cheekBlushR, beakShadowEl, smileCheekL, smileCheekR, eyesG, eyeL, eyeR, browL, browR,
      beakG, mouthCavG, mouthClipPath, mouthBg, mouthDepthEl, mouthInnerOutline, tongueEl, tonguePath, tongueShadePath, tongueHiPath, teethEl,
      lowerBeakG, lowerBeakPath, lowerBeakGlossPath, upperBeakG, upperBeakPath, upperBeakGlossPath, beakSmileDimples,
      accessoriesG, accGlasses, accHeadphones, accBowtie, accMic, accessoryMap,
      speciesLayers,
      accQuestion, accSweat, accShock, accSparkle,
      lightingG, lightRimEl, lightTintEl,
      debugPivotsG, pivotMarkers,
      parts,
    };
  }

  /* ------------------------------------------------ Apply Puppet Schema v2 Appearance (Parts Tree + Palette Lock) */
  function reorderGroupByZ(parentEl, childSpecs) {
    if (!parentEl || !Array.isArray(childSpecs) || childSpecs.length < 2) return;
    const sorted = childSpecs.slice().sort((a, b) => a.z - b.z);
    for (let i = 0; i < sorted.length; i += 1) {
      const el = sorted[i].el;
      if (!el || el.parentNode !== parentEl) continue;
      if (typeof parentEl.removeChild === "function") {
        parentEl.removeChild(el);
      } else if (Array.isArray(parentEl.children)) {
        const idx = parentEl.children.indexOf(el);
        if (idx >= 0) parentEl.children.splice(idx, 1);
      }
      parentEl.appendChild(el);
    }
  }

  function applyPuppetAppearance(rig, puppet) {
    const pal = (puppet && puppet.palette) ? puppet.palette : PAL;
    const lock = !puppet || puppet.paletteLock !== false;

    // 1. Apply global palette across all tagged SVG nodes
    walkTree(rig.svg, (node) => {
      if (!node || !node.getAttribute) return;
      const fillKey = node.getAttribute("data-pal-fill");
      if (fillKey && pal[fillKey]) node.setAttribute("fill", pal[fillKey]);
      const strokeKey = node.getAttribute("data-pal-stroke");
      if (strokeKey && pal[strokeKey]) node.setAttribute("stroke", pal[strokeKey]);
      const baseSw = node.getAttribute("data-base-sw");
      if (baseSw != null) node.setAttribute("stroke-width", baseSw);
    });

    // 2. Apply per-part visible, color override (when unlocked), and outlineWidth multiplier
    const partsCfg = (puppet && puppet.parts) || {};
    Object.keys(rig.parts).forEach((pk) => {
      const el = rig.parts[pk];
      if (!el) return;
      const pc = partsCfg[pk] || {};
      const vis = pc.visible !== false;
      el.setAttribute("display", vis ? "inline" : "none");
      if (el.style) el.style.display = vis ? "" : "none";

      const ow = clamp(Number(pc.outlineWidth ?? 1.0), 0, 3.0);
      const customColor = !lock && pc.color ? pc.color : null;
      if (ow !== 1.0 || customColor) {
        walkTree(el, (node) => {
          if (!node || !node.getAttribute) return;
          const baseSw = node.getAttribute("data-base-sw");
          if (baseSw != null && ow !== 1.0) {
            node.setAttribute("stroke-width", (Number(baseSw) * ow).toFixed(2));
          }
          if (customColor) {
            const fk = node.getAttribute("data-pal-fill");
            if (fk && fk !== "outline" && fk !== "scleraWhite" && fk !== "pupilBlack") {
              node.setAttribute("fill", customColor);
            }
          }
        });
      }
    });

    // 3. Apply zOrder deterministically within rootG (tail, crest, legs, body)
    const rootOrder = [
      { el: rig.tailG, z: (partsCfg.tail && partsCfg.tail.zOrder) ?? 1 },
      { el: rig.crestWingG, z: (partsCfg.crest && partsCfg.crest.zOrder) ?? 2 },
      { el: rig.legsG, z: (partsCfg.legs && partsCfg.legs.zOrder) ?? 3 },
      { el: rig.bodyG, z: (partsCfg.body && partsCfg.body.zOrder) ?? 4 },
    ];
    reorderGroupByZ(rig.rootG, rootOrder);

    // 4. Toggle species-specific character layers & hat-aware crown plume tuck
    const charKey = (puppet && puppet.character) || "red_eagle";
    const accSet = new Set(Array.isArray(puppet && puppet.accessories) ? puppet.accessories : []);
    const hasHat = accSet.has("top_hat") || accSet.has("cap") || accSet.has("beanie") || accSet.has("crown");
    if (rig.speciesLayers) {
      const toggleLayer = (el, on) => {
        if (!el) return;
        el.setAttribute("opacity", on ? "1" : "0");
        el.setAttribute("display", on ? "inline" : "none");
      };
      // Show eagle 3-feather shoulder crest exclusively on Red Eagle for bespoke character silhouettes!
      toggleLayer(rig.speciesLayers.eagleCrestPaths, charKey === "red_eagle");
      // Tuck the 3-feather crown plume cleanly under hats or on owl/tortoise so feathers never clip hats!
      toggleLayer(rig.speciesLayers.crownPlumeG, !hasHat && charKey !== "vesper_owl" && charKey !== "barnaby_tortoise");
      toggleLayer(rig.speciesLayers.tortoiseShell, charKey === "barnaby_tortoise");
      toggleLayer(rig.speciesLayers.owlHead, charKey === "vesper_owl");
      toggleLayer(rig.speciesLayers.owlBelly, charKey === "vesper_owl");
      toggleLayer(rig.speciesLayers.pigeonHead, charKey === "pip_pigeon");
      toggleLayer(rig.speciesLayers.hummerHead, charKey === "midge_hummingbird");
    }

    // 5. Toggle all 13 accessories
    if (rig.accessoryMap) {
      Object.keys(rig.accessoryMap).forEach((k) => {
        rig.accessoryMap[k].setAttribute("opacity", accSet.has(k) ? "1" : "0");
      });
    }

    // 6. Phase 5 Item 16: Lighting Preset Overlay (without altering underlying Brand Palette Lock fills)
    if (rig.lightingG && rig.lightRimEl && rig.lightTintEl) {
      const sc = (puppet && puppet.scene) || {};
      const lKey = LIGHTING_PRESETS[sc.lighting] ? sc.lighting : "studio";
      const lSpec = LIGHTING_PRESETS[lKey] || LIGHTING_PRESETS.studio;
      const inten = clamp(Number(sc.lightingIntensity ?? lSpec.intensity ?? 0), 0, 1.5);
      const active = lKey !== "studio" && inten > 0.01;
      rig.lightingG.setAttribute("opacity", active ? "1" : "0");
      rig.lightingG.setAttribute("data-lighting", lKey);
      rig.lightRimEl.setAttribute("stroke", lSpec.rimColor || "#FFFFFF");
      rig.lightRimEl.setAttribute("opacity", active ? clamp((lSpec.rimAlpha || 0) * inten, 0, 0.92).toFixed(3) : "0");
      rig.lightTintEl.setAttribute("fill", lSpec.tintColor || "transparent");
      rig.lightTintEl.setAttribute("opacity", active ? clamp((lSpec.tintAlpha || 0) * inten, 0, 0.42).toFixed(3) : "0");
    }

    // 7. Phase 6 Item 19: Update 18-part pivot crosshair coordinates
    if (rig.pivotMarkers) {
      Object.keys(rig.pivotMarkers).forEach((pk) => {
        const pc = partsCfg[pk];
        if (pc && Number.isFinite(Number(pc.pivotX)) && Number.isFinite(Number(pc.pivotY))) {
          rig.pivotMarkers[pk].setAttribute("transform", `translate(${Number(pc.pivotX).toFixed(1)}, ${Number(pc.pivotY).toFixed(1)})`);
        }
      });
    }
  }

  function partOffset(puppet, key, defPx, defPy) {
    const p = (puppet && puppet.parts && puppet.parts[key]) || null;
    if (!p) return { x: 0, y: 0, rot: 0, sx: 1, sy: 1, px: defPx, py: defPy };
    return {
      x: Number(p.x) || 0,
      y: Number(p.y) || 0,
      rot: Number(p.rotation) || 0,
      sx: Number(p.scaleX ?? 1) || 1,
      sy: Number(p.scaleY ?? 1) || 1,
      px: Number(p.pivotX ?? defPx) || defPx,
      py: Number(p.pivotY ?? defPy) || defPy,
    };
  }

  function buildPartTransform(px, py, dx, dy, rotDeg, sx, sy) {
    return `translate(${(px + dx).toFixed(2)}, ${(py + dy).toFixed(2)}) rotate(${rotDeg.toFixed(2)}) scale(${sx.toFixed(4)}, ${sy.toFixed(4)}) translate(${(-px).toFixed(2)}, ${(-py).toFixed(2)})`;
  }

  /* ------------------------------------------------ Rig Controller */
  let _uidSeq = 0;

  function createMascotInstance(parent, cfg = {}) {
    _uidSeq += 1;
    const uid = _uidSeq;
    const side = String(cfg.side || "left").toLowerCase() === "right" ? "right" : "left";
    const scale = clamp(Number(cfg.scale ?? 1), 0.35, 1.8);
    const seed = String(cfg.seed || cfg._seed || "mascot-1");
    const duration = Math.max(1, Number(cfg.duration || 6));
    const fps = Number(cfg.fps || 30);

    const sayRaw = cfg.say || cfg.text || "";
    const dialogue = (cfg.dialogue && typeof cfg.dialogue === "object" && Array.isArray(cfg.dialogue.turns)) ? cfg.dialogue : null;
    const speakerId = cfg.speakerId || null;
    const scriptParsed = parseScriptTags(sayRaw, duration);

    // Viseme track: explicit track -> dialogue turn track -> synthesized deterministic fallback from clean say
    const track = (cfg.visemeTrack && Array.isArray(cfg.visemeTrack.frames) && cfg.visemeTrack.frames.length)
      ? cfg.visemeTrack
      : (dialogue && speakerId)
        ? buildDialogueVisemeTrack(dialogue, speakerId, fps, duration, seed)
        : buildTextVisemeTrack(sayRaw, fps, duration, seed);

    // Prosody track: explicit narration.prosody.json OR deterministic synthesis from viseme track
    const prosody = (cfg.prosodyTrack && Array.isArray(cfg.prosodyTrack.frames) && cfg.prosodyTrack.frames.length)
      ? cfg.prosodyTrack
      : synthesizeProsodyFromVisemes(track, seed);

    // Puppet Schema v2 configuration (fully backwards-compatible with legacy cfg.tone / mascot.tone)
    const legacyTone = cfg.tone || (cfg.mascot && cfg.mascot.tone) || null;
    const hydrateDeclarativePlugins = (pObj) => {
      if (!pObj || !pObj.plugins || typeof pObj.plugins !== "object") return;
      if (pObj.plugins.emotions && typeof pObj.plugins.emotions === "object") {
        Object.keys(pObj.plugins.emotions).forEach((k) => {
          registerEmotion(k, pObj.plugins.emotions[k]);
        });
      }
      if (pObj.plugins.gestures && typeof pObj.plugins.gestures === "object") {
        Object.keys(pObj.plugins.gestures).forEach((k) => {
          registerGesture(k, pObj.plugins.gestures[k]);
        });
      }
    };
    const rawPuppetIn = cfg.puppet || (cfg.mascot && cfg.mascot.puppet) || null;
    hydrateDeclarativePlugins(rawPuppetIn);
    let puppet = resolvePuppetConfig(rawPuppetIn, legacyTone);
    hydrateDeclarativePlugins(puppet);
    let tone = puppet.tone;

    const activePeaks = (prosody.peaks && prosody.peaks.length) ? prosody.peaks : track.peaks;
    const activePhrases = (prosody.phrases && prosody.phrases.length) ? prosody.phrases : track.phrases;
    const activePauses = prosody.pauses || [];

    // Inject dialogue turn expressions & gestures for this speakerId
    const effectiveCfg = Object.assign({}, cfg);
    if (dialogue && speakerId) {
      const turnExprs = [];
      const turnGestures = [];
      dialogue.turns.forEach((tr) => {
        if (tr.speaker === speakerId) {
          if (tr.expression && EXPRESSIONS[tr.expression]) {
            turnExprs.push({ t: tr.start, expression: tr.expression, blend: 0.28, intensity: puppet.emotionIntensity });
          }
          if (tr.gesture && GESTURES[tr.gesture]) {
            turnGestures.push({ t: tr.start + 0.12, gesture: tr.gesture, duration: 1.05, offset: 0, intensity: 1.0 });
          }
          const parsedTurn = parseScriptTags(tr.say || "", Math.max(0.5, tr.end - tr.start));
          parsedTurn.emotions.forEach((em) => turnExprs.push(Object.assign({}, em, { t: +(tr.start + em.t).toFixed(3) })));
          parsedTurn.gestures.forEach((gs) => turnGestures.push(Object.assign({}, gs, { t: +(tr.start + gs.t).toFixed(3) })));
        }
      });
      effectiveCfg.expression_timeline = (cfg.expression_timeline || []).concat(turnExprs);
      if (turnGestures.length) {
        puppet = Object.assign({}, puppet, { gestures: (puppet.gestures || []).concat(turnGestures) });
      }
    }

    let exprCues = normalizeExpressionTimeline(effectiveCfg, puppet, scriptParsed);
    let gestureCues = buildGestureTimeline(puppet, scriptParsed, activePeaks);
    let gazeCues = buildGazeTimeline(effectiveCfg, puppet, scriptParsed);
    let blinks = buildBlinkSchedule(seed, duration, activePeaks, activePhrases, activePauses, tone.blinkRate, exprCues);
    const saccades = buildSaccadeSchedule(seed, duration);
    let bakedSprings = bakeDeterministicSprings(track, prosody, puppet, exprCues, gazeCues, side, duration, fps, seed);

    // Live OBS microphone spring bank (never affects offline deterministic seek(t))
    let liveMode = false;
    let liveTime = 0;
    let livePhraseSec = 0;
    let livePeakSign = 1;
    let liveSprings = createSpringBank();

    let lastState = {
      t: 0,
      mouthOpen: 0,
      browY: 0,
      browRot: 0,
      headTilt: 0,
      headNodY: 0,
      chestBounceY: 0,
      wingAngle: 0,
      blink: 0,
      loudness: 0,
      db: -80,
      f0Hz: 0,
      pitchNorm: 0,
      pitchDelta: 0,
      emphasis: 0,
      isSpeaking: false,
      viseme: "rest",
      tonePreset: tone.preset,
      emotion: "neutral",
      emotionIntensity: puppet.emotionIntensity,
      gesture: null,
      gazeX: 0,
      gazeY: 0,
      crestOverlap: 0,
      featherJiggle: 0,
      wingFollow: 0,
      bodyScaleX: 1,
      bodyScaleY: 1,
      volumeProduct: 1,
      dampingRatio: +computeDampingRatio(puppet.spring).toFixed(3),
      puppetVersion: 2,
      liveMode: false,
    };

    const container = document.createElement("div");
    container.className = `mascot-rig-wrap mascot-side-${side}`;
    Object.assign(container.style, {
      position: "absolute",
      width: (460 * scale) + "px",
      height: (518 * scale) + "px",
      pointerEvents: "none",
      zIndex: String(cfg.zIndex ?? 28),
      transformOrigin: "50% 92%",
    });

    const stageW = Number(cfg.stageW || 1920);
    const stageH = Number(cfg.stageH || 1080);
    const boxW = 460 * scale;
    const boxH = 518 * scale;
    const posX = cfg.x != null && cfg.x !== ""
      ? Number(cfg.x)
      : (side === "right" ? stageW - boxW - 54 : 54);
    const posY = cfg.y != null && cfg.y !== ""
      ? Number(cfg.y)
      : (stageH - boxH - 22);
    container.style.left = Math.round(posX) + "px";
    container.style.top = Math.round(posY) + "px";

    const flipBox = document.createElement("div");
    Object.assign(flipBox.style, {
      width: "100%",
      height: "100%",
      transform: side === "left" ? "scaleX(-1)" : "none",
      transformOrigin: "50% 50%",
    });
    container.appendChild(flipBox);

    const rig = buildEagleSVG(flipBox, { uid });
    applyPuppetAppearance(rig, puppet);
    if (parent) parent.appendChild(container);

    const enterMode = String(cfg.enter || cfg.enter_anim || "slide-in").toLowerCase();
    const exitMode = String(cfg.exit || cfg.exit_anim || "none").toLowerCase();
    const showAccents = cfg.accents !== false;

    /* Shared rig DOM renderer used identically by deterministic seek(t) AND real-time live mic mode */
    function renderPose(t, expr, gest, dyn, lip, pro, sp, blinkVal) {
      const lim = puppet.limits || TONE_LIMITS;
      const curTone = dyn.tone;

      // 1. Enter & Exit animation (purely deterministic from t)
      let entX = 0, entY = 0, entScale = 1, entOpacity = 1;
      if (!liveMode && enterMode !== "none" && t < ACTING.enterDur) {
        const u = smootherstep(t / ACTING.enterDur);
        if (enterMode === "pop") {
          entScale = lerp(0.62, 1, u);
          entOpacity = smoothstep(t / (ACTING.enterDur * 0.55));
          entY = lerp(34, 0, u);
        } else if (enterMode === "fade") {
          entOpacity = u;
        } else if (enterMode === "drop") {
          entY = lerp(-120, 0, u);
          entOpacity = smoothstep(t / (ACTING.enterDur * 0.5));
        } else {
          const off = side === "left" ? -260 : 260;
          entX = lerp(off, 0, u);
          entOpacity = smoothstep(t / (ACTING.enterDur * 0.5));
        }
      }
      if (!liveMode && exitMode !== "none" && duration > ACTING.exitDur + 0.5 && t > duration - ACTING.exitDur) {
        const u = smootherstep((t - (duration - ACTING.exitDur)) / ACTING.exitDur);
        if (exitMode === "pop") {
          entScale *= lerp(1, 0.72, u);
          entOpacity *= 1 - u;
        } else if (exitMode === "fade") {
          entOpacity *= 1 - u;
        } else {
          const off = side === "left" ? -260 : 260;
          entX += lerp(0, off, u);
          entOpacity *= 1 - u;
        }
      }
      container.style.opacity = entOpacity.toFixed(3);

      // 2. Gesture modifiers (9 built-in gestures + Phase 6 Item 22 Plugin API gestures)
      let gestHeadTilt = 0;
      let gestHeadNodY = 0;
      let gestBodyLiftY = 0;
      let gestBrowBoost = 0;
      let gestEyeWide = 0;
      let gestWingExtra = 0;
      let gestCrestExtra = 0;
      const gName = gest ? gest.name : null;
      const gW = gest ? gest.weight : 0;
      const gP = gest ? gest.progress : 0;

      if (gName === "shrug") {
        gestBodyLiftY = -12 * gW;
        gestHeadTilt = 8 * gW;
        gestBrowBoost = -7 * gW;
      } else if (gName === "double-take") {
        // Snappy twin head-turn + brow pop + eye widen
        const pulse = Math.sin(gP * Math.PI * 2.5);
        gestHeadTilt = pulse * 14 * gW;
        gestHeadNodY = -Math.abs(pulse) * 6 * gW;
        gestBrowBoost = -11 * gW;
        gestEyeWide = 0.12 * gW;
      } else if (gName === "facepalm") {
        gestHeadNodY = 10 * gW;
        gestHeadTilt = -7 * gW;
      } else if (gName === "salute") {
        gestHeadNodY = -4 * gW;
        gestHeadTilt = 3 * gW;
      } else if (gName === "point" || gName === "thumbs-up") {
        gestHeadTilt = -4 * gW;
      } else if (gName === "clap") {
        gestBodyLiftY = -Math.abs(Math.sin(gP * Math.PI * 4)) * 6 * gW;
      } else if (gName && gW > 0.01) {
        const gSpec = getGestureSpec(gName, puppet);
        if (gSpec) {
          let mod = gSpec;
          if (typeof gSpec.evaluate === "function") {
            const dynMod = gSpec.evaluate({ progress: gP, weight: gW, intensity: gest.intensity || 1, t });
            if (dynMod && typeof dynMod === "object") mod = dynMod;
          }
          gestHeadTilt = clamp(Number(mod.headTilt || 0) * gW, -24, 24);
          gestHeadNodY = clamp(Number(mod.headNod || 0) * gW, -20, 20);
          gestBodyLiftY = clamp(Number(mod.bodyBounce || 0) * gW, -16, 16);
          gestBrowBoost = clamp(Number(mod.browLift || 0) * gW, -18, 18);
          gestWingExtra = clamp(Number(mod.wingAngle || mod.wingLRot || 0) * gW, -32, 32);
          gestCrestExtra = clamp(Number(mod.crestTilt || 0) * gW, -20, 20);
        }
      }

      // 3. Idle breathing + micro-sway + chest bounce + Volume-Preserving Squash & Stretch (Phase 2 Item 8)
      const breathePhase = (t / ACTING.breathePeriod) * Math.PI * 2;
      const idleScale = clamp(sp.idleWeight * curTone.idleSway, 0, 2);
      const breatheY = Math.sin(breathePhase) * ACTING.breatheAmpY * (0.45 + 0.55 * idleScale);
      const breatheScaleY = 1 + Math.sin(breathePhase - 0.5) * ACTING.breatheScale * (0.5 + 0.5 * idleScale);
      const microSwayX = Math.sin(t * 0.92) * 2.8 * idleScale;
      const microSwayDeg = clamp(
        (Math.sin(t * 0.85) * 1.45 + Math.sin(t * 1.63 + 0.9) * 0.65) * idleScale,
        -lim.idleSwayDegMax,
        lim.idleSwayDegMax,
      );

      const chestBounceY = clamp(-sp.chestBounceY, lim.chestBounceMin, lim.chestBounceMax);
      const squashAmt = clamp(sp.chestSquash, 0, lim.chestSquashMax);
      const preserveVol = !puppet.secondary || puppet.secondary.squashPreserveVolume !== false;
      const squashY = clamp(breatheScaleY - squashAmt * 0.68, 0.88, 1.12);
      const squashX = preserveVol ? (1 / squashY) : (1 + squashAmt * 0.58);

      const bodyPo = partOffset(puppet, "body", 320, 540);
      const bodyScaleX = squashX * entScale * bodyPo.sx;
      const bodyScaleY = squashY * entScale * bodyPo.sy;

      rig.rootG.setAttribute(
        "transform",
        `translate(${(entX + microSwayX).toFixed(2)}, ${entY.toFixed(2)})`
      );
      rig.bodyG.setAttribute(
        "transform",
        buildPartTransform(bodyPo.px, bodyPo.py, bodyPo.x, bodyPo.y + breatheY + chestBounceY + gestBodyLiftY, bodyPo.rot, bodyScaleX, bodyScaleY)
      );

      // Legs custom part transform
      const legsPo = partOffset(puppet, "legs", 320, 614);
      rig.legsG.setAttribute("transform", buildPartTransform(legsPo.px, legsPo.py, legsPo.x, legsPo.y, legsPo.rot, legsPo.sx, legsPo.sy));

      // Secondary feather jiggle on neck ruff
      const fj = sp.featherJiggle || 0;
      rig.neckRuffG.setAttribute("transform", `translate(320, 355) rotate(${(fj * 0.75).toFixed(2)}) translate(-320, -355)`);

      // 4. Head tilt & nod on emphasis peaks + expression + gesture + dialogue listener reaction + part offset
      const dlgState = evaluateDialogueAt(dialogue, speakerId, t);
      const headPo = partOffset(puppet, "head", 320, 312);
      const speechWave = (pro.is_speaking && !dlgState.isListening) ? Math.sin(t * 9.5) * (0.35 + pro.loudness * 0.55) * 1.4 : 0;
      const headNodY = clamp(sp.headNodY + speechWave + (expr.headPitch || 0) + gestHeadNodY + (dlgState.nodY || 0), lim.headNodMin - 10, lim.headNodMax + 12);
      const headTilt = clamp(sp.headTilt + microSwayDeg + (expr.headTilt || 0) + gestHeadTilt + (dlgState.tilt || 0), lim.headTiltMin - 12, lim.headTiltMax + 12);
      rig.headG.setAttribute(
        "transform",
        buildPartTransform(headPo.px, headPo.py, headPo.x, headPo.y + headNodY, headTilt + headPo.rot, headPo.sx, headPo.sy)
      );

      // 5. Three-stripe wing crest & tail with secondary overlap & feather jiggle (Phase 2 Item 8)
      const crestPo = partOffset(puppet, "crest", 404, 390);
      const tailPo = partOffset(puppet, "tail", 320, 510);
      const wingFlare = clamp(
        pro.emphasis * 6.5 * curTone.wingGain + Math.sin(breathePhase) * 2.2 + (expr.crestTilt || 0) * 0.55 + (sp.crestOverlap || 0) * 0.75 + fj * 0.45 + gestCrestExtra,
        -22,
        22,
      );
      rig.crestWingG.setAttribute("transform", buildPartTransform(crestPo.px, crestPo.py, crestPo.x, crestPo.y, wingFlare + crestPo.rot, crestPo.sx, crestPo.sy));
      rig.tailG.setAttribute("transform", buildPartTransform(tailPo.px, tailPo.py, tailPo.x, tailPo.y, -wingFlare * 0.45 + fj * 0.5 + tailPo.rot, tailPo.sx, tailPo.sy));

      // 6. Wing gestures (9 built-in + custom plugin gestures + long emphasis phrases + wing follow-through)
      const isSpecialProp = gW > 0.08 && (gName === "point" || gName === "thumbs-up" || gName === "facepalm" || gName === "salute" || gName === "clap");
      const wantThink = !isSpecialProp && (gName === "chin-scratch" && gW > 0.08 || expr.wingPose === "thinking");
      const wantShrug = !isSpecialProp && gName === "shrug" && gW > 0.08;
      const wantCrossForce = !isSpecialProp && gName === "wing-cross" && gW > 0.08;
      const wantOpen = !isSpecialProp && !wantThink && !wantCrossForce && (wantShrug || Math.abs(gestWingExtra) > 0.5 || expr.wingPose === "open" || expr.wingPose === "alert" || sp.wingEnergy > 0.22);

      rig.armsCrossedG.setAttribute("opacity", (isSpecialProp || wantThink || wantOpen) ? "0" : "1");
      rig.wingThinkG.setAttribute("opacity", wantThink ? "1" : "0");
      rig.wingsOpenG.setAttribute("opacity", wantOpen ? "1" : "0");

      rig.gestPointG.setAttribute("opacity", (gName === "point" && gW > 0.08) ? gW.toFixed(2) : "0");
      rig.gestThumbG.setAttribute("opacity", (gName === "thumbs-up" && gW > 0.08) ? gW.toFixed(2) : "0");
      rig.gestFacepalmG.setAttribute("opacity", (gName === "facepalm" && gW > 0.08) ? gW.toFixed(2) : "0");
      rig.gestSaluteG.setAttribute("opacity", (gName === "salute" && gW > 0.08) ? gW.toFixed(2) : "0");
      rig.gestClapG.setAttribute("opacity", (gName === "clap" && gW > 0.08) ? gW.toFixed(2) : "0");
      if (gName === "clap" && gW > 0.08) {
        const clapShift = Math.sin(gP * Math.PI * 6) * 14 * gW;
        rig.gestClapL.setAttribute("transform", `translate(${clapShift.toFixed(2)}, 0)`);
        rig.gestClapR.setAttribute("transform", `translate(${(-clapShift).toFixed(2)}, 0)`);
      }

      let wingAngle = 0;
      const wingLPo = partOffset(puppet, "wing_l", 206, 372);
      const wingRPo = partOffset(puppet, "wing_r", 434, 372);
      if (wantOpen) {
        const gestureAmp = Math.max(0.3, sp.wingEnergy) * (6 + pro.loudness * 12);
        const followLag = (sp.wingFollow || 0) * 0.42;
        const shrugBoost = wantShrug ? (-18 * gW) : 0;
        wingAngle = clamp(
          Math.sin(t * 6.4) * gestureAmp + followLag + shrugBoost + gestWingExtra + (expr.wingPose === "alert" ? -12 : 0),
          lim.wingAngleMin,
          lim.wingAngleMax,
        );
        rig.wingL.setAttribute("transform", buildPartTransform(wingLPo.px, wingLPo.py, wingLPo.x, wingLPo.y, -wingAngle + wingLPo.rot, wingLPo.sx, wingLPo.sy));
        rig.wingR.setAttribute("transform", buildPartTransform(wingRPo.px, wingRPo.py, wingRPo.x, wingRPo.y, wingAngle + wingRPo.rot, wingRPo.sx, wingRPo.sy));
      } else {
        rig.wingL.setAttribute("transform", buildPartTransform(wingLPo.px, wingLPo.py, wingLPo.x, wingLPo.y, wingLPo.rot, wingLPo.sx, wingLPo.sy));
        rig.wingR.setAttribute("transform", buildPartTransform(wingRPo.px, wingRPo.py, wingRPo.x, wingRPo.y, wingRPo.rot, wingRPo.sx, wingRPo.sy));
      }

      // 7. Eyebrows: pitch + emphasis + expression + gesture + dialogue listener reaction + part offsets
      const browLPo = partOffset(puppet, "brow_l", 262, 150);
      const browRPo = partOffset(puppet, "brow_r", 378, 150);
      const browLY = clamp(expr.browLY + sp.browY + gestBrowBoost + (dlgState.browOffset || 0), -28, 16);
      const browRY = clamp(expr.browRY + sp.browY + gestBrowBoost + (dlgState.browOffset || 0), -28, 16);
      const browLRot = clamp(expr.browLRot + sp.browRot, -32, 34);
      const browRRot = clamp(expr.browRRot - sp.browRot, -34, 32);
      rig.browL.setAttribute("transform", buildPartTransform(browLPo.px, browLPo.py, browLPo.x, browLPo.y + browLY, browLRot + browLPo.rot, browLPo.sx, browLPo.sy));
      rig.browR.setAttribute("transform", buildPartTransform(browRPo.px, browRPo.py, browRPo.x, browRPo.y + browRY, browRRot + browRPo.rot, browRPo.sx, browRPo.sy));

      // 8. Eyes: smooth pursuit gaze + scaled saccades + blinks + smug crescent lids + part offsets
      let sacDx = 0, sacDy = 0;
      for (let i = 0; i < saccades.length; i += 1) {
        if (saccades[i].t <= t) {
          const prev = saccades[Math.max(0, i - 1)];
          const dt = t - saccades[i].t;
          const u = smoothstep(dt / 0.08);
          sacDx = lerp(prev.dx, saccades[i].dx, u);
          sacDy = lerp(prev.dy, saccades[i].dy, u);
        } else break;
      }
      const sacScale = puppet.gaze ? clamp(Number(puppet.gaze.saccadeScale ?? 1.0), 0, 2.0) : 1.0;
      const listenerLookBias = dlgState.isListening ? resolveLookAtOffset("other", expr.name, side) : null;
      const baseGazeX = listenerLookBias ? listenerLookBias.x : (sp.gazeX || 0);
      const baseGazeY = listenerLookBias ? listenerLookBias.y : (sp.gazeY || 0);
      const pupilDx = clamp(baseGazeX + sacDx * 0.55 * sacScale, -13, 13);
      const pupilDy = clamp(baseGazeY + sacDy * 0.55 * sacScale, -10, 10);

      const pupilLPo = partOffset(puppet, "pupil_l", 268, 186);
      const pupilRPo = partOffset(puppet, "pupil_r", 372, 186);
      const fmtPupilTf = (po) => (
        (po.rot === 0 && po.sx === 1 && po.sy === 1)
          ? `translate(${(pupilDx + po.x).toFixed(2)}, ${(pupilDy + po.y).toFixed(2)})`
          : buildPartTransform(po.px, po.py, pupilDx + po.x, pupilDy + po.y, po.rot, po.sx, po.sy)
      );
      rig.eyeL.pupilG.setAttribute("transform", fmtPupilTf(pupilLPo));
      rig.eyeR.pupilG.setAttribute("transform", fmtPupilTf(pupilRPo));

      // Subtle pupil dilation driven by emotion + emphasis for lifelike soulful eyes
      const dilGain = puppet.secondary ? clamp(Number(puppet.secondary.pupilDilation ?? 0.65), 0, 2.0) : 0.65;
      const baseDil = (expr.name === "happy" || expr.name === "surprised" || expr.name === "proud")
        ? 0.08
        : (expr.name === "angry" || expr.name === "shocked" || expr.name === "scared")
          ? -0.10
          : 0.0;
      const pScale = clamp(1 + (baseDil + pro.emphasis * 0.04) * dilGain, 0.84, 1.14);
      if (rig.eyeL.pupilInner && rig.eyeR.pupilInner) {
        rig.eyeL.pupilInner.setAttribute("transform", `translate(${rig.eyeL.cx}, ${rig.eyeL.cy + 2}) scale(${pScale.toFixed(3)}) translate(${-rig.eyeL.cx}, ${-(rig.eyeL.cy + 2)})`);
        rig.eyeR.pupilInner.setAttribute("transform", `translate(${rig.eyeR.cx}, ${rig.eyeR.cy + 2}) scale(${pScale.toFixed(3)}) translate(${-rig.eyeR.cx}, ${-(rig.eyeR.cy + 2)})`);
      }

      // Soft warm cheek blush + smiling cheek puffs modulated by emotion & warm speaking energy
      if (rig.cheekBlushL && rig.cheekBlushR) {
        const blushMap = { embarrassed: 0.76, happy: 0.54, proud: 0.40, smug: 0.28, surprised: 0.28, neutral: 0.22, thinking: 0.16 };
        const speakWarmth = (!dlgState.isListening && (pro.is_speaking || lip.is_speech)) ? 0.08 : 0;
        const blushOp = clamp(((blushMap[expr.name] ?? 0.10) + speakWarmth) * clamp(expr.intensity ?? 1, 0.3, 1.25), 0, 0.84);
        rig.cheekBlushL.setAttribute("opacity", blushOp.toFixed(2));
        rig.cheekBlushR.setAttribute("opacity", blushOp.toFixed(2));
      }
      if (rig.smileCheekL && rig.smileCheekR) {
        const isWarmExpr = expr.name === "happy" || expr.name === "proud" || expr.name === "smug";
        const cheekSmileOp = clamp(
          (isWarmExpr ? 0.62 : 0) + (expr.beakSmile > 0.25 ? expr.beakSmile * 0.26 : 0) + (lip.viseme === "e_teeth" ? 0.24 : 0),
          0,
          0.78,
        );
        const cheekLiftY = -cheekSmileOp * 3.5;
        rig.smileCheekL.setAttribute("opacity", cheekSmileOp.toFixed(2));
        rig.smileCheekR.setAttribute("opacity", cheekSmileOp.toFixed(2));
        rig.smileCheekL.setAttribute("transform", `translate(0, ${cheekLiftY.toFixed(2)})`);
        rig.smileCheekR.setAttribute("transform", `translate(0, ${cheekLiftY.toFixed(2)})`);
      }

      const effectiveBlink = Math.max(blinkVal, expr.smugArc > 0.65 ? expr.smugArc : 0);
      const upperClose = clamp(Math.max(expr.upperLid, effectiveBlink), 0, 1);
      const lowerClose = clamp(Math.max(expr.lowerLid, effectiveBlink * 0.45), 0, 1);

      const lidAngle = (expr.name === "angry" || expr.name === "determined") && blinkVal < 0.35
        ? 11 * clamp(expr.intensity ?? 1, 0.3, 1.2)
        : (expr.name === "sad" || expr.name === "worried" || expr.name === "embarrassed") && blinkVal < 0.35
          ? -9 * clamp(expr.intensity ?? 1, 0.3, 1.2)
          : 0;

      const updateEyeLids = (eye, eyePartKey, lidPartKey, sideSign) => {
        const epo = partOffset(puppet, eyePartKey, eye.cx, eye.cy);
        const lpo = partOffset(puppet, lidPartKey, eye.cx, eye.cy);
        // Resting upperLid bottom edge sits cleanly above sclera (cy - 48) so neutral/happy eyes are 100% bright and open!
        const topSlide = upperClose * 92;
        const botSlide = -lowerClose * 42;
        eye.upperLid.setAttribute("y", (eye.cy - 136 + topSlide).toFixed(2));
        eye.upperLid.setAttribute("transform", lidAngle ? `rotate(${(lidAngle * sideSign).toFixed(2)} ${eye.cx} ${eye.cy})` : "");
        eye.lowerLid.setAttribute("y", (eye.cy + 45 + botSlide).toFixed(2));
        eye.lidG.setAttribute("transform", buildPartTransform(lpo.px, lpo.py, lpo.x, lpo.y, lpo.rot, lpo.sx, lpo.sy));
        const showHappy = expr.smugArc > 0.6 && blinkVal < 0.5 ? (expr.smugArc - 0.6) * 2.5 : 0;
        eye.happyArc.setAttribute("opacity", clamp(showHappy, 0, 1).toFixed(2));
        eye.eyeWrap.setAttribute(
          "transform",
          buildPartTransform(epo.px, epo.py, epo.x, epo.y, epo.rot, (expr.eyeScaleX + gestEyeWide) * epo.sx, (expr.eyeScaleY + gestEyeWide) * epo.sy)
        );
      };
      updateEyeLids(rig.eyeL, "eye_l", "lid_l", 1);
      updateEyeLids(rig.eyeR, "eye_r", "lid_r", -1);

      // 9. Anatomically Accurate 4-Layer Hinged Beak Lip-Sync (8 Distinct Visemes + Smooth Coarticulation!)
      const isBilabial = lip.viseme === "closed" || lip.viseme === "rest";
      const rawJaw = (pro.is_speaking || lip.is_speech) && !isBilabial
        ? clamp(sp.mouthOpen, 0, 1)
        : (isBilabial ? 0 : (sp.mouthOpen > 0.045 ? sp.mouthOpen : 0));
      const effectiveJawOpen = dlgState.isListening ? 0 : rawJaw;

      // Smooth spring-driven mouth width, upper hinge lift & lower lip tuck (with subtle viseme sculpting)
      const spWidth = sp.mouthWidth != null ? sp.mouthWidth : (lip.widthScale ?? 1.0);
      const spUpperLift = sp.upperLift != null ? sp.upperLift : (lip.upperLift || 0);
      const spLipTuck = sp.lipTuck != null ? sp.lipTuck : (lip.lipTuck || 0);
      const wScale = dlgState.isListening ? 1.0 : clamp(spWidth, 0.68, 1.24);
      const isRoundO = !dlgState.isListening && (lip.viseme === "round_o" || wScale < 0.84);
      const isSmileE = !dlgState.isListening && (lip.viseme === "e_teeth" || wScale > 1.10);
      const isFV = !dlgState.isListening && (lip.viseme === "f_v" || spLipTuck > 0.45);
      const isPressedClosed = !dlgState.isListening && lip.viseme === "closed" && (pro.is_speaking || lip.is_speech);

      const smileLift = (expr.beakSmile || 0) * 6.5 + (isSmileE ? 4.5 : 0) - (isRoundO ? 2.5 : 0);
      const jawDropPx = effectiveJawOpen * 52;
      const upperLiftPx = dlgState.isListening
        ? 0
        : isPressedClosed
          ? 2.2
          : -(Math.max(0, spUpperLift) * 6.2 + effectiveJawOpen * 4.5);

      const uBeakPo = partOffset(puppet, "beak_upper", 320, 212);
      const lBeakPo = partOffset(puppet, "beak_lower", 320, 256);

      // Horizontal beak width: lower beak & cavity flex dramatically (0.72..1.18), while upper beak bone stays structurally solid (0.88..1.08)!
      const upperWidthRel = clamp(lerp(1.0, wScale, 0.44) / Math.max(0.5, wScale), 0.84, 1.24);
      rig.beakG.setAttribute("transform", `translate(320, 256) scale(${wScale.toFixed(3)}, 1) translate(-320, -256)`);

      // Upper Beak hinges symmetrically upward (vertical lift + subtle foreshortening + solid bone width preservation!)
      const upperForeshorten = clamp(1 - effectiveJawOpen * 0.065 - Math.max(0, spUpperLift) * 0.04, 0.88, 1.04);
      rig.upperBeakG.setAttribute(
        "transform",
        buildPartTransform(
          uBeakPo.px, uBeakPo.py,
          uBeakPo.x, uBeakPo.y + upperLiftPx - smileLift * 0.18,
          uBeakPo.rot,
          uBeakPo.sx * upperWidthRel, uBeakPo.sy * upperForeshorten,
        )
      );

      // Dynamic sculpted upper beak bottom contour (warm smile corners, rounded O arch, or crisp bilabial press)
      const uCornerY = 253 - clamp(smileLift * 0.65, -4, 7) + (isPressedClosed ? 2.6 : 0) + (isRoundO ? 2.0 : 0);
      const uTipY = 282 - clamp(smileLift * 0.2, -3, 3) - (isRoundO ? 3.5 : 0) + (isPressedClosed ? 2.4 : 0);
      const uMidY = 264 - clamp(smileLift * 0.45, -3, 5) + (isPressedClosed ? 2.2 : 0);
      const uD = `M 275,${uCornerY.toFixed(1)} C 279,217 300,206 320,206 C 340,206 361,217 365,${uCornerY.toFixed(1)} C 351,${uMidY.toFixed(1)} 335,${(uTipY - 11).toFixed(1)} 320,${uTipY.toFixed(1)} C 305,${(uTipY - 11).toFixed(1)} 289,${uMidY.toFixed(1)} 275,${uCornerY.toFixed(1)} Z`;
      if (rig.upperBeakPath) rig.upperBeakPath.setAttribute("d", uD);
      if (rig.upperBeakGlossPath) rig.upperBeakGlossPath.setAttribute("d", uD);
      if (rig.beakSmileDimples) {
        const dimpOp = clamp(0.28 + (expr.beakSmile || 0) * 0.45 + (isSmileE ? 0.35 : 0) - effectiveJawOpen * 0.25, 0, 0.85);
        rig.beakSmileDimples.setAttribute("opacity", dimpOp.toFixed(2));
      }

      // Layer 1 (BACK): Golden Lower Mandible Shell — stays anchored at beak corners, expands smoothly into a U-cup!
      const tuckPx = isFV ? clamp(spLipTuck, 0.55, 1) * 12.5 : spLipTuck * 5.0;
      const lowerShiftY = jawDropPx * 0.10 - tuckPx * 0.22;
      const lCornerLeftX = 280 + tuckPx * 0.60 + (isRoundO ? 4 : 0);
      const lCornerRightX = 360 - tuckPx * 0.60 - (isRoundO ? 4 : 0);
      const lCornerY = 252 - clamp(smileLift * 0.55, -3, 6) + (isPressedClosed ? 2.4 : 0);
      const lBottomY = isFV
        ? (286 + Math.min(12, jawDropPx * 0.55))
        : ((isPressedClosed ? 287 : 289) + jawDropPx - tuckPx * 0.6);
      const lSideInset = (isRoundO ? 2 : 7) + effectiveJawOpen * 5 + tuckPx * 0.55;
      const lCornerLocalY = lCornerY - lowerShiftY;
      const lBottomLocalY = lBottomY - lowerShiftY;
      const lCtrlY = lCornerLocalY + (lBottomLocalY - lCornerLocalY) * (isRoundO ? 0.78 : 0.64);
      const lLowCtrlY = lBottomLocalY - (isRoundO ? 1.5 : 4.5);
      const lowerD = `M ${lCornerLeftX.toFixed(1)},${lCornerLocalY.toFixed(1)} C ${(lCornerLeftX + 1).toFixed(1)},${lCtrlY.toFixed(1)} ${(lCornerLeftX + lSideInset).toFixed(1)},${lLowCtrlY.toFixed(1)} 320,${lBottomLocalY.toFixed(1)} C ${(lCornerRightX - lSideInset).toFixed(1)},${lLowCtrlY.toFixed(1)} ${(lCornerRightX - 1).toFixed(1)},${lCtrlY.toFixed(1)} ${lCornerRightX.toFixed(1)},${lCornerLocalY.toFixed(1)} Z`;

      rig.lowerBeakG.setAttribute(
        "transform",
        buildPartTransform(lBeakPo.px, lBeakPo.py, lBeakPo.x, lBeakPo.y + lowerShiftY, lBeakPo.rot, lBeakPo.sx, (1 + effectiveJawOpen * 0.03) * lBeakPo.sy)
      );
      rig.lowerBeakPath.setAttribute("d", lowerD);
      if (rig.lowerBeakGlossPath) rig.lowerBeakGlossPath.setAttribute("d", lowerD);

      // Layer 2 (MIDDLE, ON TOP OF lowerBeakG, BEHIND upperBeakG): Inset Dark Velvet Mouth Cavity!
      // Inset ~8px inside lowerBeakPath so a crisp golden lower beak rim ALWAYS visibly cups the mouth!
      const cavOpenVisible = effectiveJawOpen > 0.045;
      const cavTopY = lCornerY + 2;
      const cavBottomY = Math.max(cavTopY + 8, lBottomY - (isFV ? 8.5 : 10.5));
      const cavLeftX = lCornerLeftX + 7.5;
      const cavRightX = lCornerRightX - 7.5;
      const cavSideInset = Math.max(1, lSideInset + 2.5);
      const cavCtrlY = cavTopY + (cavBottomY - cavTopY) * (isRoundO ? 0.76 : 0.62);
      const cavD = `M ${cavLeftX.toFixed(1)},${cavTopY.toFixed(1)} Q 320,${(cavTopY - 8).toFixed(1)} ${cavRightX.toFixed(1)},${cavTopY.toFixed(1)} C ${(cavRightX - 1).toFixed(1)},${cavCtrlY.toFixed(1)} ${(cavRightX - cavSideInset).toFixed(1)},${(cavBottomY - 2).toFixed(1)} 320,${cavBottomY.toFixed(1)} C ${(cavLeftX + cavSideInset).toFixed(1)},${(cavBottomY - 2).toFixed(1)} ${(cavLeftX + 1).toFixed(1)},${cavCtrlY.toFixed(1)} ${cavLeftX.toFixed(1)},${cavTopY.toFixed(1)} Z`;

      rig.mouthBg.setAttribute("d", cavD);
      rig.mouthClipPath.setAttribute("d", cavD);
      if (rig.mouthDepthEl) rig.mouthDepthEl.setAttribute("d", cavD);
      if (rig.mouthInnerOutline) rig.mouthInnerOutline.setAttribute("d", cavD);
      rig.mouthCavG.setAttribute("opacity", cavOpenVisible ? "1" : "0");

      // Arched rosy-coral bird tongue dynamically fitted inside bottom half of cavity
      const tongueVisible = cavOpenVisible && !isFV;
      const tongueOp = tongueVisible ? clamp(Math.max(lip.tongue, effectiveJawOpen * 0.85), 0, 1) : 0;
      const tTopY = cavBottomY - Math.min(24, 9 + effectiveJawOpen * 16);
      const tBotY = cavBottomY + 6;
      const tHalfW = isRoundO ? 20 : 28;
      const tD = `M ${(320 - tHalfW).toFixed(1)},${tBotY.toFixed(1)} C ${(320 - tHalfW + 5).toFixed(1)},${tTopY.toFixed(1)} ${(320 - 6).toFixed(1)},${(tTopY - 2).toFixed(1)} 320,${(tTopY + 4).toFixed(1)} C ${(320 + 6).toFixed(1)},${(tTopY - 2).toFixed(1)} ${(320 + tHalfW - 5).toFixed(1)},${tTopY.toFixed(1)} ${(320 + tHalfW).toFixed(1)},${tBotY.toFixed(1)} Q 320,${(tBotY + 12).toFixed(1)} ${(320 - tHalfW).toFixed(1)},${tBotY.toFixed(1)} Z`;
      if (rig.tonguePath) rig.tonguePath.setAttribute("d", tD);
      if (rig.tongueShadePath) rig.tongueShadePath.setAttribute("d", tD);
      if (rig.tongueHiPath) rig.tongueHiPath.setAttribute("d", `M ${(320 - tHalfW * 0.52).toFixed(1)},${(tTopY + 8).toFixed(1)} Q 320,${(tTopY + 3).toFixed(1)} ${(320 + tHalfW * 0.52).toFixed(1)},${(tTopY + 8).toFixed(1)}`);
      rig.tongueEl.setAttribute("opacity", tongueOp.toFixed(2));
      rig.tongueEl.setAttribute("transform", "");

      // Stylized sleek upper inner-beak palate highlight strip on e_teeth / f_v (clean cartoon polish)
      const teethOp = cavOpenVisible ? clamp(isFV ? Math.max(0.84, lip.teeth) : lip.teeth * 0.84, 0, 0.90) : 0;
      const teethTopY = isFV ? (uTipY - 12 + upperLiftPx) : Math.max(cavTopY + 6, uTipY - 12 + upperLiftPx);
      const teethBotY = teethTopY + (isFV ? 12 : 11);
      rig.teethEl.setAttribute(
        "d",
        `M 290,${teethTopY.toFixed(1)} Q 320,${(teethTopY + 10).toFixed(1)} 350,${teethTopY.toFixed(1)} L 345,${teethBotY.toFixed(1)} Q 320,${(teethBotY + 9).toFixed(1)} 295,${teethBotY.toFixed(1)} Z`
      );
      rig.teethEl.setAttribute("opacity", teethOp.toFixed(2));
      rig.teethEl.setAttribute("transform", "");

      // Keep under-beak soft shadow grounded dynamically beneath lower mandible
      if (rig.beakShadowEl) {
        rig.beakShadowEl.setAttribute("cy", (lBottomY + 5).toFixed(1));
        rig.beakShadowEl.setAttribute("rx", (34 * wScale).toFixed(1));
        rig.beakShadowEl.setAttribute("ry", (10 + effectiveJawOpen * 3.5).toFixed(1));
      }

      // Accessories custom part transform + Phase 4 Item 13 timed accessory swap at time t
      const activeAccList = evaluateAccessoriesAt(puppet, scriptParsed, t);
      if (rig.accessoryMap) {
        const activeAccSet = new Set(activeAccList);
        Object.keys(rig.accessoryMap).forEach((k) => {
          rig.accessoryMap[k].setAttribute("opacity", activeAccSet.has(k) ? "1" : "0");
        });
      }
      const accPo = partOffset(puppet, "accessories", 320, 200);
      rig.accessoriesG.setAttribute("transform", buildPartTransform(accPo.px, accPo.py, accPo.x, accPo.y, accPo.rot, accPo.sx, accPo.sy));

      // 10. Comic expression accents
      const acc = showAccents ? expr.accent : "none";
      const accStr = expr.accentStrength != null ? expr.accentStrength : 1;
      rig.accQuestion.setAttribute("opacity", acc === "question" ? accStr.toFixed(2) : "0");
      rig.accSweat.setAttribute("opacity", acc === "sweat" ? accStr.toFixed(2) : "0");
      rig.accShock.setAttribute("opacity", acc === "shock" ? accStr.toFixed(2) : "0");
      rig.accSparkle.setAttribute("opacity", acc === "sparkle" ? (accStr * (0.75 + 0.25 * Math.sin(t * 4))).toFixed(2) : "0");

      lastState = {
        t: +t.toFixed(4),
        character: puppet.character || "red_eagle",
        outfit: puppet.outfit || "default",
        skin: puppet.skin || "classic",
        activeAccessories: activeAccList,
        isListening: Boolean(dlgState.isListening),
        listenerReaction: dlgState.reaction || null,
        mouthOpen: +effectiveJawOpen.toFixed(4),
        mouthWidth: +wScale.toFixed(4),
        browY: +browLY.toFixed(3),
        browRot: +browLRot.toFixed(3),
        headTilt: +headTilt.toFixed(3),
        headNodY: +headNodY.toFixed(3),
        chestBounceY: +chestBounceY.toFixed(3),
        wingAngle: +wingAngle.toFixed(3),
        blink: +blinkVal.toFixed(3),
        loudness: +clamp(pro.loudness || 0, 0, 1).toFixed(4),
        db: +clamp(pro.db ?? -80, -80, 0).toFixed(2),
        f0Hz: +(pro.f0_hz || 0).toFixed(2),
        pitchNorm: +clamp(pro.pitch_norm || 0, -1, 1).toFixed(4),
        pitchDelta: +clamp(pro.pitch_delta || 0, -1, 1).toFixed(4),
        emphasis: +clamp(pro.emphasis || 0, 0, 1).toFixed(4),
        isSpeaking: Boolean(!dlgState.isListening && (pro.is_speaking || lip.is_speech)),
        viseme: dlgState.isListening ? "rest" : (lip.viseme || "rest"),
        tonePreset: curTone.preset,
        emotion: expr.name || "neutral",
        emotionIntensity: +(expr.intensity ?? dyn.emotionIntensity ?? 1).toFixed(3),
        gesture: gName || null,
        gazeX: +pupilDx.toFixed(3),
        gazeY: +pupilDy.toFixed(3),
        crestOverlap: +(sp.crestOverlap || 0).toFixed(3),
        featherJiggle: +(sp.featherJiggle || 0).toFixed(3),
        wingFollow: +(sp.wingFollow || 0).toFixed(3),
        bodyScaleX: +squashX.toFixed(5),
        bodyScaleY: +squashY.toFixed(5),
        volumeProduct: +(squashX * squashY).toFixed(5),
        dampingRatio: +computeDampingRatio(dyn.spring).toFixed(3),
        lighting: (puppet.scene && puppet.scene.lighting) || "studio",
        accent: acc,
        fps: currentFps,
        debugEnabled: Boolean(debugCfg.enabled),
        puppetVersion: 2,
        liveMode,
      };
      // Phase 6 Item 19: Deterministic Debug Overlay HUD & 18 Pivot Crosshairs
      updateDebugOverlay(t, lastState);
    }

    // Phase 5 Item 18: Deterministic Bounded Frame Cache & 60fps support
    let currentFps = Math.max(12, Math.min(120, Number((puppet.performance && puppet.performance.fps) || fps || 30)));
    let frameCacheEnabled = !puppet.performance || puppet.performance.frameCache !== false;
    let configVersion = 1;
    let lastRenderedKey = null;
    const FRAME_CACHE_MAX = 480;
    const frameCache = new Map();
    const cacheStats = { hits: 0, misses: 0, skippedDom: 0 };

    // Phase 6 Item 19: Debug Overlay DOM HUD (springs, viseme, prosody graphs, pivot points)
    let debugCfg = {
      enabled: Boolean(puppet.debug && puppet.debug.enabled),
      showPivots: !puppet.debug || puppet.debug.showPivots !== false,
      showGraphs: !puppet.debug || puppet.debug.showGraphs !== false,
    };
    const debugHudEl = document.createElement("div");
    debugHudEl.className = "mascot-debug-hud";
    Object.assign(debugHudEl.style, {
      position: "absolute",
      left: "8px",
      top: "8px",
      width: "228px",
      padding: "8px 10px",
      borderRadius: "10px",
      background: "rgba(9, 13, 24, 0.88)",
      border: "1px solid rgba(34, 211, 238, 0.55)",
      color: "#E2E8F0",
      fontFamily: "monospace",
      fontSize: "11px",
      lineHeight: "1.45",
      direction: "ltr",
      textAlign: "left",
      pointerEvents: "none",
      zIndex: "60",
      display: "none",
    });
    container.appendChild(debugHudEl);

    function syncDebugVisibility() {
      const on = Boolean(debugCfg.enabled);
      if (rig.debugPivotsG) {
        const pivOn = on && debugCfg.showPivots !== false;
        rig.debugPivotsG.setAttribute("opacity", pivOn ? "1" : "0");
        rig.debugPivotsG.setAttribute("display", pivOn ? "inline" : "none");
      }
      debugHudEl.style.display = (on && debugCfg.showGraphs !== false) ? "block" : "none";
      debugHudEl.setAttribute("data-debug-active", on ? "1" : "0");
    }

    function buildSparklinePoints(field, tCenter) {
      const pts = [];
      const count = 18;
      for (let i = 0; i < count; i += 1) {
        const dt = ((i / (count - 1)) - 0.5) * 1.8;
        const p = sampleProsodyAt(prosody, Math.max(0, tCenter + dt));
        let val = 0;
        if (field === "pitch") val = clamp((Number(p.pitch_norm) || 0) * 0.5 + 0.5, 0, 1);
        else if (field === "emphasis") val = clamp(Number(p.emphasis) || 0, 0, 1);
        else val = clamp(Number(p.loudness) || 0, 0, 1);
        const x = (i / (count - 1)) * 196;
        const y = 26 - val * 22;
        pts.push(`${x.toFixed(1)},${y.toFixed(1)}`);
      }
      return pts.join(" ");
    }

    function updateDebugOverlay(t, st) {
      syncDebugVisibility();
      if (!debugCfg.enabled || debugCfg.showGraphs === false) return;
      const loudPts = buildSparklinePoints("loudness", t);
      const pitchPts = buildSparklinePoints("pitch", t);
      const emphPts = buildSparklinePoints("emphasis", t);
      debugHudEl.innerHTML =
        `<div style="display:flex;justify-content:space-between;color:#22D3EE;font-weight:700;margin-bottom:4px">` +
          `<span>DEBUG · ${st.viseme}</span><span>${currentFps}fps · ζ=${st.dampingRatio}</span>` +
        `</div>` +
        `<div>t=${st.t}s | emo=${st.emotion} | gest=${st.gesture || "-"}</div>` +
        `<div>mouth=${st.mouthOpen} | brow=${st.browY} | tilt=${st.headTilt}°</div>` +
        `<div>nod=${st.headNodY} | chest=${st.chestBounceY} | wing=${st.wingAngle}°</div>` +
        `<div>loud=${st.loudness} | f0=${st.f0Hz}Hz | pivots=18 | cache=${frameCacheEnabled ? "ON" : "OFF"}</div>` +
        `<svg viewBox="0 0 200 30" width="204" height="30" style="display:block;margin-top:4px;background:rgba(15,23,42,0.85);border-radius:4px">` +
          `<polyline fill="none" stroke="#38BDF8" stroke-width="1.6" points="${loudPts}"/>` +
          `<polyline fill="none" stroke="#FBBF24" stroke-width="1.4" points="${pitchPts}"/>` +
          `<polyline fill="none" stroke="#F43F5E" stroke-width="1.3" points="${emphPts}"/>` +
          `<line x1="98" y1="0" x2="98" y2="30" stroke="rgba(255,255,255,0.45)" stroke-dasharray="2,2"/>` +
        `</svg>`;
    }

    function setDebugOverlay(opts) {
      if (typeof opts === "boolean") {
        debugCfg.enabled = opts;
      } else if (opts && typeof opts === "object") {
        if (opts.enabled !== undefined) debugCfg.enabled = Boolean(opts.enabled);
        if (opts.showPivots !== undefined) debugCfg.showPivots = Boolean(opts.showPivots);
        if (opts.showGraphs !== undefined) debugCfg.showGraphs = Boolean(opts.showGraphs);
      }
      lastRenderedKey = null;
      updateDebugOverlay(lastState.t || 0, lastState);
      return Object.assign({}, debugCfg);
    }

    function clearFrameCache() {
      frameCache.clear();
      lastRenderedKey = null;
    }

    function getCacheStats() {
      return {
        enabled: frameCacheEnabled,
        fps: currentFps,
        size: frameCache.size,
        hits: cacheStats.hits,
        misses: cacheStats.misses,
        skippedDom: cacheStats.skippedDom,
        version: configVersion,
      };
    }

    function setFps(nextFps) {
      const clamped = Math.max(12, Math.min(120, Math.round(Number(nextFps) || 30)));
      if (clamped !== currentFps) {
        currentFps = clamped;
        configVersion += 1;
        clearFrameCache();
        bakedSprings = bakeDeterministicSprings(track, prosody, puppet, exprCues, gazeCues, side, duration, currentFps, seed);
      }
      return currentFps;
    }

    /* 100% deterministic random-access frame evaluation at time t (seconds) with optional frame cache */
    function seek(tSec) {
      liveMode = false;
      const t = Math.max(0, Number(tSec) || 0);
      const qFrame = Math.round(t * currentFps);
      const cacheKey = `${configVersion}:${qFrame}`;

      if (frameCacheEnabled && lastRenderedKey === cacheKey && Math.abs(t - (lastState.t || 0)) < 1e-4) {
        cacheStats.hits += 1;
        cacheStats.skippedDom += 1;
        return lastState;
      }

      let pack = frameCacheEnabled ? frameCache.get(cacheKey) : null;
      if (pack && Math.abs(pack.t - t) < (0.5 / currentFps)) {
        cacheStats.hits += 1;
      } else {
        cacheStats.misses += 1;
        const dyn = evaluateToneAt(puppet, t);
        const lip = sampleTrackAt(track, t);
        const pro = sampleProsodyAt(prosody, t);
        const dlg = evaluateDialogueAt(dialogue, speakerId, t);
        let expr = evaluateExpressionAt(exprCues, t, dyn.emotionIntensity, puppet.autoEmotion ? pro : null, puppet);
        if (dlg.isListening && dlg.exprName && getEmotionSpec(dlg.exprName, puppet) && dlg.exprWeight > 0) {
          const reactSpec = getEmotionSpec(dlg.exprName, puppet);
          const w = dlg.exprWeight;
          expr = Object.assign({}, expr, {
            name: dlg.exprName,
            browLRot: lerp(expr.browLRot, reactSpec.browLRot, w),
            browRRot: lerp(expr.browRRot, reactSpec.browRRot, w),
            browLY: lerp(expr.browLY, reactSpec.browLY, w),
            browRY: lerp(expr.browRY, reactSpec.browRY, w),
            beakSmile: lerp(expr.beakSmile, reactSpec.beakSmile, w),
            upperLid: lerp(expr.upperLid, reactSpec.upperLid, w),
          });
        }
        const gest = evaluateGestureAt(gestureCues, t);
        const sp = sampleBakedSpring(bakedSprings, currentFps, t);
        const blink = evaluateBlinkAt(blinks, t);
        pack = { t, expr, gest, dyn, lip, pro, sp, blink };
        if (frameCacheEnabled) {
          if (frameCache.size >= FRAME_CACHE_MAX) {
            const firstKey = frameCache.keys().next().value;
            if (firstKey !== undefined) frameCache.delete(firstKey);
          }
          frameCache.set(cacheKey, pack);
        }
      }

      renderPose(t, pack.expr, pack.gest, pack.dyn, pack.lip, pack.pro, pack.sp, pack.blink);
      lastRenderedKey = cacheKey;
      return lastState;
    }

    let liveEmotionOverride = null;
    let liveEmotionIntensity = null;
    let liveGestureActive = null;

    function setLiveEmotion(name, intensity) {
      const key = sanitizePluginName(name);
      if (getEmotionSpec(key, puppet)) {
        liveEmotionOverride = key;
      } else if (name === null) {
        liveEmotionOverride = null;
      }
      if (intensity !== undefined && intensity !== null && Number.isFinite(Number(intensity))) {
        liveEmotionIntensity = clamp(Number(intensity), 0, 1.5);
      }
      if (liveMode) {
        return applyLiveVoice({ loudness: lastState.loudness || 0, isSpeaking: lastState.isSpeaking, pitchNorm: lastState.pitchNorm || 0, viseme: lastState.viseme || "rest" }, 1 / 60);
      }
      return lastState;
    }

    function triggerLiveGesture(name, opts = {}) {
      const key = sanitizePluginName(name);
      const gSpec = getGestureSpec(key, puppet);
      if (!gSpec) return null;
      const dur = clamp(Number(opts.duration) || gSpec.defaultDur || 1.1, 0.25, 4.0);
      const inten = clamp(Number(opts.intensity) || 1.0, 0.1, 1.5);
      liveGestureActive = {
        t: liveTime,
        gesture: key,
        duration: dur,
        offset: 0,
        intensity: inten,
      };
      if (liveMode) {
        return applyLiveVoice({ loudness: lastState.loudness || 0, isSpeaking: lastState.isSpeaking, pitchNorm: lastState.pitchNorm || 0, viseme: lastState.viseme || "rest" }, 1 / 60);
      }
      return liveGestureActive;
    }

    /* Real-time OBS microphone puppet step (uses identical mass-spring-damper & tone mapping) */
    function applyLiveVoice(sample = {}, dtSec = 1 / 60) {
      liveMode = true;
      lastRenderedKey = null;
      const dt = clamp(Number(dtSec) || (1 / 60), 0.004, 0.08);
      liveTime += dt;
      const loudness = clamp(Number(sample.loudness ?? sample.energy ?? 0), 0, 1);
      const isSpeaking = Boolean(sample.isSpeaking ?? (loudness >= 0.05));
      const pitchNorm = clamp(Number(sample.pitchNorm ?? sample.pitch_norm ?? 0), -1, 1);
      const pitchDelta = clamp(Number(sample.pitchDelta ?? sample.pitch_delta ?? 0), -1, 1);
      const emphasis = clamp(Number(sample.emphasis ?? (loudness > 0.58 ? (loudness - 0.4) * 1.4 : 0)), 0, 1);

      if (isSpeaking) {
        livePhraseSec += dt;
        if (emphasis > 0.65 && livePhraseSec > 0.35) livePeakSign = -livePeakSign;
      } else {
        livePhraseSec = 0;
      }

      const visName = VISEMES[sample.viseme] ? sample.viseme : (isSpeaking ? (loudness > 0.62 ? "wide" : loudness > 0.32 ? "open" : "small") : "rest");
      const vSpec = VISEMES[visName] || VISEMES.rest;
      const lip = {
        viseme: visName,
        energy: loudness,
        jawOpen: isSpeaking ? vSpec.jawOpen : 0,
        upperLift: isSpeaking ? vSpec.upperLift : 0,
        widthScale: vSpec.widthScale,
        teeth: vSpec.teeth,
        tongue: isSpeaking ? vSpec.tongue : 0,
        lipTuck: vSpec.lipTuck,
        stress: emphasis,
        is_speech: isSpeaking,
      };
      const pro = {
        rms: Number(sample.rms || loudness * 0.3),
        db: Number(sample.db ?? (loudness > 0.001 ? 20 * Math.log10(loudness * 0.3) : -80)),
        loudness,
        f0_hz: Number(sample.f0Hz ?? sample.f0_hz ?? 0),
        pitch_norm: pitchNorm,
        pitch_delta: pitchDelta,
        is_speaking: isSpeaking,
        is_pause: !isSpeaking,
        emphasis,
      };

      const dyn = evaluateToneAt(puppet, liveTime % Math.max(1, duration));
      const effIntensity = liveEmotionIntensity !== null ? liveEmotionIntensity : dyn.emotionIntensity;
      const activeExprCues = liveEmotionOverride
        ? [{ t: 0, expression: liveEmotionOverride, intensity: effIntensity, blend: 0.25 }]
        : exprCues;
      const expr = evaluateExpressionAt(activeExprCues, liveTime % Math.max(1, duration), effIntensity, puppet.autoEmotion && !liveEmotionOverride ? pro : null, puppet);

      let gest = null;
      if (liveGestureActive) {
        gest = evaluateGestureAt([liveGestureActive], liveTime);
        if (!gest && liveTime > liveGestureActive.t + liveGestureActive.duration) {
          liveGestureActive = null;
        }
      }
      if (!gest) {
        gest = evaluateGestureAt(gestureCues, liveTime % Math.max(1, duration));
      }

      const gazeName = evaluateGazeTargetAt(gazeCues, liveTime % Math.max(1, duration));
      const gazeTarget = resolveLookAtOffset(gazeName, expr.name, side);

      const inLongEmphasis = isSpeaking && livePhraseSec >= 0.85 && loudness > 0.3;
      const targets = computeToneTargets(lip, pro, dyn.tone, puppet.limits, inLongEmphasis, livePeakSign);
      const sp = stepSpringBank(liveSprings, targets, dyn.spring, puppet.limits, dt, gazeTarget, puppet.secondary, puppet.gaze ? puppet.gaze.smoothPursuit : 10);
      const blink = evaluateBlinkAt(blinks, liveTime % Math.max(8, duration));
      renderPose(liveTime, expr, gest, dyn, lip, pro, sp, blink);
      return lastState;
    }

    function rebakeAll() {
      configVersion += 1;
      clearFrameCache();
      hydrateDeclarativePlugins(puppet);
      tone = puppet.tone;
      if (puppet.performance) {
        if (Number(puppet.performance.fps) >= 50) currentFps = 60;
        else if (Number(puppet.performance.fps) >= 12) currentFps = Math.round(Number(puppet.performance.fps));
        frameCacheEnabled = puppet.performance.frameCache !== false;
      }
      if (puppet.debug) {
        debugCfg = {
          enabled: Boolean(puppet.debug.enabled),
          showPivots: puppet.debug.showPivots !== false,
          showGraphs: puppet.debug.showGraphs !== false,
        };
      }
      exprCues = normalizeExpressionTimeline(cfg, puppet, scriptParsed);
      gestureCues = buildGestureTimeline(puppet, scriptParsed, activePeaks);
      gazeCues = buildGazeTimeline(cfg, puppet, scriptParsed);
      blinks = buildBlinkSchedule(seed, duration, activePeaks, activePhrases, activePauses, tone.blinkRate, exprCues);
      bakedSprings = bakeDeterministicSprings(track, prosody, puppet, exprCues, gazeCues, side, duration, currentFps, seed);
      applyPuppetAppearance(rig, puppet);
      if (!liveMode) seek(lastState.t || 0);
    }

    function setTone(nextTone) {
      const resolved = resolveToneConfig(nextTone);
      const nextRaw = Object.assign({}, puppet, { preset: resolved.preset, tone: resolved });
      if (nextTone && nextTone.springFreq != null && !nextTone.spring) {
        nextRaw.spring = {
          stiffness: Math.round(resolved.springFreq * resolved.springFreq),
          damping: Math.round(2 * resolved.springFreq),
          mass: puppet.spring.mass,
        };
      }
      puppet = resolvePuppetConfig(nextRaw, resolved);
      rebakeAll();
      return tone;
    }

    function setPuppetConfig(nextPuppet) {
      puppet = resolvePuppetConfig(nextPuppet, nextPuppet && nextPuppet.tone ? nextPuppet.tone : tone);
      rebakeAll();
      return puppet;
    }

    function getState() {
      return Object.assign({}, lastState);
    }

    function getPuppetConfig() {
      return JSON.parse(JSON.stringify(puppet));
    }

    seek(0);
    return {
      container,
      rig,
      debugHudEl,
      seek,
      applyLiveVoice,
      setLiveEmotion,
      triggerLiveGesture,
      setDebugOverlay,
      setFps,
      getCacheStats,
      clearFrameCache,
      setTone,
      setPuppetConfig,
      getState,
      getPuppetConfig,
      track,
      prosody,
      tone,
      puppet,
    };
  }

  window.StageMascot = {
    PALETTE: PAL,
    CHARACTERS,
    OUTFITS,
    SKINS,
    ACCESSORIES,
    LIGHTING_PRESETS,
    PUPPET_PARTS,
    VISEMES,
    EXPRESSIONS,
    GESTURES,
    TONE_LIMITS,
    registerEmotion,
    unregisterEmotion,
    listEmotions,
    registerGesture,
    unregisterGesture,
    listGestures,
    resolveToneConfig,
    resolvePuppetConfig,
    parseScriptTags,
    stepCriticalSpring,
    stepMassSpring,
    computeDampingRatio,
    evaluateToneAt,
    evaluateGestureAt,
    evaluateAccessoriesAt,
    evaluateDialogueAt,
    buildDialogueVisemeTrack,
    buildTextVisemeTrack,
    synthesizeProsodyFromVisemes,
    createMascotInstance,
    evaluateExpressionAt,
    sampleTrackAt,
    sampleProsodyAt,
    normalizeExpressionTimeline,
  };
})();
