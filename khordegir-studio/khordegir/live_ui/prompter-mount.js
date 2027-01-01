/* Prompter v2 — the mountable voice-follow prompter (P10): one module for every recording surface that is not the
   /studio dock (camera-close.js): the editor's recording window (editor/recording-studio-ui.js) and the phone /prompter
   page. Same behaviour and the same pure parts as the Studio:

   * prompter-align.js — tokenising, the matcher (alignStep + resyncStep after a stall), the voice-level pacer;
   * prompter-flow.js — the centred width, reverse flow (current line on top, spoken lines below, dimmed by age, faded
     out — never removed instantly), auto next slide after the beat's last matched words (0.6 s grace);
   * prompter-mic-worklet.js — the mic tap (level + 16 kHz PCM) in a separate, muted audio graph: nothing reaches a take;
   * the offline recogniser through /live/asr/* (Python Studio server, or the editor server's bridge to it), with the
     model installed by itself on first use (/live/asr/model/install).

   Status chip (never a silent fallback): Listening ● · Recogniser stalled — resyncing · Model downloading n% ·
   Fallback: voice level · Mic not found · Voice level · Manual. A mic level meter and a brief glow on recognised words.

   Browser: window.KhPrompterMount.mount(host, opts) → controller { setText, setRunning, setVoice, next, state, destroy }.
   opts: { base: "" (server origin for /live/asr and the worklet), text, onNext(), micStream() → MediaStream | null,
           micDeviceId, voice: true, autoNext: true, layout: "reverse" | "classic", past: 4, fontSize: 40, width: 100,
           lines: 3, wpm: 150, running: true } */
