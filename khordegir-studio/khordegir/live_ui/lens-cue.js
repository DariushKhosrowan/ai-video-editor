/* Lens cue — eye contact on the hook lines.

   The lines that hook a viewer (the first beat, a question, "imagine…", "what if…", "the real reason", "nobody knew",
   a line ending in "!") land much harder said straight into the lens than read off the screen. When such a beat comes
   up, the prompter shows a "Look at the lens" cue at its top edge — the edge nearest a webcam on top of the screen —
   pulsing for the first moments, and the line gets an accent so you know to lift your eyes. Only in the prompter,
   never on the stage or in the video.

   A beat can force it in video.yaml: `lens: true` (always cue) or `lens: false` (never).
   On / off: View → Eye-contact cue on hook lines (prefs.lensCue, on by default). The phone / second-screen prompter
   (/prompter) shows the same cue; its 👁 Lens button (L) switches it there, else it follows the Studio's switch.

   Browser: window.KhLensCue · Node: module.exports. */
(function (root) {
  "use strict";
  const HOOK_RE = /[?؟]|^\s*(imagine|what if|picture this|here'?s (the|what)|nobody|no one|everyone thinks|until|this is the story)\b|^\s*(تصور کن|فکر کن|چرا|هیچ‌?کس)|\b(secret|mystery|forgotten|banned|shocking|real reason|nobody knew|the truth|never been)\b|(راز|حقیقت|ممنوع)|!\s*$/i;
  const clean = (s) => String(s == null ? "" : s).replace(/\[[^\]]*\]|\{[^}]*\}/g, " ").replace(/\s+/g, " ").trim();
  // index: 0-based beat index (the first beat is the hook of the video)
  function isHook(beat, index) {
    const b = beat && typeof beat === "object" ? beat : { say: beat };
    if (b.lens === false) return false;
    if (b.lens === true) return true;
    const t = clean(b.say);
    if (!t) return false;                         // a visual beat: nothing to say into the lens
    return index === 0 || HOOK_RE.test(t);
  }
  // the hook sentence itself (the first sentence that matches, else the first): what to say into the lens
  function hookSentence(text) {
    const t = clean(text);
    const parts = t.match(/[^.!?؟]+[.!?؟]*/g) || [t];
    return (parts.find((p) => HOOK_RE.test(p)) || parts[0] || "").trim();
  }
  const API = { isHook, hookSentence, HOOK_RE };
  if (typeof module !== "undefined" && module.exports) { module.exports = API; return; }

  const $ = (id) => document.getElementById(id);
  const S = () => root.studio || {};
  const C = { el: null, timer: 0, on: false, beat: 0 };
  function css() {
    if ($("lensCueCss")) return;
    const st = document.createElement("style"); st.id = "lensCueCss";
    st.textContent = `
    #lensCue { position: sticky; top: 0; z-index: 5; display: flex; align-items: center; justify-content: center; gap: .5em; margin: 0 auto .25em;
      width: max-content; max-width: 100%; padding: .2em .9em; border-radius: 999px; font: 700 clamp(14px, calc(var(--fs, 52px) * .42), 30px)/1.2 Inter, system-ui, sans-serif;
      letter-spacing: .04em; text-transform: uppercase; color: #111; background: var(--p-acc, #ffcc4d); box-shadow: 0 2px 14px rgba(0,0,0,.35); pointer-events: none; }
    #lensCue[hidden] { display: none; }
    #lensCue .arr { font-size: 1.1em; }
    #lensCue.pulse { animation: lensPulse .65s ease-in-out 4; }
    @keyframes lensPulse { 0%, 100% { transform: scale(1); } 50% { transform: scale(1.08); } }
    /* View → Prompter above stage: the reading line stays at the very top edge (under the webcam), so the cue floats
       in the prompter's top corner instead of pushing the line down */
    body.layout-top #read { position: relative; }
    body.layout-top #lensCue { position: absolute; top: .35em; inset-inline-end: .6em; margin: 0; font-size: clamp(12px, calc(var(--fs, 52px) * .3), 20px); }
    body.lens-hook #now { box-shadow: inset .12em 0 0 var(--p-acc, #ffcc4d); padding-left: .3em; }
    @media (prefers-reduced-motion: reduce) { #lensCue.pulse { animation: none; } }`;
    document.head.appendChild(st);
  }
  function el() {
    if (C.el && C.el.isConnected) return C.el;
    const read = $("read"), now = $("now");
    if (!read || !now) return null;
    css();
    const e = document.createElement("div");
    e.id = "lensCue"; e.hidden = true; e.setAttribute("role", "status"); e.setAttribute("aria-live", "polite"); e.dataset.feature = "prompter.lens_cue";
    e.innerHTML = `<span class="arr">▲</span><span>Look at the lens</span><span class="arr">▲</span>`;
    read.insertBefore(e, now);
    C.el = e;
    return e;
  }
  // the Studio's View switch (prefs.lensCue); the phone prompter (prompter.html) brings its own via useEnabled
  let enabledFn = null;
  const enabled = () => { if (enabledFn) return !!enabledFn(); const p = S().prefs ? S().prefs() : {}; return p.lensCue !== false; };
  // the Studio calls this every time a beat is shown (n = 1-based)
  function onBeat(beat, n) {
    const e = el(); if (!e) return false;
    const hook = enabled() && isHook(beat, (n || 1) - 1);
    const fresh = hook && (!C.on || C.beat !== n);
    C.on = hook; C.beat = n;
    e.hidden = !hook; document.body.classList.toggle("lens-hook", hook);
    e.title = hook ? "Say this into the camera: " + hookSentence(beat && beat.say != null ? beat.say : beat) : "";
    if (fresh) { e.classList.remove("pulse"); void e.offsetWidth; e.classList.add("pulse"); clearTimeout(C.timer); C.timer = setTimeout(() => e.classList.remove("pulse"), 2700); }
    return hook;
  }
  function refresh() { const st = S(); if (st.beatAt && st.beat) onBeat(st.beatAt(st.beat), st.beat); }
  root.KhLensCue = Object.assign({}, API, { onBeat, refresh, useEnabled: (fn) => { enabledFn = typeof fn === "function" ? fn : null; },
    state: () => ({ on: C.on, beat: C.beat }) });
})(typeof window !== "undefined" ? window : globalThis);
