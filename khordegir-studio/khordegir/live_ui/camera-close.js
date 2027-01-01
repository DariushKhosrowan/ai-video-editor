/* Camera-close prompter — the script docked under the webcam while you record.

   With a phone / webcam clipped on TOP of the laptop screen, the closer the line you read is to the top edge, the closer
   your eyes are to the lens. While a take runs (on by default — Preferences in the ⚙ of the strip) or whenever you press
   C, the Studio hides its menu bar and every other piece of top chrome, the desktop app also hides its native menu and
   goes full screen, and the script becomes a narrow strip at the very top of the screen: 2–3 lines, full width or a
   centred width, the line you are reading pinned to the top, nearest the camera. The record controls shrink into a
   small pill in the bottom-right corner that fades out until the mouse moves.

   Scrolling follows your voice, fully offline (prompter-align.js has the logic):
   * Voice follow — the offline recogniser (prompter_asr.py: Vosk small model, or faster-whisper) hears the words and the
     matcher places you in the script: the highlighted word / pinned line is where you are, ad-libs and skipped words
     are tolerated, re-reading a line goes back.
   * Voice pace (no model, or V) — the mic level with a calibrated noise floor: it scrolls at your measured
     words-per-minute while you speak and stops when you are silent.
   * Manual (no mic, or V) — a steady speed.
   Keys while the strip is shown: Space pause/resume the scroll · + / − speed (words per minute) · ↑ / ↓ one line back /
   on · D / U (pedal) a line on / back · mouse wheel over the strip: lines · V voice follow → voice pace → manual ·
   C show / hide the strip · Esc leave it (the take keeps recording) · mouse to the top edge: the menu bar comes back
   for a moment. → / PageDown / clicker still change beats, R / K / A / X work as always.

   The recogniser only READS the mic (a separate audio graph whose output is silence): nothing it does reaches the take,
   and the recorder's path is untouched, so it adds no latency to recording.

   Browser: window.KhCamClose. Loaded before studio.js so its key handler runs first. */