(function () {
  "use strict";
  const A = () => window.KhPrompterAlign, F = () => window.KhPrompterFlow;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const esc = (t) => String(t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const CSS = `
.khpm { position: relative; left: 50%; transform: translateX(-50%); width: var(--khpm-w, 100%); max-width: 100%; height: var(--khpm-h, 160px);
  overflow: hidden; background: var(--p-bg, #0b0b0d); color: var(--p-fg, #f4f1ea); border-radius: 12px; font-family: Inter, system-ui, sans-serif; }
.khpm-view { position: absolute; inset: 0 0 20px 0; overflow: hidden; }
.khpm.mirror .khpm-view { transform: scaleX(-1); }
.khpm-measure, .khpm-flow { position: absolute; left: 0; right: 0; top: 0; padding: 2px 2%; text-align: center; font-size: var(--khpm-fs, 40px);
  line-height: 1.25; font-weight: 600; word-break: break-word; }
.khpm-measure { visibility: hidden; }
.khpm.classic .khpm-measure { visibility: visible; transition: transform .2s ease-out; }
.khpm.classic .khpm-flow { display: none; }
.khpm-flow { display: flex; flex-direction: column; }
.khpm .ccl { order: 99; opacity: 0; max-height: 0; overflow: hidden; transition: opacity .45s ease, max-height .45s ease, font-size .3s; }
.khpm .ccl.show { max-height: 2.6em; }
.khpm .ccl.past { font-size: .8em; }
.khpm .ccl.past .ccw.done { opacity: 1; }
.khpm .ccw.done { opacity: .45; }
.khpm .ccw.cur { color: var(--p-acc, #ffcc4d); text-decoration: underline; text-decoration-thickness: .06em; text-underline-offset: .14em; }
.khpm .ccw.heard { color: #fff; opacity: 1; text-decoration: underline; text-decoration-color: rgba(123,224,123,.9); text-shadow: 0 0 .35em rgba(123,224,123,.55); }
.khpm .cccue { color: var(--p-acc, #ffcc4d); font-weight: 400; font-size: .55em; vertical-align: middle; opacity: .8; }
.khpm .ccl.end { font-size: .7em; }
.khpm-info { position: absolute; left: 0; right: 0; bottom: 0; height: 20px; display: flex; gap: 6px; align-items: center; justify-content: flex-end; padding: 0 8px;
  font: 11px/1.2 Inter, system-ui, sans-serif; }
.khpm-info > * { background: rgba(0,0,0,.35); padding: 1px 6px; border-radius: 6px; }
.khpm-meter { display: none; width: 46px; height: 7px; padding: 0 !important; border-radius: 4px; overflow: hidden; background: rgba(255,255,255,.12) !important; }
.khpm.mic .khpm-meter { display: inline-block; }
.khpm-meter i { display: block; height: 100%; width: 0; background: #7be07b; transition: width .06s linear; }
.khpm-meter.talk i { background: var(--p-acc, #ffcc4d); }
.khpm-status { font-weight: 600; } .khpm-status.ok { color: #7be07b; } .khpm-status.warn { color: #ffb454; } .khpm-status.bad { color: #ff8a8a; }
.khpm-voice { border: 1px solid rgba(255,255,255,.25); color: inherit; cursor: pointer; font: inherit; }
.khpm-voice.on { color: var(--p-acc, #ffcc4d); border-color: var(--p-acc, #ffcc4d); }`;

  function mount(host, opts) {
    if (!host) throw new Error("KhPrompterMount.mount: no host element");
    const o = Object.assign({ base: "", voice: true, autoNext: true, layout: "reverse", past: 4, fontSize: 40, width: 100, lines: 3, wpm: 150, running: true }, opts || {});
    if (!document.getElementById("khpmCss")) { const st = document.createElement("style"); st.id = "khpmCss"; st.textContent = CSS; document.head.appendChild(st); }
    const root = document.createElement("div");
    root.className = "khpm" + (o.layout === "classic" ? " classic" : ""); root.setAttribute("role", "region"); root.setAttribute("aria-label", "Voice-follow prompter");
    root.innerHTML = '<div class="khpm-view"><div class="khpm-measure" dir="auto"></div><div class="khpm-flow" dir="auto"></div></div>'
      + '<div class="khpm-info"><span class="khpm-meter" title="Microphone level"><i></i></span><span class="khpm-status" role="status"></span>'
      + '<button type="button" class="khpm-voice" aria-pressed="true" title="Voice follow: scroll by your words and go to the next slide after its last word">🎙 Voice follow</button></div>';
    host.appendChild(root);
    const q = (s) => root.querySelector(s);
    const M = q(".khpm-measure"), FL = q(".khpm-flow");
    const c = { on: true, running: !!o.running, voice: !!o.voice, mode: "starting", reason: "", text: "", tok: null, pos: 0, asrPos: 0, asrAt: 0, followAt: 0,
      lines: [], words: [], fwords: [], fblocks: [], final: [], partial: [], pacer: null, audio: null, asr: null, asrFails: 0, inflight: false, queue: [], queued: 0,
      engineTok: 0, adv: null, stalled: false, install: null, speakSince: 0, quietAt: 0, meterPct: 0, stats: { frames: 0, posts: 0, moves: 0, resyncs: 0, autoNext: 0, stalls: 0, lat: [] } };
    const url = (p) => (o.base || "") + p;

    function sizes() {
      root.style.setProperty("--khpm-fs", clamp(+o.fontSize || 40, 14, 140) + "px");
      root.style.setProperty("--khpm-h", Math.ceil(clamp(+o.lines || 3, 1, 6) * (+o.fontSize || 40) * 1.25 + 26) + "px");
      root.style.setProperty("--khpm-w", (F() ? F().clampWidth(+o.width || 100) : clamp(+o.width || 100, 30, 100)) + "%");
    }
    function render() {
      const T = c.tok;
      if (!T || !T.spoken.length) {
        M.innerHTML = `<span class="cccue">${esc(c.text || "(visual beat — no narration)")}</span>`; c.words = []; c.lines = [];
        FL.innerHTML = `<div class="ccl show" style="order:0;opacity:1">${M.innerHTML}</div>`; c.fblocks = []; c.fwords = [];
        return;
      }
      M.innerHTML = T.tokens.map((t, i) => (t.cue ? `<span class="cccue" data-t="${i}">⏸ ${esc(t.text.replace(/^[\[(]|[\])]$/g, ""))}</span>` : `<span class="ccw" data-t="${i}">${esc(t.text)}</span>`)).join(" ");
      c.words = Array.from(M.querySelectorAll(".ccw, .cccue"));
      measure();
    }
    function measure() {
      if (!c.words.length) return;
      c.lines = A().groupLines(c.words.map((el) => el.offsetTop));
      FL.innerHTML = ""; c.fwords = []; c.fblocks = [];
      c.lines.forEach((L) => {
        const d = document.createElement("div"); d.className = "ccl";
        for (let i = L.first; i <= L.last; i++) { const w = c.words[i].cloneNode(true); c.fwords[i] = w; d.appendChild(w); d.appendChild(document.createTextNode(" ")); }
        FL.appendChild(d); c.fblocks.push(d);
      });
      const e = document.createElement("div"); e.className = "ccl end"; e.textContent = o.nextLabel ? o.nextLabel() : "— end —"; FL.appendChild(e); c.fblocks.push(e);
      paint(true);
    }
    const tokOf = (pos) => { const T = c.tok; if (!T || !T.spoken.length) return 0; return T.owner[clamp(Math.floor(pos), 0, T.spoken.length - 1)]; };
    let painted = { cur: -2, done: -2, line: -2 };
    function paint(force) {
      const T = c.tok; if (!T || !T.spoken.length || !c.words.length) return;
      const end = c.pos >= T.spoken.length, cur = end ? -1 : tokOf(c.pos), done = end ? T.tokens.length : cur;
      if (force || painted.cur !== cur || painted.done !== done) {
        c.words.forEach((el, i) => { el.classList.toggle("done", i < done); el.classList.toggle("cur", i === cur); });
        c.fwords.forEach((el, i) => { if (el) { el.classList.toggle("done", i < done); el.classList.toggle("cur", i === cur); } });
      }
      const li = end ? c.lines.length : A().lineIndexOf(c.lines, cur);
      if (force || li !== painted.line) {
        if (o.layout === "classic") { const L = c.lines[Math.min(li, c.lines.length - 1)]; M.style.transform = `translateY(${-Math.max(0, (L ? L.top : 0) - 2)}px)`; }
        else if (F()) {
          const rows = F().reverseFlowLines(c.fblocks, li, +o.past || 4), shown = new Map(rows.map((r, k) => [r.idx, { r, k }]));
          c.fblocks.forEach((b, i) => {
            const h = shown.get(i);
            if (h) { b.classList.add("show"); b.classList.toggle("past", h.r.role === "past"); b.style.order = String(h.k); b.style.opacity = String(h.r.opacity); }
            else { b.classList.remove("show"); b.style.opacity = "0"; b.style.order = i > li ? "99" : "98"; }
          });
        }
      }
      painted = { cur, done, line: li };
    }

    function statusOf() {
      if (c.install && /downloading|unpacking/.test(c.install.state)) return ["Model downloading " + Math.round(c.install.progress || 0) + "%", "warn"];
      if (c.mode === "starting") return ["… starting", ""];
      if (c.mode === "follow") return c.stalled ? ["Recogniser stalled — resyncing", "warn"] : ["Listening ●", "ok"];
      if (/no microphone|mic(rophone)? not/i.test(c.reason)) return ["Mic not found", "bad"];
      if (c.mode === "pace") return c.reason ? ["Fallback: voice level", "warn"] : ["Voice level", ""];
      return ["Manual", ""];
    }
    function info() {
      const s = q(".khpm-status"), [t, k] = statusOf(); s.textContent = t; s.className = "khpm-status " + k; s.title = c.reason || "";
      const b = q(".khpm-voice"); b.classList.toggle("on", c.voice); b.setAttribute("aria-pressed", c.voice ? "true" : "false");
      b.textContent = c.voice ? "🎙 Voice follow" : "🎙 Voice follow: off";
      root.classList.toggle("mic", !!c.audio);
    }
    function meter(db) {
      const pct = clamp(Math.round(((isFinite(db) ? db : -120) + 60) / 54 * 100), 0, 100), m = q(".khpm-meter");
      if (pct !== c.meterPct) { m.firstChild.style.width = pct + "%"; c.meterPct = pct; }
      m.classList.toggle("talk", !!(c.pacer && c.pacer.speaking));
    }
    function stallCheck(p) {
      const now = performance.now();
      if (p.speaking) { if (!c.speakSince) c.speakSince = now; c.quietAt = 0; }
      else { if (!c.quietAt) c.quietAt = now; if (c.speakSince && now - c.quietAt > 800) c.speakSince = 0; }
      const st = c.mode === "follow" && c.running && !!c.speakSince && now - Math.max(c.asrAt, c.speakSince, c.followAt) > 2000;
      if (st !== c.stalled) { c.stalled = st; if (st) c.stats.stalls++; info(); }
    }
    function glow(a, b) {
      if (b <= a) return;
      const x = tokOf(a), y = tokOf(b - 1);
      for (let i = x; i <= y && i - x < 12; i++) [c.words[i], c.fwords[i]].forEach((el) => {
        if (!el) return; el.classList.add("heard"); clearTimeout(el._hg); el._hg = setTimeout(() => el.classList.remove("heard"), 700);
      });
    }

    // ---------------------------------------------------------------- audio (muted graph: the take never hears it)
    async function micStream() {
      const s = o.micStream ? o.micStream() : null;
      if (s && s.getAudioTracks && s.getAudioTracks().some((t) => t.readyState === "live")) return { stream: s, own: false };
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) return null;
      const k = { echoCancellation: false, noiseSuppression: false, autoGainControl: false };
      if (o.micDeviceId) k.deviceId = { exact: o.micDeviceId };
      try { return { stream: await navigator.mediaDevices.getUserMedia({ audio: k }), own: true }; }
      catch (_) { try { return { stream: await navigator.mediaDevices.getUserMedia({ audio: true }), own: true }; } catch (e) { return null; } }
    }
    async function audioOn(pcm) {
      const got = await micStream(); if (!got) return false;
      const AC = window.AudioContext || window.webkitAudioContext; if (!AC) return false;
      const ctx = new AC(); if (ctx.state === "suspended") ctx.resume().catch(() => {});
      const src = ctx.createMediaStreamSource(got.stream), a = { ctx, src, node: null, own: got.own, stream: got.stream, timer: 0, pcm: false };
      try {
        await ctx.audioWorklet.addModule(url("/live_ui/prompter-mic-worklet.js?v=20270101a"));
        const node = new AudioWorkletNode(ctx, "kh-prompter-mic", { processorOptions: { pcm: !!pcm, frameSec: 0.05 } });
        node.port.onmessage = (e) => onFrame(e.data);
        const mute = ctx.createGain(); mute.gain.value = 0; src.connect(node); node.connect(mute); mute.connect(ctx.destination);
        a.node = node; a.pcm = !!pcm;
      } catch (_) {
        const an = ctx.createAnalyser(); an.fftSize = 2048; src.connect(an); const buf = new Float32Array(an.fftSize); let t = performance.now();
        a.timer = setInterval(() => { an.getFloatTimeDomainData(buf); let s = 0; for (let i = 0; i < buf.length; i++) s += buf[i] * buf[i];
          const now = performance.now(); onFrame({ db: 20 * Math.log10(Math.sqrt(s / buf.length) + 1e-7), dt: (now - t) / 1000 }); t = now; }, 50);
      }
      c.audio = a; return true;
    }
    function audioOff() {
      const a = c.audio; c.audio = null; if (!a) return;
      clearInterval(a.timer);
      try { if (a.node) { a.node.port.onmessage = null; a.node.disconnect(); } a.src.disconnect(); } catch (_) {}
      a.ctx.close().catch(() => {}); if (a.own) a.stream.getTracks().forEach((t) => t.stop());
    }
    function onFrame(m) {
      if (!c.on || !m || !c.pacer) return;
      c.stats.frames++;
      const p = c.pacer, before = p.pos, moving = c.running && c.mode !== "manual";
      p.paused = !moving; A().pacerStep(p, m.db, m.dt); meter(m.db); stallCheck(p);
      if (moving && c.tok) {
        if (c.mode === "follow" && performance.now() - c.asrAt <= 2000) p.pos = Math.min(p.pos, c.asrPos + 2.5);
        if (p.pos !== before) { c.pos = clamp(p.pos, 0, c.tok.spoken.length); paint(false); }
      }
      if (m.pcm && c.asr) queuePcm(m.pcm);
      if (c.adv && c.adv.reachedAt != null) checkAdvance();
    }
    function queuePcm(buf) {
      c.queue.push(new Int16Array(buf)); c.queued += buf.byteLength;
      while (c.queued > 64000 && c.queue.length > 1) c.queued -= c.queue.shift().byteLength;
      if (!c.inflight && c.queued >= 3200) sendPcm();     // 100 ms chunks (latency target ≤ 300 ms)
    }
    async function sendPcm() {
      if (!c.asr || !c.queue.length) return;
      const n = c.queue.reduce((s, x) => s + x.length, 0), body = new Int16Array(n); let off = 0;
      c.queue.forEach((x) => { body.set(x, off); off += x.length; }); c.queue = []; c.queued = 0; c.inflight = true;
      const sid = c.asr.id, t0 = performance.now();
      try {
        const r = await fetch(url("/live/asr/feed?id=" + encodeURIComponent(sid)), { method: "POST", body: body.buffer, headers: { "Content-Type": "application/octet-stream" } });
        const j = await r.json().catch(() => ({})); c.stats.posts++;
        if (!c.asr || c.asr.id !== sid) return;
        if (!j.ok) throw new Error(j.error || "recogniser error");
        c.asrFails = 0; c.stats.lat.push(performance.now() - t0); if (c.stats.lat.length > 200) c.stats.lat.shift();
        hear(j.final || [], j.partial || [], !!j.window);
      } catch (e) { if (++c.asrFails >= 4) asrFailed(String(e && e.message || e)); }
      finally { c.inflight = false; if (c.queued >= 3200) sendPcm(); }
    }
    function hear(final, partial, windowed) {
      if (!c.tok || !c.tok.spoken.length) return null;
      if (windowed) { c.final = []; c.partial = partial.slice(); }
      else if (final.length) { c.final = c.final.concat(final).slice(-40); c.partial = []; } else c.partial = partial.slice();
      const heard = c.final.concat(c.partial);
      let r = A().alignStep(c.tok.spoken, Math.round(c.asrPos), heard);
      if ((!r || !r.moved) && (c.stalled || !r) && A().resyncStep) {
        const rs = A().resyncStep(c.tok.spoken, heard, { near: Math.round(c.asrPos) });
        if (rs && rs.pos !== Math.round(c.asrPos)) { r = { pos: rs.pos, score: rs.score, moved: true }; c.stats.resyncs++; }
      }
      if (r && r.moved) {
        glow(r.pos > c.asrPos ? Math.round(c.asrPos) : Math.max(0, r.pos - 3), r.pos);
        if (c.stalled) { c.stalled = false; c.speakSince = performance.now(); info(); }
        c.asrPos = r.pos; c.asrAt = performance.now(); c.stats.moves++;
        if (c.mode === "follow" && c.running) { c.pos = clamp(r.pos, 0, c.tok.spoken.length); if (c.pacer) c.pacer.pos = c.pos; paint(false); checkAdvance(); }
      } else if (r) c.asrAt = performance.now();
      return r;
    }
    function checkAdvance() {
      if (!F() || !c.tok || !c.tok.spoken.length) return false;
      if (!c.adv) c.adv = F().createAdvance();
      const enabled = c.mode === "follow" && c.running && c.voice && !!o.autoNext;
      const fire = F().advanceStep(c.adv, { pos: Math.round(c.asrPos), total: c.tok.spoken.length, t: performance.now() / 1000, speaking: !!(c.pacer && c.pacer.speaking), enabled });
      clearTimeout(c.nextTimer);
      if (fire) { c.stats.autoNext++; if (o.onNext) o.onNext(); return true; }
      if (enabled && c.adv.reachedAt != null) c.nextTimer = setTimeout(checkAdvance, 120);
      return false;
    }
    async function startAsr(tok) {
      try {
        const r = await (await fetch(url("/live/asr/start"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(c.tok ? { lang: c.tok.lang } : {}) })).json();
        if (tok !== c.engineTok || c.mode !== "follow") { if (r && r.ok) stopAsr(r.id); return; }
        if (!r || !r.ok) { asrFailed(r && r.reason); return; }
        c.asr = r; c.followAt = performance.now();
        if (c.audio && c.audio.node) c.audio.node.port.postMessage({ pcm: true });
      } catch (_) { asrFailed("the Studio server did not answer"); }
    }
    function stopAsr(id) {
      const sid = id || (c.asr && c.asr.id); if (!id) c.asr = null; if (!sid) return;
      fetch(url("/live/asr/stop"), { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ id: sid }) }).catch(() => {});
    }
    function asrFailed(why) {
      if (c.mode !== "follow") return;
      c.asr = null; c.mode = "pace"; c.reason = (why || "voice follow stopped") + " — following your voice level instead";
      if (c.audio && c.audio.node) c.audio.node.port.postMessage({ pcm: false }); info();
    }
    async function autoInstall(tok) {
      let st = null;
      try { st = await (await fetch(url("/live/asr/model/install"), { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" })).json(); } catch (_) { return; }
      while (tok === c.engineTok && c.on && st) {
        if (st.state === "done" || st.installed) { c.install = null; restart(); return; }
        if (!/^(installing|downloading|unpacking)$/.test(st.state)) { c.install = null; if (st.state === "error") c.reason = "the speech model could not be installed (" + (st.error || "error") + ") — following your voice level instead"; info(); return; }
        c.install = { state: st.state === "installing" ? "downloading" : st.state, progress: st.state === "unpacking" ? 100 : st.progress || 0 }; info();
        await new Promise((r) => setTimeout(r, 600));
        try { st = await (await fetch(url("/live/asr/model/status"), { cache: "no-store" })).json(); } catch (_) { st = null; }
      }
    }
    async function start() {
      const tok = ++c.engineTok;
      c.mode = "starting"; c.reason = ""; c.stalled = false; info();
      c.pacer = A().createPacer({ wpm: +o.wpm || 150 }); c.pacer.pos = c.pos;
      let asr = null;
      if (c.voice) { try { asr = await (await fetch(url("/live/asr/status" + (c.tok ? "?lang=" + c.tok.lang : "")), { cache: "no-store" })).json(); } catch (_) { asr = { engine: null, reason: "the Studio server is not reachable for voice follow" }; } }
      if (tok !== c.engineTok || !c.on) return;
      const mic = await audioOn(!!(asr && asr.engine));
      if (tok !== c.engineTok || !c.on) { audioOff(); return; }
      const m = A().chooseMode(c.voice ? "auto" : "pace", asr, mic);
      c.mode = m.mode; c.reason = m.reason;
      if (c.mode === "follow" && !(c.audio && c.audio.pcm)) { c.mode = "pace"; c.reason = "this browser cannot tap the microphone for voice follow — following your voice level instead"; }
      if (c.mode === "follow") startAsr(tok);
      else if (c.audio && c.audio.node) c.audio.node.port.postMessage({ pcm: false });
      if (c.mode === "pace" && mic && c.voice && asr && !asr.engine && asr.reason && !/switched off|not reachable/.test(asr.reason)) autoInstall(tok);
      info();
    }
    function stop() { c.engineTok++; stopAsr(); audioOff(); c.queue = []; c.queued = 0; c.install = null; }
    function restart() { stop(); if (c.on) start(); }
    function setText(text) {
      c.text = String(text || ""); c.tok = A().tokenize(c.text);
      c.pos = 0; c.asrPos = 0; c.asrAt = 0; c.followAt = performance.now(); c.final = []; c.partial = []; c.stalled = false;
      clearTimeout(c.nextTimer); c.adv = F() ? F().createAdvance() : null; if (c.pacer) c.pacer.pos = 0;
      render(); info();
    }
    q(".khpm-voice").addEventListener("click", () => { c.voice = !c.voice; if (o.onVoice) o.onVoice(c.voice); info(); restart(); });
    let ro = null; if (window.ResizeObserver) { ro = new ResizeObserver(() => { if (c.on) measure(); }); ro.observe(root); }
    sizes(); setText(o.text || ""); start();
    const pct = (arr, p) => { if (!arr.length) return null; const s = arr.slice().sort((x, y) => x - y); return Math.round(s[Math.min(s.length - 1, Math.floor(p * s.length))]); };
    return {
      el: root,
      setText,
      setRunning: (on) => { c.running = !!on; if (c.pacer) c.pacer.paused = !on; info(); },
      setVoice: (on) => { c.voice = !!on; info(); restart(); },
      setOptions: (x) => { Object.assign(o, x || {}); root.classList.toggle("classic", o.layout === "classic"); root.classList.toggle("mirror", !!o.mirror); sizes(); requestAnimationFrame(measure); },
      hear: (f, p) => hear(f || [], p || [], false),
      frame: (db, dt) => onFrame({ db, dt }),
      state: () => ({ mode: c.mode, reason: c.reason, status: q(".khpm-status").textContent, voice: c.voice, running: c.running, pos: c.pos, asrPos: c.asrPos,
        words: c.tok ? c.tok.spoken.length : 0, lines: c.lines.length, stalled: c.stalled, meter: c.meterPct, install: c.install ? Object.assign({}, c.install) : null,
        layout: o.layout === "classic" ? "classic" : "reverse",
        flow: c.fblocks.map((b, i) => ({ i, show: b.classList.contains("show"), order: +b.style.order || 0, opacity: +b.style.opacity })).filter((x) => x.show).sort((a, b) => a.order - b.order),
        stats: Object.assign({}, c.stats, { lat: undefined, latP50: pct(c.stats.lat, 0.5), latP95: pct(c.stats.lat, 0.95) }) }),
      destroy: () => { c.on = false; stop(); clearTimeout(c.nextTimer); if (ro) ro.disconnect(); root.remove(); },
    };
  }
  window.KhPrompterMount = { mount };
})();
