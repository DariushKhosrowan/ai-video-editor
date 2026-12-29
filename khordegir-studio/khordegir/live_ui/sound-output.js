/* Studio sound output (Preferences → Recording → Sound output device): where every Studio PLAYBACK sound goes —
   pronunciation (🌐 online samples and the offline voice), Word Play / Word Levels sounds, UI and notification sounds,
   previews (voice A/B, music, takes). Default: System default (the old behaviour).

   * Per-feature overrides: "Pronunciation output" (Preferences → Prompter → Dictionary) — "Same as Studio sound" by
     default; the 🎧 vibe music keeps its own Output device, which can also be "Same as Studio sound".
   * Recording is untouched: the take is the microphone alone (no playback sound is ever routed into it); this only
     picks the speakers / headphones a sound comes out of.
   * In the browser: HTMLMediaElement.setSinkId / AudioContext.setSinkId (Chrome, Edge, the desktop app). Where the page
     can't reach the output (no setSinkId, e.g. Firefox; or a sink the browser doesn't list, like the laptop speakers a
     plug in the combo jack hides) short clips (pronunciation, the offline voice) are played by the Studio server into
     that sink (POST /live/audio/play → ffmpeg → pacat / pw-cat); other sounds stay on System default.
   * The list and the laptop-speakers forcing ("Make laptop speakers available", "Still silent? Try the next way",
     "↩ Undo") are the vibe picker's own (vibe-music.js mergeOutputs / resolveOutput / planOutput, audio_out.py).

   Prefs: soundOut / soundOutLabel ("" = System default, "speakers" = laptop speakers, else an output id),
   dictPronOut / dictPronOutLabel ("@studio" = Same as Studio sound, default). window.KhordegirSound; require()-able. */