(function () {
  "use strict";
  const A = window.KhPrompterAlign;
  const $ = (id) => document.getElementById(id);
  const S = () => window.studio || {};
  const DEF = { ccAuto: true, ccWidth: 50, ccFs: 40, ccLines: 3, ccMode: "auto", ccWpm: 150, ccFullscreen: true, ccAutoNext: true, ccVoice: true, ccLayout: "reverse", ccPast: 4, ccMic: "" };
  const MODES = ["follow", "pace", "manual"];
  const LABEL = { follow: "🎙 Voice follow", pace: "〰 Voice pace", manual: "⏵ Manual", starting: "… starting" };
  const cc = {
    on: false, auto: false, running: false, paused: false, mode: "manual", reason: "", beat: 0, text: "",
    tok: null, pos: 0, asrPos: 0, asrAt: 0, scroll: 0, lines: [], tops: [], words: [],
    final: [], partial: [], pacer: null, beatVoiced: 0, raf: 0, last: 0,
    audio: null, asr: null, asrStatus: null, asrFails: 0, inflight: false, queue: [], queued: 0,
    fsByUs: false, wakeTimer: 0, revealTimer: 0, stats: { frames: 0, posts: 0, words: 0, moves: 0 },
  };
  const prefs = () => (S().prefs ? S().prefs() : DEF);
  const V2KEYS = ["ccWidth", "ccAutoNext", "ccVoice", "ccLayout"];
  function migrateV2() { const p = prefs(); if (p === DEF || p.ccV2) return; V2KEYS.forEach((k) => { p[k] = DEF[k]; }); p.ccV2 = 1; if (S().savePrefs) S().savePrefs(false); }
  const pv = (k) => { const p = prefs(); return p[k] === undefined ? DEF[k] : p[k]; };
  function setPref(k, v) { const p = prefs(); if (p === DEF) return; p[k] = v; if (S().savePrefs) S().savePrefs(false); }
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  // ------------------------------------------------------------------ DOM
  function css() {
    if ($("ccCss")) return;
    const st = document.createElement("style"); st.id = "ccCss";
    st.textContent = `
body.camclose #menubar { display: none; }
body.camclose.cc-reveal #menubar { display: flex; position: fixed; top: 0; left: 0; right: 0; z-index: 70; box-shadow: 0 6px 24px rgba(0,0,0,.45); }
body.camclose #prompterArea, body.camclose #batteryOffer, body.camclose #powerOffer, body.camclose #visualsOffNote { display: none !important; }
body.camclose #main { padding-top: var(--cc-h, 150px); }
#ccStrip { position: fixed; top: 0; left: 50% !important; right: auto !important; margin: 0 !important; transform: translateX(-50%) !important; width: var(--cc-w, 50vw); max-width: 100vw; height: var(--cc-h, 150px);
  z-index: 60; background: var(--p-bg, #0b0b0d); color: var(--p-fg, #f4f1ea); overflow: hidden; border-radius: 0 0 12px 12px;
  box-shadow: 0 4px 18px rgba(0,0,0,.35); font-family: var(--font, Inter, system-ui, sans-serif); display: none; }
body.camclose #ccStrip { display: block; }
#ccView { position: absolute; inset: 0; overflow: hidden; }
body.mirror #ccView { transform: scaleX(-1); }
#ccText { position: absolute; left: 0; right: 0; top: 0; padding: 2px 2vw 40vh; text-align: center; font-size: var(--cc-fs, 40px); line-height: var(--cc-lh, 1.25);
  font-weight: 600; white-space: normal; word-break: break-word; will-change: transform; }
#ccText .ccw { transition: opacity .15s, color .15s; }
#ccText .ccw.done { opacity: .38; }
#ccText .ccw.cur { color: var(--p-acc, #ffcc4d); text-decoration: underline; text-decoration-thickness: .06em; text-underline-offset: .14em; }
#ccText .cccue { color: var(--p-acc, #ffcc4d); font-weight: 400; font-size: .55em; vertical-align: middle; opacity: .8; }
#ccText .ccend { display: block; margin-top: .3em; opacity: .5; font-size: .7em; }
/* v2 reverse flow (default): the current line on top (nearest the lens), spoken lines stack below it, dimmed by age.
   #ccText stays as the hidden measuring layer; #ccFlow shows the line blocks. Lines fade out, never vanish instantly. */
#ccFlow { position: absolute; left: 0; right: 0; top: 0; padding: 2px 2vw; display: none; flex-direction: column; text-align: center;
  font-size: var(--cc-fs, 40px); line-height: var(--cc-lh, 1.25); font-weight: 600; word-break: break-word; }
body.cc-rev #ccFlow { display: flex; }
body.cc-rev #ccText { visibility: hidden; }
#ccFlow .ccl { order: 99; opacity: 0; max-height: 0; overflow: hidden; transition: opacity .45s ease, max-height .45s ease, font-size .3s; }
#ccFlow .ccl.show { max-height: 2.6em; }
#ccFlow .ccl.past { font-size: .8em; }
#ccFlow .ccl.past .ccw.done { opacity: 1; }
#ccFlow .ccw.done { opacity: .45; }
#ccFlow .ccw.cur { color: var(--p-acc, #ffcc4d); text-decoration: underline; text-decoration-thickness: .06em; text-underline-offset: .14em; }
#ccFlow .cccue { color: var(--p-acc, #ffcc4d); font-weight: 400; font-size: .55em; vertical-align: middle; opacity: .8; }
#ccFlow .ccl.end { font-size: .7em; }
#ccInfo { position: absolute; right: 8px; bottom: 4px; display: flex; gap: 6px; font: 11px/1.2 Inter, system-ui, sans-serif; opacity: .55; pointer-events: none; }
#ccInfo span { background: rgba(0,0,0,.35); padding: 1px 6px; border-radius: 6px; }
#ccInfo #ccStatus { opacity: 1; font-weight: 600; }
#ccStatus.ok { color: #7be07b; } #ccStatus.warn { color: #ffb454; } #ccStatus.bad { color: #ff8a8a; }
#ccInfo .paused { color: #ff8a8a; opacity: 1; }
/* v2: live mic level meter (the recogniser's own tap — never the take) + a brief glow on words the recogniser matched */
#ccInfo #ccMeter { display: none; width: 46px; height: 7px; padding: 0; align-self: center; border-radius: 4px; overflow: hidden; background: rgba(255,255,255,.12); }
body.cc-mic #ccInfo #ccMeter { display: inline-block; }
#ccMeter i { display: block; height: 100%; width: 0; background: #7be07b; transition: width .06s linear; }
#ccMeter.talk i { background: var(--p-acc, #ffcc4d); }
#ccText .ccw.heard, #ccFlow .ccw.heard { color: #fff; opacity: 1; text-decoration: underline; text-decoration-color: rgba(123,224,123,.9); text-decoration-thickness: .06em; text-underline-offset: .14em; text-shadow: 0 0 .35em rgba(123,224,123,.55); }
body.camclose.lens-hook #ccStrip { box-shadow: inset 0 3px 0 var(--p-acc, #ffcc4d), 0 4px 18px rgba(0,0,0,.35); }
/* v2: while a take records, the slide/screen preview shrinks to a small bottom-left thumbnail (click: bigger for 4 s).
   Never when the take crops this tab to #stageBox (then its on-screen size is the recording). */
body.camclose.cc-rec #stageBox { position: fixed !important; left: 12px !important; bottom: 12px !important; top: auto !important; width: 160px !important; height: 90px !important;
  z-index: 64; border-radius: 8px; overflow: hidden; box-shadow: 0 4px 16px rgba(0,0,0,.5); cursor: zoom-in; transition: width .25s, height .25s; }
body.camclose.cc-rec #stageFrame { transform: scale(0.083333) !important; transform-origin: 0 0 !important; }
body.camclose.cc-rec.cc-big #stageBox { width: 480px !important; height: 270px !important; cursor: zoom-out; }
body.camclose.cc-rec.cc-big #stageFrame { transform: scale(0.25) !important; }
body.camclose.cc-rec #stageBox::after { content: ""; position: absolute; inset: 0; }
body.camclose.cc-rec #camPreview { display: none !important; }
#ccHot { position: fixed; top: 0; left: 0; right: 0; height: 5px; z-index: 65; display: none; }
body.camclose #ccHot { display: block; }
body.camclose #controls { position: fixed; right: 12px; bottom: 12px; left: auto; top: auto; width: auto; padding: 6px 8px; gap: 6px; border-radius: 12px;
  z-index: 66; opacity: .16; transition: opacity .3s; border: 1px solid var(--k-line, #333); box-shadow: 0 6px 24px rgba(0,0,0,.4); }
body.camclose #controls.cc-awake, body.camclose #controls:hover, body.camclose #controls:focus-within { opacity: 1; }
body.camclose #controls > :not(#bPrev):not(#bRecord):not(#bPause):not(#bFlag):not(#bNext):not(#ccBtns) { display: none !important; }
body.camclose #controls .ctl { padding: 4px 9px; font-size: 13px; }
#ccVoiceBtn.on { color: var(--p-acc, #ffcc4d); border-color: var(--p-acc, #ffcc4d); }
#ccBtns { display: none; gap: 4px; align-items: center; }
body.camclose #ccBtns { display: inline-flex; }
#ccPanel { position: fixed; right: 12px; bottom: 64px; z-index: 67; width: 300px; background: var(--k-surface, #17171b); color: var(--k-text, #eee);
  border: 1px solid var(--k-line, #333); border-radius: 12px; padding: 12px 14px; box-shadow: 0 12px 40px rgba(0,0,0,.5); font: 13px/1.4 Inter, system-ui, sans-serif; }
#ccPanel label { display: flex; align-items: center; gap: 8px; margin: 6px 0; }
#ccPanel label input[type=range] { flex: 1; }
#ccPanel output { min-width: 48px; text-align: right; font-variant-numeric: tabular-nums; }
#ccPanel .hint { opacity: .7; font-size: 12px; margin: 8px 0 0; }
`;
    document.head.appendChild(st);
  }
  function build() {
    if ($("ccStrip")) return;
    css();
    const strip = document.createElement("div");
    strip.id = "ccStrip"; strip.setAttribute("role", "region"); strip.setAttribute("aria-label", "Camera-close prompter");
    strip.innerHTML = '<div id="ccView"><div id="ccText" dir="auto"></div><div id="ccFlow" dir="auto" aria-live="off"></div></div><div id="ccInfo"><span id="ccMeter" aria-hidden="true" title="Microphone level"><i></i></span><span id="ccStatus" role="status"></span><span id="ccModeChip"></span><span id="ccWpmChip"></span></div>';
    document.body.appendChild(strip);
    const hot = document.createElement("div"); hot.id = "ccHot"; hot.title = "Menu bar"; document.body.appendChild(hot);
    const ctl = $("controls");
    if (ctl) {
      const b = document.createElement("span"); b.id = "ccBtns";
      b.innerHTML = '<button type="button" id="ccVoiceBtn" class="ctl" aria-pressed="true" title="Voice follow: scroll by your words and go to the next slide after its last word">🎙 Voice follow</button>'
        + '<button type="button" id="ccMore" class="ctl" title="Camera-close prompter settings">⚙</button>'
        + '<button type="button" id="ccExit" class="ctl" title="Leave the camera-close prompter (Esc) — the take keeps recording">⤓</button>';
      ctl.appendChild(b);
    }
    const pan = document.createElement("div");
    pan.id = "ccPanel"; pan.hidden = true; pan.setAttribute("role", "dialog"); pan.setAttribute("aria-label", "Camera-close prompter settings");
    pan.innerHTML = `<b>Camera-close prompter</b>
      <label>Width <input type="range" id="ccW" min="30" max="100" step="5"> <output id="ccWVal"></output></label>
      <label>Text size <input type="range" id="ccF" min="20" max="90" step="2"> <output id="ccFVal"></output></label>
      <label>Lines <input type="range" id="ccL" min="1" max="5" step="1"> <output id="ccLVal"></output></label>
      <label>Speed <input type="range" id="ccS" min="80" max="260" step="5"> <output id="ccSVal"></output></label>
      <label>Scroll <select id="ccM"><option value="auto">Voice follow when a model is installed</option><option value="follow">Voice follow</option><option value="pace">Voice pace (mic level)</option><option value="manual">Manual</option></select></label>
      <label>Layout <select id="ccY"><option value="reverse">Reverse flow — current line on top, spoken lines below</option><option value="classic">Classic scroll</option></select></label>
      <label>Mic <select id="ccMic"><option value="">Same as the recording</option></select></label>
      <label>Past lines <input type="range" id="ccP" min="3" max="5" step="1"> <output id="ccPVal"></output></label>
      <label class="check"><input type="checkbox" id="ccA"> On automatically while recording</label>
      <label class="check"><input type="checkbox" id="ccFs"> Full screen (hides the window's own bars)</label>
      <label class="check"><input type="checkbox" id="ccN"> Auto next slide after the last word (Voice follow)</label>
      <p class="hint" id="ccHint"></p>`;
    document.body.appendChild(pan);
    wireUi();
  }
  function wireUi() {
    const bind = (id, key, conv, after) => {
      const el = $(id); if (!el) return;
      el.addEventListener(el.type === "checkbox" || el.tagName === "SELECT" ? "change" : "input", () => {
        const v = el.type === "checkbox" ? el.checked : conv ? conv(el.value) : el.value;
        setPref(key, v); if (key === "ccWpm" && cc.pacer) cc.pacer.wpm = v;
        syncPanel(); if (after) after();
      });
    };
    bind("ccW", "ccWidth", Number, layout); bind("ccF", "ccFs", Number, layout); bind("ccL", "ccLines", Number, layout);
    bind("ccS", "ccWpm", Number); bind("ccM", "ccMode", String, () => { if (cc.on) restartEngine(); });
    bind("ccMic", "ccMic", String, () => { if (cc.on) restartEngine(); });
    bind("ccA", "ccAuto"); bind("ccFs", "ccFullscreen", null, () => { if (cc.on) screen(true); }); bind("ccN", "ccAutoNext");
    bind("ccY", "ccLayout", String, () => { applyLayoutMode(); if (cc.on) measure(); }); bind("ccP", "ccPast", Number, () => paint(true));
    $("ccMore") && ($("ccMore").onclick = () => { const p = $("ccPanel"); p.hidden = !p.hidden; if (!p.hidden) { syncPanel(); micList(); } });
    $("ccExit") && ($("ccExit").onclick = () => exit());
    $("ccVoiceBtn") && ($("ccVoiceBtn").onclick = () => { setPref("ccVoice", !pv("ccVoice")); voiceBtn(); syncPanel(); if (cc.on) restartEngine(); });
    $("ccView").addEventListener("wheel", (e) => {
      if (!cc.on) return;
      e.preventDefault();
      const now = performance.now(); if (now - (cc.wheelAt || 0) < 90) return; cc.wheelAt = now;
      nudge(e.deltaY > 0 ? 1 : -1);
    }, { passive: false });
    $("ccHot").addEventListener("mouseenter", () => { clearTimeout(cc.revealTimer); cc.revealTimer = setTimeout(() => document.body.classList.add("cc-reveal"), 350); });
    $("ccHot").addEventListener("mouseleave", () => { clearTimeout(cc.revealTimer); });
    const mb = $("menubar");
    if (mb) mb.addEventListener("mouseleave", () => { clearTimeout(cc.revealTimer); cc.revealTimer = setTimeout(() => document.body.classList.remove("cc-reveal"), 700); });
    document.addEventListener("mousemove", wake, { passive: true });
    const sb = $("stageBox");
    if (sb) sb.addEventListener("click", () => {
      if (!document.body.classList.contains("cc-rec")) return;
      const big = document.body.classList.toggle("cc-big"); clearTimeout(cc.bigTimer);
      if (big) cc.bigTimer = setTimeout(() => document.body.classList.remove("cc-big"), 4000);
    });
    if (window.ResizeObserver) new ResizeObserver(() => { if (cc.on) measure(); }).observe($("ccView"));
  }
  function syncPanel() {
    const set = (id, v, out) => { const el = $(id); if (!el) return; if (el.type === "checkbox") el.checked = !!v; else el.value = v; if (out && $(id + "Val")) $(id + "Val").textContent = out; };
    set("ccW", pv("ccWidth"), pv("ccWidth") + " %"); set("ccF", pv("ccFs"), pv("ccFs") + " px"); set("ccL", pv("ccLines"), String(pv("ccLines")));
    set("ccS", Math.round(pv("ccWpm")), Math.round(pv("ccWpm")) + " wpm"); set("ccM", pv("ccMode")); set("ccA", pv("ccAuto")); set("ccFs", pv("ccFullscreen")); set("ccN", pv("ccAutoNext"));
    set("ccY", pv("ccLayout")); set("ccP", pv("ccPast"), String(pv("ccPast")));
    const h = $("ccHint");
    if (h) h.textContent = (cc.reason ? cc.reason + ". " : "") + "Space pause · + / − speed · ↑ ↓, D / U or wheel: lines · V mode · Esc leave";
  }
  /* P7 mic picker: "Same as the recording" (default — the Studio's live take mic, or its chosen input) or any input.
     The list is filled from enumerateDevices when ⚙ opens; a saved input that disappeared falls back to "same". */
  async function micList() {
    const sel = $("ccMic"); if (!sel || !navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) return;
    let ds = [];
    try { ds = (await navigator.mediaDevices.enumerateDevices()).filter((d) => d.kind === "audioinput" && d.deviceId && d.deviceId !== "default"); } catch (_) {}
    const want = pv("ccMic") || "";
    sel.innerHTML = '<option value="">Same as the recording</option>' + ds.map((d, i) => `<option value="${esc(d.deviceId)}">${esc(d.label || "Microphone " + (i + 1))}</option>`).join("");
    sel.value = ds.some((d) => d.deviceId === want) ? want : "";
    cc.micCount = ds.length;
  }
  // the visible 🎙 Voice follow toggle (on by default): off → voice pace (or manual if that was chosen)
  function voiceBtn() {
    const b = $("ccVoiceBtn"); if (!b) return;
    const on = !!pv("ccVoice");
    b.setAttribute("aria-pressed", on ? "true" : "false"); b.classList.toggle("on", on);
    b.textContent = on ? "🎙 Voice follow" : "🎙 Voice follow: off";
  }
  function wake() {
    const c = $("controls"); if (!cc.on || !c) return;
    c.classList.add("cc-awake"); clearTimeout(cc.wakeTimer);
    cc.wakeTimer = setTimeout(() => c.classList.remove("cc-awake"), 2500);
  }

  // ------------------------------------------------------------------ layout: the strip's size, the script's lines
  function layout() {
    const fs = clamp(+pv("ccFs") || 40, 14, 140), lines = clamp(Math.round(+pv("ccLines") || 3), 1, 6), lh = 1.25;
    const root = document.body.style;
    root.setProperty("--cc-fs", fs + "px"); root.setProperty("--cc-lh", String(lh));
    root.setProperty("--cc-h", Math.ceil(lines * fs * lh + 6) + "px");
    root.setProperty("--cc-w", clamp(+pv("ccWidth") || 50, 30, 100) + "vw"); // width only: the strip is always centred (left 50% + translateX(-50%))
    applyLayoutMode();
    requestAnimationFrame(measure);
  }
  const reverse = () => pv("ccLayout") !== "classic";
  function applyLayoutMode() { document.body.classList.toggle("cc-rev", reverse()); }
  function render() {
    const T = cc.tok, box = $("ccText"); if (!box) return;
    if (!T || !T.spoken.length) {
      box.innerHTML = `<span class="cccue">${esc(cc.text ? cc.text : "(visual beat — no narration)")}</span>`; cc.words = []; cc.tops = []; cc.lines = [];
      const f = $("ccFlow"); if (f) { f.innerHTML = `<div class="ccl show" style="order:0;opacity:1">${box.innerHTML}</div>`; cc.fblocks = []; cc.fwords = []; }
      return;
    }
    box.innerHTML = T.tokens.map((t, i) => (t.cue ? `<span class="cccue" data-t="${i}">⏸ ${esc(t.text.replace(/^[\[(]|[\])]$/g, ""))}</span>` : `<span class="ccw" data-t="${i}">${esc(t.text)}</span>`)).join(" ")
      + `<span class="ccend" id="ccEnd"></span>`;
    cc.words = Array.from(box.querySelectorAll(".ccw, .cccue"));
    const nb = S().beatAt ? S().beatAt(cc.beat + 1) : null;
    $("ccEnd").textContent = nb ? "▶ " + (A.cleanText(nb.say).split(/(?<=[.!?؟])\s/)[0] || "(visual beat)") : "— end —";
    measure();
  }
  function measure() {
    if (!cc.words.length) { cc.lines = []; return; }
    cc.tops = cc.words.map((el) => el.offsetTop);
    cc.lines = A.groupLines(cc.tops);
    buildFlow(); paint(true); kick();
  }
  // spoken-word index → display token index
  const tokOf = (pos) => { const T = cc.tok; if (!T || !T.spoken.length) return 0; return T.owner[clamp(Math.floor(pos), 0, T.spoken.length - 1)]; };
  function lineStartPos(li) {   // the first spoken word on line li
    const T = cc.tok, L = cc.lines[li]; if (!T || !L) return 0;
    for (let t = L.first; t < T.tokens.length; t++) if (T.tokens[t].words.length) return T.tokens[t].words[0];
    return T.spoken.length;
  }
  // reverse flow: one block per measured line (clones of the measuring layer's spans) + an end block ("▶ next beat")
  function buildFlow() {
    const f = $("ccFlow"); if (!f) return;
    f.innerHTML = ""; cc.fwords = []; cc.fblocks = [];
    if (!cc.lines.length) return;
    cc.lines.forEach((L) => {
      const d = document.createElement("div"); d.className = "ccl";
      for (let i = L.first; i <= L.last; i++) { const c = cc.words[i].cloneNode(true); cc.fwords[i] = c; d.appendChild(c); d.appendChild(document.createTextNode(" ")); }
      f.appendChild(d); cc.fblocks.push(d);
    });
    const e = document.createElement("div"); e.className = "ccl end"; e.textContent = $("ccEnd") ? $("ccEnd").textContent : "";
    f.appendChild(e); cc.fblocks.push(e);
    cc.flowCur = -1;
  }
  function paintFlow(curLine) {
    if (!cc.fblocks || !cc.fblocks.length || !window.KhPrompterFlow) return;
    const rows = window.KhPrompterFlow.reverseFlowLines(cc.fblocks, curLine, +pv("ccPast") || 4);
    const shown = new Map(rows.map((r, k) => [r.idx, { r, k }]));
    cc.fblocks.forEach((b, i) => {
      const h = shown.get(i);
      if (h) { b.classList.add("show"); b.classList.toggle("past", h.r.role === "past"); b.style.order = String(h.k); b.style.opacity = String(h.r.opacity); }
      else { b.classList.remove("show"); b.style.opacity = "0"; b.style.order = i > curLine ? "99" : "98"; } // a past line pushed beyond the limit sinks to the bottom and fades out (max-height + opacity transition)
    });
    cc.flowCur = curLine;
  }
  function flowLine() {
    const T = cc.tok; if (!T || !cc.lines.length) return 0;
    return cc.pos >= T.spoken.length ? cc.lines.length : A.lineIndexOf(cc.lines, tokOf(cc.pos));
  }
  let painted = { cur: -1, done: -1 };
  function paint(force) {
    const T = cc.tok; if (!T || !T.spoken.length || !cc.words.length) return;
    const end = cc.pos >= T.spoken.length;
    const cur = end ? -1 : tokOf(cc.pos), doneTo = end ? T.tokens.length : cur;
    if (force || painted.cur !== cur || painted.done !== doneTo) {
      cc.words.forEach((el, i) => { el.classList.toggle("done", i < doneTo); el.classList.toggle("cur", i === cur); });
      (cc.fwords || []).forEach((el, i) => { if (el) { el.classList.toggle("done", i < doneTo); el.classList.toggle("cur", i === cur); } });
      painted = { cur, done: doneTo };
    }
    if (reverse()) { const li = flowLine(); if (force || li !== cc.flowCur) paintFlow(li); }
  }
  function targetScroll() {
    if (!cc.lines.length) return 0;
    const T = cc.tok;
    if (cc.pos >= T.spoken.length) { const e = $("ccEnd"); const lastTop = cc.lines[cc.lines.length - 1].top; return e ? Math.max(lastTop, e.offsetTop - 2) : lastTop; }
    const li = A.lineIndexOf(cc.lines, tokOf(cc.pos));
    return Math.max(0, cc.lines[li].top - 2);
  }

  // ------------------------------------------------------------------ the loop (rAF): smooth scroll + manual speed
  function loop(now) {
    cc.raf = 0;
    if (!cc.on) return;
    const dt = cc.last ? Math.min(0.1, (now - cc.last) / 1000) : 0; cc.last = now;
    if (cc.running && !cc.paused && cc.mode === "manual" && cc.tok) cc.pos = Math.min(cc.tok.spoken.length, cc.pos + (cc.pacer.wpm / 60) * dt);
    const want = targetScroll();
    cc.scroll = A.smoothTo(cc.scroll, want, dt, 0.16);
    const box = $("ccText"); if (box) box.style.transform = `translateY(${-cc.scroll.toFixed(1)}px)`;
    paint(false);
    // settled and nothing moves it by itself: no more frames until kick() (a word heard, a level frame, a key) — idle CPU ≈ 0
    const manualRun = cc.running && !cc.paused && cc.mode === "manual";
    if (cc.scroll === want && !manualRun) { cc.last = 0; return; }
    if (!document.hidden) cc.raf = requestAnimationFrame(loop);
    else setTimeout(() => { if (cc.on && !cc.raf) cc.raf = requestAnimationFrame(loop); }, 250);
  }
  const kick = () => { if (cc.on && !cc.raf) { cc.last = 0; cc.raf = requestAnimationFrame(loop); } };

  /* v2 status chip — never a silent fallback: Listening ● · Fallback: voice level · Mic not found · Voice level · Manual */
  function statusOf() {
    const r = cc.reason || "";
    if (cc.mode === "starting") return ["… starting", ""];
    const inst = cc.install;
    if (inst && (inst.state === "downloading" || inst.state === "unpacking")) return ["Model downloading " + Math.round(inst.progress || 0) + "%", "warn"];
    if (cc.mode === "follow") return cc.stalled ? ["Recogniser stalled — resyncing", "warn"] : ["Listening ●", "ok"];
    if (/no microphone|mic(rophone)? not/i.test(r)) return ["Mic not found", "bad"];
    if (cc.mode === "pace") return r ? ["Fallback: voice level", "warn"] : ["Voice level", ""];
    return ["Manual", ""];
  }
  function info() {
    const m = $("ccModeChip"), w = $("ccWpmChip"); if (!m) return;
    const sc = $("ccStatus");
    if (sc) { const [t, c] = statusOf(); sc.textContent = t; sc.className = c; sc.title = cc.reason || ""; }
    m.textContent = (cc.paused ? "❚❚ paused · " : "") + LABEL[cc.mode] + (cc.running ? "" : " · ready");
    m.classList.toggle("paused", cc.paused);
    m.title = cc.reason || "";
    w.textContent = Math.round(cc.pacer ? cc.pacer.wpm : pv("ccWpm")) + " wpm";
  }

  // ------------------------------------------------------------------ beats
  function onBeat(beat, n) {
    if (cc.on && cc.pacer && n === cc.beat + 1 && cc.tok && cc.tok.spoken.length) {
      // a beat finished going forward: how fast did he speak it? → the pacer's words-per-minute
      const said = Math.min(cc.pos, cc.tok.spoken.length);
      if (cc.running && A.pacerLearn(cc.pacer, said, cc.pacer.voiced - cc.beatVoiced)) setPref("ccWpm", Math.round(cc.pacer.wpm));
    }
    cc.beat = n;
    cc.text = beat ? String(beat.say || "") : "";
    cc.tok = A.tokenize(cc.text);
    cc.pos = 0; cc.asrPos = 0; cc.asrAt = 0; cc.followAt = performance.now(); cc.stalled = false; cc.final = []; cc.partial = []; cc.scroll = 0;
    clearTimeout(cc.nextTimer); if (window.KhPrompterFlow) cc.adv = window.KhPrompterFlow.createAdvance();
    if (cc.pacer) { cc.pacer.pos = 0; cc.beatVoiced = cc.pacer.voiced; }
    if (cc.on) { render(); info(); }
  }
  function loadBeat() {
    const s = S(); const n = s.beat || 1;
    onBeat(s.beatAt ? s.beatAt(n) : null, n);
  }

  // ------------------------------------------------------------------ manual moves
  function nudge(d) {
    if (!cc.tok || !cc.tok.spoken.length) return;
    if (!cc.lines.length) measure();
    const li = A.lineIndexOf(cc.lines, tokOf(cc.pos));
    const to = clamp(li + d, 0, cc.lines.length);
    cc.pos = to >= cc.lines.length ? cc.tok.spoken.length : lineStartPos(to);
    syncAfterManual();
  }
  function syncAfterManual() {
    if (cc.pacer) cc.pacer.pos = cc.pos;
    cc.asrPos = cc.pos; cc.final = []; cc.partial = []; cc.asrAt = performance.now();
    if (cc.adv && window.KhPrompterFlow) window.KhPrompterFlow.resetAdvance(cc.adv);
    paint(true); kick();
  }
  function speed(d) {
    const w = clamp(Math.round((cc.pacer ? cc.pacer.wpm : pv("ccWpm")) + d), 80, 260);
    if (cc.pacer) cc.pacer.wpm = w;
    setPref("ccWpm", w); info(); syncPanel();
  }
  function togglePause(force) {
    cc.paused = force === undefined ? !cc.paused : !!force;
    if (cc.pacer) cc.pacer.paused = cc.paused;
    info(); kick();
  }
  function cycleMode() {
    const i = MODES.indexOf(cc.mode);
    const next = MODES[(i + 1) % MODES.length];
    setPref("ccMode", next === "follow" ? "auto" : next);
    restartEngine();
  }

  // ------------------------------------------------------------------ audio: the mic tap (VAD level + PCM for the recogniser)
  async function micStream() {
    const pick = pv("ccMic") || "";               // "" = the same input as the recording
    const s = S().micStream ? S().micStream() : null;
    const recId = (t) => (t.getSettings ? t.getSettings().deviceId : "") || "";
    if (s && s.getAudioTracks().some((t) => t.readyState === "live" && (!pick || recId(t) === pick))) { cc.micUsed = "recording"; return { stream: s, own: false }; }
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return null;
    const mic = pick || (prefs() || {}).mic;
    cc.micUsed = pick ? "picked" : (mic ? "recording-device" : "default");
    const c = { echoCancellation: false, noiseSuppression: false, autoGainControl: false };
    if (mic) c.deviceId = { exact: mic };
    try { return { stream: await navigator.mediaDevices.getUserMedia({ audio: c }), own: true }; }
    catch (_) {
      try { return { stream: await navigator.mediaDevices.getUserMedia({ audio: true }), own: true }; } catch (e) { return null; }
    }
  }
  async function audioOn(wantPcm) {
    const got = await micStream();
    if (!got) return false;
    let ctx;
    try { ctx = new (window.AudioContext || window.webkitAudioContext)({ latencyHint: "playback" }); }
    catch (_) { ctx = new (window.AudioContext || window.webkitAudioContext)(); }
    if (ctx.state === "suspended") ctx.resume().catch(() => {});
    const src = ctx.createMediaStreamSource(got.stream);
    const a = { ctx, src, node: null, own: got.own, stream: got.stream, timer: 0, pcm: !!wantPcm };
    try {
      if (!ctx.audioWorklet) throw new Error("no AudioWorklet");
      await ctx.audioWorklet.addModule("/live_ui/prompter-mic-worklet.js?v=20270101a");
      const node = new AudioWorkletNode(ctx, "kh-prompter-mic", { processorOptions: { pcm: !!wantPcm, frameSec: 0.05 } });
      node.port.onmessage = (e) => onFrame(e.data);
      const mute = ctx.createGain(); mute.gain.value = 0;              // pulled by the graph, heard by nobody
      src.connect(node); node.connect(mute); mute.connect(ctx.destination);
      a.node = node;
    } catch (_) {
      // no worklet: the level only (voice pace), read from an analyser 20× a second
      const an = ctx.createAnalyser(); an.fftSize = 2048; src.connect(an);
      const buf = new Float32Array(an.fftSize);
      let t = performance.now();
      a.timer = setInterval(() => {
        an.getFloatTimeDomainData(buf); let s = 0; for (let i = 0; i < buf.length; i++) s += buf[i] * buf[i];
        const now = performance.now(); onFrame({ db: 20 * Math.log10(Math.sqrt(s / buf.length) + 1e-7), dt: (now - t) / 1000 }); t = now;
      }, 50);
      a.pcm = false;
    }
    cc.audio = a; document.body.classList.add("cc-mic");
    return true;
  }
  function audioOff() {
    const a = cc.audio; cc.audio = null; document.body.classList.remove("cc-mic"); if (!a) return;
    clearInterval(a.timer);
    try { if (a.node) { a.node.port.onmessage = null; a.node.disconnect(); } a.src.disconnect(); } catch (_) {}
    a.ctx.close().catch(() => {});
    if (a.own) a.stream.getTracks().forEach((t) => t.stop());
  }
  function onFrame(m) {
    if (!cc.on || !m) return;
    cc.stats.frames++;
    const p = cc.pacer; if (!p) return;
    const before = p.pos;
    const moving = cc.running && !cc.paused && cc.mode !== "manual";
    p.paused = !moving;
    A.pacerStep(p, m.db, m.dt);
    meter(m.db, p); stallCheck(p);
    if (moving && cc.tok) {
      if (cc.mode === "follow") {
        // between recognitions the level keeps it moving, but never more than a few words past what was heard —
        // unless the recogniser has been quiet for 2 s while he talks (then the pace takes over)
        const stale = performance.now() - cc.asrAt > 2000;
        if (!stale) p.pos = Math.min(p.pos, cc.asrPos + 2.5);
      }
      if (p.pos !== before) { cc.pos = clamp(p.pos, 0, cc.tok.spoken.length); kick(); }
    }
    if (m.pcm && cc.asr && cc.asr.id) queuePcm(m.pcm);
    if (cc.adv && cc.adv.reachedAt != null) checkAdvance();
  }

  // live mic level: -60 dBFS → empty, -6 dBFS → full; yellow while the pacer hears speech. ~20 updates/s, one style write.
  function meter(db, p) {
    const el = $("ccMeter"); if (!el) return;
    const pct = clamp(Math.round(((isFinite(db) ? db : -120) + 60) / 54 * 100), 0, 100);
    if (pct !== cc.meterPct) { el.firstChild.style.width = pct + "%"; cc.meterPct = pct; }
    const talk = !!(p && p.speaking); if (talk !== cc.meterTalk) { el.classList.toggle("talk", talk); cc.meterTalk = talk; }
  }
  /* stall: voice follow, he is speaking, and the recogniser has matched nothing for 2 s → chip "Recogniser stalled —
     resyncing"; the pace keeps the prompter moving (capped), and the next run of ≥3 consecutive script words anywhere
     in the beat re-places it (hear → resync). */
  function stallCheck(p) {
    const now = performance.now();
    if (p.speaking && !cc.speakSince) cc.speakSince = now;
    if (!p.speaking && cc.speakSince && now - (cc.quietAt || now) > 800) cc.speakSince = 0;
    if (p.speaking) cc.quietAt = 0; else if (!cc.quietAt) cc.quietAt = now;
    const ref = Math.max(cc.asrAt || 0, cc.speakSince || now, cc.followAt || 0);
    const st = cc.mode === "follow" && cc.running && !cc.paused && !!cc.speakSince && now - ref > 2000;
    if (st !== cc.stalled) { cc.stalled = st; if (st) cc.stats.stalls = (cc.stats.stalls || 0) + 1; info(); }
  }
  // the words the recogniser just matched glow for 0.7 s (spoken → bright, then they settle to "done")
  function glow(fromPos, toPos) {
    const T = cc.tok; if (!T || toPos <= fromPos) return;
    const a = tokOf(fromPos), b = tokOf(toPos - 1);
    for (let i = Math.max(0, a); i <= b && i - a < 12; i++) {
      [cc.words[i], cc.fwords && cc.fwords[i]].forEach((el) => {
        if (!el) return; el.classList.add("heard"); clearTimeout(el._hg); el._hg = setTimeout(() => el.classList.remove("heard"), 700);
      });
    }
  }

  // ------------------------------------------------------------------ the offline recogniser (POST /live/asr/*)
  function queuePcm(buf) {
    cc.queue.push(new Int16Array(buf)); cc.queued += buf.byteLength;
    while (cc.queued > 16000 * 2 * 2 && cc.queue.length > 1) cc.queued -= cc.queue.shift().byteLength; // keep ≤ 2 s
    if (!cc.inflight && cc.queued >= 16000 * 2 * 0.25) sendPcm();
  }
  async function sendPcm() {
    if (!cc.asr || !cc.queue.length) return;
    const n = cc.queue.reduce((s, q) => s + q.length, 0), body = new Int16Array(n);
    let o = 0; cc.queue.forEach((q) => { body.set(q, o); o += q.length; });
    cc.queue = []; cc.queued = 0; cc.inflight = true;
    const sid = cc.asr.id;
    try {
      const r = await fetch("/live/asr/feed?id=" + encodeURIComponent(sid), { method: "POST", body: body.buffer, headers: { "Content-Type": "application/octet-stream" } });
      const j = await r.json().catch(() => ({}));
      cc.stats.posts++;
      if (!cc.asr || cc.asr.id !== sid) return;
      if (r.status === 404 && j.gone) { cc.asr = null; startAsr(); return; }
      if (!j.ok) throw new Error(j.error || "recogniser error");
      cc.asrFails = 0;
      hear(j.final || [], j.partial || [], !!j.window);
    } catch (e) {
      if (++cc.asrFails >= 4) asrFailed(String(e && e.message || e));
    } finally {
      cc.inflight = false;
      if (cc.queued >= 16000 * 2 * 0.25) sendPcm();
    }
  }
  // words from the recogniser (also the tests' entry point): finals append, the partial replaces the last partial
  function hear(final, partial, windowed) {
    if (!cc.tok || !cc.tok.spoken.length) return null;
    if (windowed) { cc.final = []; cc.partial = partial.slice(); }
    else { if (final.length) { cc.final = cc.final.concat(final).slice(-40); cc.partial = []; } else cc.partial = partial.slice(); }
    const heardWords = cc.final.concat(cc.partial);
    cc.stats.words = heardWords.length;
    let r = A.alignStep(cc.tok.spoken, Math.round(cc.asrPos), heardWords);
    if ((!r || !r.moved) && (cc.stalled || !r) && A.resyncStep) {   // lost: look for ≥3 consecutive script words anywhere in the beat
      const rs = A.resyncStep(cc.tok.spoken, heardWords, { near: Math.round(cc.asrPos) });
      if (rs && rs.pos !== Math.round(cc.asrPos)) { r = { pos: rs.pos, score: rs.score, moved: true }; cc.stats.resyncs = (cc.stats.resyncs || 0) + 1; }
    }
    if (r && r.moved) {
      if (r.pos > cc.asrPos) glow(Math.round(cc.asrPos), r.pos); else glow(Math.max(0, r.pos - 3), r.pos);
      if (cc.stalled) { cc.stalled = false; cc.speakSince = performance.now(); info(); }
      cc.asrPos = r.pos; cc.asrAt = performance.now(); cc.stats.moves++;
      if (cc.mode === "follow" && cc.running && !cc.paused) {
        cc.pos = clamp(r.pos, 0, cc.tok.spoken.length); if (cc.pacer) cc.pacer.pos = cc.pos; kick();
        checkAdvance();
      }
    } else if (r) cc.asrAt = performance.now();
    return r;
  }
  /* auto next slide (Voice follow + "Auto next slide"): once the beat's final word was MATCHED by the recogniser
     (asrPos — never the pace estimate, so never mid-sentence), advance after 0.6 s, or sooner when a pause follows.
     Evaluated on every recognition and every mic level frame; a timer re-checks in case frames stop. Manual Next still works. */
  function checkAdvance() {
    const F = window.KhPrompterFlow;
    if (!F || !cc.on || !cc.tok || !cc.tok.spoken.length) return false;
    if (!cc.adv) cc.adv = F.createAdvance();
    const enabled = cc.mode === "follow" && cc.running && !cc.paused && !!pv("ccAutoNext") && !!pv("ccVoice");
    const fire = F.advanceStep(cc.adv, { pos: Math.round(cc.asrPos), total: cc.tok.spoken.length, t: performance.now() / 1000,
      speaking: !!(cc.pacer && cc.pacer.speaking), enabled });
    clearTimeout(cc.nextTimer);
    if (fire) {
      cc.stats.autoNext = (cc.stats.autoNext || 0) + 1;
      if ($("bNext")) $("bNext").click();
      return true;
    }
    if (enabled && cc.adv.reachedAt != null) cc.nextTimer = setTimeout(checkAdvance, 120);
    return false;
  }
  async function startAsr() {
    try {
      const r = await (await fetch("/live/asr/start", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" })).json();
      if (!cc.on || cc.mode !== "follow") { if (r && r.ok) stopAsr(r.id); return; }
      if (!r || !r.ok) { asrFailed(r && r.reason); return; }
      cc.asr = r; cc.followAt = performance.now();
      if (cc.audio && cc.audio.node) cc.audio.node.port.postMessage({ pcm: true });
    } catch (e) { asrFailed("the Studio server did not answer"); }
  }
  function stopAsr(id) {
    const sid = id || (cc.asr && cc.asr.id); if (!id) cc.asr = null;
    if (!sid) return Promise.resolve(null);
    return fetch("/live/asr/stop", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: sid }) })
      .then((r) => r.json()).then((j) => { cc.lastAsr = j; return j; }).catch(() => null);
  }
  function asrFailed(why) {
    if (cc.mode !== "follow") return;
    cc.asr = null; cc.mode = "pace"; cc.reason = (why || "voice follow stopped") + " — following your voice level instead";
    if (cc.audio && cc.audio.node) cc.audio.node.port.postMessage({ pcm: false });
    info(); syncPanel();
  }

  // ------------------------------------------------------------------ engine: pick the mode, start mic + recogniser
  async function startEngine() {
    const tok = ++cc.engineTok;
    cc.mode = "starting"; cc.reason = "";
    cc.pacer = A.createPacer({ wpm: +pv("ccWpm") || 150 });
    cc.pacer.pos = cc.pos; cc.beatVoiced = 0;
    const pref = pv("ccVoice") ? pv("ccMode") : (pv("ccMode") === "manual" ? "manual" : "pace");
    let asr = null;
    if (pref === "auto" || pref === "follow") {
      try { asr = await (await fetch("/live/asr/status", { cache: "no-store" })).json(); } catch (_) { asr = null; }
    }
    cc.asrStatus = asr;
    if (tok !== cc.engineTok || !cc.on) return;
    let mic = false;
    if (pref !== "manual") mic = await audioOn(!!(asr && asr.engine));
    if (tok !== cc.engineTok || !cc.on) { audioOff(); return; }
    const m = A.chooseMode(pref, asr, mic);
    cc.mode = m.mode; cc.reason = m.reason;
    if (cc.mode === "follow" && !(cc.audio && cc.audio.pcm)) { cc.mode = "pace"; cc.reason = "this browser cannot tap the microphone for voice follow — following your voice level instead"; }
    if (cc.mode === "follow") startAsr();
    else if (cc.audio && cc.audio.node) cc.audio.node.port.postMessage({ pcm: false });
    if (cc.mode === "pace" && mic && (pref === "auto" || pref === "follow") && asr && !asr.engine && asr.reason && !/switched off/.test(asr.reason)) autoInstall(tok);
    info(); syncPanel(); kick();
  }
  /* P8: no model yet → the Studio installs it by itself (POST /live/asr/model/install: the vosk package if missing, then
     the small en / fa model), the chip shows "Model downloading n%", and voice follow starts the moment it is ready.
     Offline from then on. An install that fails or is switched off leaves voice pace running, with the reason. */
  async function autoInstall(tok) {
    let st = null;
    try { st = await (await fetch("/live/asr/model/install", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" })).json(); } catch (_) { return; }
    const busy = (x) => x && /^(installing|downloading|unpacking)$/.test(x.state);
    const poll = async () => {
      if (tok !== cc.engineTok || !cc.on) { cc.install = null; return; }
      if (!st || st.state === "off") { cc.install = null; info(); return; }
      if (st.state === "error") { cc.install = null; cc.reason = "the speech model could not be installed (" + (st.error || "error") + ") — following your voice level instead"; info(); syncPanel(); return; }
      if (st.state === "done" || st.installed) { cc.install = null; cc.stats.installed = (cc.stats.installed || 0) + 1; restartEngine(); return; }
      cc.install = { state: st.state === "installing" ? "downloading" : st.state, progress: st.progress || 0 };
      if (st.state === "unpacking") cc.install.progress = 100;
      info();
      await new Promise((r) => setTimeout(r, 600));
      try { st = await (await fetch("/live/asr/model/status", { cache: "no-store" })).json(); } catch (_) { st = null; }
      poll();
    };
    if (busy(st) || (st && (st.state === "done" || st.installed))) poll();
  }
  function stopEngine() {
    cc.engineTok++;
    const done = stopAsr();
    audioOff();
    cc.queue = []; cc.queued = 0;
    return done;
  }
  function restartEngine() { stopEngine(); if (cc.on) startEngine(); }
  cc.engineTok = 0;

  // ------------------------------------------------------------------ desktop window / full screen
  function screen(on) {
    const d = window.khordegirDesktop;
    const full = on && !!pv("ccFullscreen");
    if (d && d.camClose) { d.camClose(on, { fullscreen: full }); return; }
    try {
      if (full && !document.fullscreenElement && document.documentElement.requestFullscreen) {
        document.documentElement.requestFullscreen({ navigationUI: "hide" }).then(() => { cc.fsByUs = true; }).catch(() => {});
      } else if (!full && cc.fsByUs && document.fullscreenElement && document.exitFullscreen) { document.exitFullscreen().catch(() => {}); cc.fsByUs = false; }
    } catch (_) {}
  }

  // ------------------------------------------------------------------ on / off
  function enter(auto) {
    if (cc.on) return;
    if (!A) return;
    build();
    cc.on = true; cc.auto = !!auto; cc.paused = false;
    cc.running = !S().countingDown;   // rehearsal (C) or mid-take: scroll now; from a countdown: at "rolling"
    document.body.classList.add("camclose");
    migrateV2(); voiceBtn(); layout(); loadBeat(); screen(true); startEngine(); wake(); kick();
    if (S().rec && !S().countingDown) thumb(true);   // entered mid-take
  }
  function exit() {
    if (!cc.on) return;
    cc.on = false; cc.auto = false; cc.running = false;
    document.body.classList.remove("camclose", "cc-reveal"); thumb(false);
    if ($("ccPanel")) $("ccPanel").hidden = true;
    stopEngine(); screen(false);
    if (S().fitPrompter) S().fitPrompter();
  }
  const toggle = () => (cc.on ? exit() : enter(false));
  function thumb(on) {
    const ok = on && cc.on && !(S().stageCaptured && S().stageCaptured());
    document.body.classList.toggle("cc-rec", !!ok);
    if (!ok) { document.body.classList.remove("cc-big"); clearTimeout(cc.bigTimer); }
  }
  // the Studio's take: countdown → rolling → pause / resume → stop
  function onTake(phase, o) {
    if (phase === "countdown") {
      if (!cc.on && pv("ccAuto") && !(navigator.webdriver && !pv("ccAutoInTests"))) enter(true);
      if (cc.on) { cc.running = false; if (cc.pacer) { cc.pacer.floor = null; cc.pacer.calib = []; cc.pacer.calibT = 0; } loadBeat(); info(); }
    } else if (phase === "rolling") {
      if (!cc.on) return;
      cc.running = true; togglePause(false); kick(); info(); thumb(true);
    } else if (phase === "pause" || phase === "resume") {
      if (cc.on) togglePause(phase === "pause");
    } else if (phase === "stop") {
      if (!cc.on) return;
      cc.running = false; info(); thumb(false);
      if (cc.auto && !(o && o.retake)) exit();
    }
  }

  // ------------------------------------------------------------------ keys (capture phase, registered before studio.js)
  window.addEventListener("keydown", (ev) => {
    const tag = (ev.target && ev.target.tagName) || "";
    const typing = (tag === "INPUT" && !/^(checkbox|radio|button|range)$/i.test(ev.target.type || "")) || tag === "TEXTAREA" || tag === "SELECT" || (ev.target && ev.target.isContentEditable);
    if (typing || document.querySelector("dialog[open]:not(.floating)")) return;
    if (ev.ctrlKey || ev.metaKey || ev.altKey) return;
    const k = ev.key;
    if (!cc.on) {
      if ((k === "c" || k === "C") && !ev.repeat && !keyTaken(k)) { ev.preventDefault(); ev.stopImmediatePropagation(); enter(false); }
      return;
    }
    let hit = true;
    if (k === "Escape") { if ($("ccPanel") && !$("ccPanel").hidden) $("ccPanel").hidden = true; else exit(); }
    else if (k === " " || k === "Spacebar") { if (!ev.repeat) togglePause(); }
    else if (k === "ArrowDown") nudge(1);
    else if (k === "ArrowUp") nudge(-1);
    else if (k === "d" || k === "D") nudge(1);       // a foot pedal / clicker set to D / U: a line on / back
    else if (k === "u" || k === "U") nudge(-1);
    else if (k === "+" || k === "=") speed(10);
    else if (k === "-" || k === "_") speed(-10);
    else if (k === "v" || k === "V") { if (!ev.repeat) cycleMode(); }
    else if ((k === "c" || k === "C") && !keyTaken(k)) { if (!ev.repeat) exit(); }
    else hit = false;
    if (hit) { ev.preventDefault(); ev.stopImmediatePropagation(); wake(); }
  }, true);
  // a key the user bound to something else in Preferences → Keys keeps that meaning
  function keyTaken(k) {
    const keys = (prefs() || {}).keys || {};
    return Object.values(keys).some((v) => String(v || "").split(/\s*,\s*/).includes(k));
  }

  window.KhCamClose = {
    enter, exit, toggle, onTake, onBeat, isOn: () => cc.on,
    // tests / diagnostics
    _hear: (final, partial) => hear(final || [], partial || [], false),
    state: () => ({ on: cc.on, auto: cc.auto, running: cc.running, paused: cc.paused, mode: cc.mode, reason: cc.reason, beat: cc.beat,
      pos: cc.pos, asrPos: cc.asrPos, words: cc.tok ? cc.tok.spoken.length : 0, line: cc.lines.length ? A.lineIndexOf(cc.lines, tokOf(cc.pos)) : 0,
      lines: cc.lines.length, scroll: cc.scroll, layout: reverse() ? "reverse" : "classic",
      flow: (cc.fblocks || []).map((b, i) => ({ i, show: b.classList.contains("show"), order: +b.style.order || 0, opacity: +b.style.opacity, past: b.classList.contains("past") })).filter((x) => x.show).sort((a, b) => a.order - b.order), wpm: cc.pacer ? cc.pacer.wpm : +pv("ccWpm"), floor: cc.pacer ? cc.pacer.floor : null,
      speaking: !!(cc.pacer && cc.pacer.speaking), stalled: !!cc.stalled, micPick: pv("ccMic") || "", micUsed: cc.micUsed || "", micTrack: cc.audio && cc.audio.stream.getAudioTracks()[0] ? (cc.audio.stream.getAudioTracks()[0].getSettings().deviceId || "") : "", meter: cc.meterPct || 0, heard: document.querySelectorAll("#ccStrip .ccw.heard").length, voice: !!pv("ccVoice"), status: $("ccStatus") ? $("ccStatus").textContent : "", thumb: document.body.classList.contains("cc-rec"), install: cc.install ? Object.assign({}, cc.install) : null, autoNext: !!pv("ccAutoNext"), asr: cc.asr ? cc.asr.engine : null, stats: Object.assign({}, cc.stats), lastAsr: cc.lastAsr || null }),
    _frame: (db, dt) => onFrame({ db, dt }),
    _setPos: (p) => { cc.pos = p; syncAfterManual(); },
  };
})();