(function (root) {
  "use strict";
  const SAME = "@studio";
  let getPrefs = () => ({});
  let outputs = [], caps = { setSink: false, server: false }, onNote = () => {}, enableHook = null;
  const V = () => root.KhordegirVibe || (typeof require === "function" ? safeRequire("./vibe-music.js") : null);
  function safeRequire(p) { try { return require(p); } catch (_) { return null; } }

  // which preference a feature follows: its own pick, or the Studio-wide one
  const OWN = { pron: ["dictPronOut", "dictPronOutLabel"], vibe: ["vibeOut", "vibeOutLabel"] };
  function choice(prefs, feature) {
    prefs = prefs || {};
    const own = OWN[feature];
    if (own && prefs[own[0]] !== undefined && prefs[own[0]] !== null && prefs[own[0]] !== SAME) {
      return { value: prefs[own[0]] || "", label: prefs[own[1]] || "", own: true };
    }
    return { value: prefs.soundOut || "", label: prefs.soundOutLabel || "", own: false };
  }
  // feature → { entry, missing, plan: {mode: browser|server|enable, browserId?, sink?, unreachable?} }
  function target(feature, prefs, list, c) {
    const v = V(), ch = choice(prefs || getPrefs(), feature || "studio");
    if (!v || !ch.value) return { choice: ch, entry: null, missing: false, plan: { mode: "browser", browserId: "" } };
    const r = v.resolveOutput(list || outputs, ch.value, ch.label);
    const plan = v.planOutput(r.entry, c || caps);
    return { choice: ch, entry: r.entry, missing: r.missing, plan };
  }
  function supportsEl(el) { return !!el && typeof el.setSinkId === "function"; }
  // an <audio> / <video> → the feature's output (when the page can choose outputs)
  function applyEl(el, feature) {
    const t = target(feature || (el && el.dataset && el.dataset.soundFeature) || "studio");
    const id = t.plan.mode === "browser" ? t.plan.browserId || "" : "";
    if (!supportsEl(el)) return Promise.resolve({ ok: !id, unsupported: true, plan: t.plan });
    if ((el.sinkId || "") === id) return Promise.resolve({ ok: true, plan: t.plan });
    return Promise.resolve(el.setSinkId(id)).then(() => ({ ok: true, plan: t.plan }), (e) => {
      onNote("⚠ " + ((t.entry && t.entry.label) || "That output") + ": " + ((e && (e.message || e.name)) || e) + " — playing on System default");
      return Promise.resolve(el.setSinkId("")).catch(() => {}).then(() => ({ ok: false, plan: t.plan }));
    });
  }
  // an AudioContext (notification chime, stage sound effects) → the feature's output
  function applyCtx(ctx, feature) {
    const t = target(feature || "studio");
    const id = t.plan.mode === "browser" ? t.plan.browserId || "" : "";
    if (!ctx || typeof ctx.setSinkId !== "function") return Promise.resolve({ ok: !id, unsupported: true });
    if (!id && !ctx.sinkId) return Promise.resolve({ ok: true });
    return Promise.resolve(ctx.setSinkId(id)).then(() => ({ ok: true }), () => ({ ok: false }));
  }
  // a short clip (pronunciation, the offline voice): in the page when it can reach the output, else the server plays it
  function playUrl(url, feature, opts) {
    opts = opts || {};
    const t = target(feature || "studio");
    const fetchFn = opts.fetch || root.fetch;
    const needServer = t.plan.mode === "server" || (t.plan.mode === "browser" && t.plan.browserId && !caps.setSink && caps.server);
    if (needServer && t.entry && t.entry.sink && fetchFn) {
      const done = fetchFn(url).then((r) => r.blob()).then((b) => fetchFn("/live/audio/play?sink=" + encodeURIComponent(t.entry.sink) + "&feature=" + encodeURIComponent(feature || "studio"),
        { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: b })).then((r) => r.json()).then((j) => {
        if (!j || j.ok === false) throw new Error((j && j.error) || "the Studio could not play it");
        return { server: true };
      }).catch((e) => { onNote("⚠ " + (t.entry.label || "That output") + ": " + ((e && e.message) || e) + " — playing here instead"); return local(); });
      return { audio: null, server: true, done };
    }
    function local() {
      const A = opts.Audio || root.Audio;
      const a = new A(url);
      a.__ksRouted = true;
      return applyEl(a, feature).then(() => a.play());
    }
    if (t.plan.mode === "enable" && enableHook) enableHook(feature); // hidden laptop speakers: studio.js makes them available (audio_out.py); this clip plays on System default meanwhile
    const A = opts.Audio || root.Audio;
    const a = new A(url);
    a.__ksRouted = true;
    return { audio: a, server: false, done: applyEl(a, feature).then(() => a.play()) };
  }
  // every media element the page plays (new Audio(), <audio controls>, the take preview <video>) follows the Studio
  // output, unless it was routed already (playUrl), is muted, or belongs to the vibe player (its own picker)
  function install(win) {
    win = win || root;
    const P = win.HTMLMediaElement && win.HTMLMediaElement.prototype;
    if (!P || P.__ksInstalled || typeof P.play !== "function") return false;
    const orig = P.play;
    P.play = function () {
      const el = this;
      if (el.__ksRouted || el.__ksSkip || el.muted || typeof el.setSinkId !== "function") return orig.apply(el, arguments);
      const t = target((el.dataset && el.dataset.soundFeature) || "studio");
      const id = t.plan.mode === "browser" ? t.plan.browserId || "" : "";
      if ((el.sinkId || "") === id) return orig.apply(el, arguments);
      const args = arguments;
      return Promise.resolve(el.setSinkId(id)).catch(() => {}).then(() => orig.apply(el, args));
    };
    P.__ksInstalled = true;
    return true;
  }
  // a framed page (the stage): its AudioContexts (sound effects) and media elements follow the Studio output too.
  // Hooked from the Studio side so the stage engine (stage/*.js, under the style version lock) stays untouched.
  function installFrame(win) {
    if (!win) return false;
    try {
      install(win);
      ["AudioContext", "webkitAudioContext"].forEach((k) => {
        const Orig = win[k];
        if (typeof Orig !== "function" || Orig.__ksWrapped) return;
        const Wrapped = function () {
          const ctx = new (Function.prototype.bind.apply(Orig, [null].concat(Array.prototype.slice.call(arguments))))();
          try { applyCtx(ctx, "studio"); } catch (_) {}
          return ctx;
        };
        Wrapped.prototype = Orig.prototype;
        Wrapped.__ksWrapped = true;
        win[k] = Wrapped;
      });
      return true;
    } catch (_) { return false; } // another origin: leave it alone
  }
  function configure(o) {
    o = o || {};
    if (o.prefs) getPrefs = o.prefs;
    if (o.outputs) outputs = o.outputs;
    if (o.caps) caps = Object.assign({}, caps, o.caps);
    if (o.onNote) onNote = o.onNote;
    if (o.enable) enableHook = o.enable;
  }
  const api = { SAME, configure, choice, target, applyEl, applyCtx, playUrl, install, installFrame, get outputs() { return outputs; }, get caps() { return caps; } };
  root.KhordegirSound = api;
  if (root.HTMLMediaElement) install(root);
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
