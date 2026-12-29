/* Export → 🎧 Listen to the mix — hear the finished video's SOUND before exporting: your voice through the chosen
 * Podcast voice preset + loudness (or your own enhanced voice file), the background music under it (level, ducking,
 * fades), and the export's true-peak limiter — on an excerpt of the take (POST /live/export/mix-preview, see
 * khordegir/mix_preview.py). Nothing is saved or exported.
 *
 *   KhMixPreview.make(root, {request, signature, onStatus}) → { run, stop, refresh, stale, setDuration, state }
 *     request()   → the request body ({recording, prefs, voiceFile, voiceFileLufs, profile}) or null (no take yet)
 *     signature() → a string of every setting that changes the sound: when it changes after a preview was rendered,
 *                   the preview renders again by itself (Auto-update, on by default) and swaps in at the same second
 *     mix         → {get() → {music, auto, strength}, set({auto?, strength?})}: the "Mix" row — Music level Auto (smart) /
 *                   Manual and the Smart mix strength (Subtle / Balanced / Music-forward), shown while music is on
 *     onResult(r) → called after each render (r.smart = the Smart mix report when it ran)
 *
 * Three players run in step (Original · Voice only · Final mix): switching is instant, at the same moment, so the A/B
 * is honest; "Level-matched" plays all three at the same loudness so you judge the sound, not the volume.
 * Pure helpers (fmt, lufsClass, matchGains, describe) are exported for node tests.
 */
(function (root) {
  "use strict";
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const fmt = (s) => { s = Math.max(0, +s || 0); return Math.floor(s / 60) + ":" + String(Math.floor(s % 60)).padStart(2, "0"); };
  const KINDS = ["orig", "voice", "mix"];
  const LABEL = { orig: "Original", voice: "Voice only", mix: "Final mix" };
  const STRENGTHS = ["subtle", "balanced", "forward"];
  const STRENGTH_LABEL = { subtle: "Subtle", balanced: "Balanced", forward: "Music-forward" };

  /** How a loudness reads against the target (green within ±1 LU, amber otherwise). */
  function lufsClass(v, target) {
    if (!Number.isFinite(+v) || !Number.isFinite(+target)) return "";
    return Math.abs(+v - +target) <= 1 ? "ok" : "warn";
  }

  /** Level-matched playback: each player turned DOWN (an <audio> cannot amplify) so all play at the quietest loudness. */
  function matchGains(loud) {
    const l = {}; KINDS.forEach((k) => { const v = loud && loud[k] && +loud[k].lufs; l[k] = Number.isFinite(v) && v > -69 ? v : null; });
    const vals = KINDS.map((k) => l[k]).filter((v) => v !== null);
    const floor = vals.length ? Math.min(...vals) : 0;
    const g = {}; KINDS.forEach((k) => { g[k] = l[k] === null ? 1 : Math.max(0, Math.min(1, Math.pow(10, (floor - l[k]) / 20))); });
    return g;
  }

  /** The readout under the player (HTML). */
  function describe(r, target) {
    const L = r.loudness || {}, m = L.mix || {}, v = L.voice || {}, o = L.orig || {};
    const tp = Number.isFinite(+m.true_peak) ? +m.true_peak : null;
    const head = `<b>Final mix</b> <b class="${lufsClass(m.lufs, target)}">${(+m.lufs).toFixed(1)} LUFS</b>`
      + (tp !== null ? ` · true peak <b class="${tp <= -0.95 ? "ok" : "warn"}">${tp.toFixed(1)} dBTP</b>` : "")
      + ` — voice ${(+v.lufs).toFixed(1)} LUFS · original ${(+o.lufs).toFixed(1)} LUFS`
      + ` · excerpt ${fmt(r.start)}–${fmt(r.start + r.seconds)} of ${fmt(r.duration || (r.take && r.take.duration) || 0)}`;
    const how = r.exact ? '<span class="mx-badge ok" title="The export produces this same sound for this stretch">same as the export</span>'
      : '<span class="mx-badge warn" title="The voice chain runs on this excerpt alone; the export analyses the whole take, so the level can differ by a fraction of a dB">very close to the export</span>';
    const notes = (r.notes || []).map((n) => `<li>${esc(n)}</li>`).join("");
    const sm = r.smart && r.smart.line ? `<p class="mx-smart" title="Measured on this excerpt: the music's loudness under your words, how far it rises in pauses, and the final loudness / true peak">${esc(r.smart.line)}</p>` : "";
    return `<p class="mx-meter">${head} ${how}</p>${sm}<ul class="mx-notes">${notes}</ul>`
      + `<p class="hint mx-when">${r.cached ? "From the cache" : "Rendered in " + ((+r.ms || 0) / 1000).toFixed(1) + " s"} · nothing is exported or saved.</p>`;
  }

  function make(rootEl, opts) {
    opts = Object.assign({ request: () => null, signature: () => "", onStatus: () => {}, target: () => -16, mix: null, onResult: () => {} }, opts || {});
    rootEl.innerHTML = `
      <div class="mx-row">
        <button type="button" class="btn primary mx-run" title="Renders an excerpt of the take with the voice preset, loudness and music chosen here — exactly the export's sound chain">🎧 Listen to the mix</button>
        <label>Length <select class="mx-len" aria-label="Excerpt length"><option value="15">15 s</option><option value="30" selected>30 s</option><option value="60">1 min</option><option value="120">2 min</option></select></label>
        <label>From <select class="mx-from" aria-label="Where the excerpt starts"><option value="auto" selected>the part with most speech</option><option value="0">the start (hear the music fade in)</option><option value="end">the end (hear the music fade out)</option><option value="custom">a moment I choose…</option></select></label>
        <span class="mx-at" hidden><input type="range" class="mx-at-r" min="0" max="60" step="1" value="0" aria-label="Start of the excerpt"> <output class="mx-at-v">0:00</output></span>
        <span class="hint mx-busy" aria-live="polite"></span>
      </div>
      <div class="mx-row mx-mix" hidden data-feature="music.smart_mix" role="group" aria-label="Mix">
        <b class="mx-mix-h">Mix</b>
        <label>Music level <select class="mx-mode" aria-label="Music level"><option value="auto">Auto (smart)</option><option value="manual">Manual</option></select></label>
        <label class="mx-strw">Strength <input type="range" class="mx-str" min="0" max="2" step="1" value="1" aria-label="Smart mix strength" title="Subtle: the music sits lower · Balanced · Music-forward: more music"> <output class="mx-str-v">Balanced</output></label>
      </div>
      <div class="mx-res" hidden>
        <div class="mx-row">
          <span class="mx-ab" role="group" aria-label="What you hear">
            <button type="button" class="btn" data-k="orig" aria-pressed="false" title="The take exactly as recorded (1)">Original</button><button type="button" class="btn" data-k="voice" aria-pressed="false" title="Your voice after the preset + loudness, no music (2)">Voice only</button><button type="button" class="btn" data-k="mix" aria-pressed="true" title="What the video will sound like: voice + music + limiter (3)">Final mix</button>
          </span>
          <button type="button" class="btn mx-play" title="Play / pause (Space while this panel has focus)">▶ Play</button>
          <input type="range" class="mx-pos" min="0" max="30" step="0.05" value="0" aria-label="Position in the excerpt"><span class="mx-time">0:00 / 0:00</span>
        </div>
        <div class="mx-row">
          <label class="check"><input type="checkbox" class="mx-loop" checked> Loop</label>
          <label class="check" title="Plays all three at the same loudness, so you hear the difference in SOUND, not in volume"><input type="checkbox" class="mx-match"> Level-matched A/B</label>
          <label class="check" title="When you change the voice preset, loudness or music, the preview renders again and continues at the same second"><input type="checkbox" class="mx-auto" checked> Update when I change a setting</label>
          <label class="mx-vol">Volume <input type="range" class="mx-volr" min="0" max="1" step="0.01" value="0.9" aria-label="Preview volume"></label>
        </div>
        <div class="mx-info"></div>
      </div>
      <audio class="mx-a" data-k="orig" preload="auto" hidden></audio><audio class="mx-a" data-k="voice" preload="auto" hidden></audio><audio class="mx-a" data-k="mix" preload="auto" hidden></audio>`;
    const q = (c) => rootEl.querySelector(c);
    const A = {}; rootEl.querySelectorAll("audio.mx-a").forEach((a) => { A[a.dataset.k] = a; });
    let which = "mix", res = null, sig = "", raf = 0, seq = 0, timer = 0, busyT = 0, duration = 0, pending = false;
    const status = (t, bad) => { q(".mx-busy").textContent = t || ""; q(".mx-busy").classList.toggle("bad", !!bad); if (bad) opts.onStatus(t, true); };

    function gains() {
      const g = q(".mx-match").checked && res ? matchGains(res.loudness) : { orig: 1, voice: 1, mix: 1 };
      const vol = +q(".mx-volr").value;
      KINDS.forEach((k) => { A[k].volume = Math.max(0, Math.min(1, g[k] * vol)); A[k].muted = k !== which; });
    }
    function setWhich(k) {
      which = k;
      rootEl.querySelectorAll(".mx-ab button").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.k === k)));
      gains();
    }
    const clock = () => A.mix;  // the Final mix player is the clock; the other two follow it
    function tick() {
      const t = clock().currentTime;
      KINDS.forEach((k) => { if (k !== "mix" && Math.abs(A[k].currentTime - t) > 0.06) A[k].currentTime = t; });
      q(".mx-pos").value = t; q(".mx-time").textContent = fmt(t) + " / " + fmt(res ? res.seconds : 0);
      if (!clock().paused) raf = requestAnimationFrame(tick);
    }
    const playing = () => !!res && !clock().paused;
    function stop() { KINDS.forEach((k) => A[k].pause()); q(".mx-play").textContent = "▶ Play"; cancelAnimationFrame(raf); }
    async function play() {
      if (!res) return;
      const t = clock().currentTime;
      KINDS.forEach((k) => { A[k].currentTime = t; });
      gains();
      try { await Promise.all(KINDS.map((k) => A[k].play())); } catch (e) { status("Playback: " + e.message, true); return; }
      q(".mx-play").textContent = "❚❚ Pause"; tick();
    }
    clock().addEventListener("ended", () => {
      if (q(".mx-loop").checked && res) { KINDS.forEach((k) => { A[k].currentTime = 0; }); play(); return; }
      stop(); KINDS.forEach((k) => { A[k].currentTime = 0; }); tick();
    });
    rootEl.querySelectorAll(".mx-ab button").forEach((b) => { b.onclick = () => setWhich(b.dataset.k); });
    q(".mx-play").onclick = () => (playing() ? stop() : play());
    q(".mx-match").onchange = gains; q(".mx-volr").oninput = gains;
    q(".mx-pos").oninput = () => { const t = +q(".mx-pos").value; KINDS.forEach((k) => { A[k].currentTime = t; }); q(".mx-time").textContent = fmt(t) + " / " + fmt(res ? res.seconds : 0); };
    rootEl.addEventListener("keydown", (ev) => {  // 1 / 2 / 3 switch, Space plays — only while the panel has focus
      if (ev.target.closest && ev.target.closest("select, input[type=range]")) return;
      const k = { 1: "orig", 2: "voice", 3: "mix" }[ev.key];
      if (k && res) { ev.preventDefault(); ev.stopPropagation(); setWhich(k); }
    });

    function startValue() {
      const f = q(".mx-from").value, len = +q(".mx-len").value;
      if (f === "auto") return "auto";
      if (f === "end") return Math.max(0, Math.floor((duration || 0) - len));
      if (f === "custom") return +q(".mx-at-r").value;
      return 0;
    }
    function showFrom() { q(".mx-at").hidden = q(".mx-from").value !== "custom"; q(".mx-at-v").textContent = fmt(+q(".mx-at-r").value); }
    function setDuration(d) {
      duration = +d || 0;
      if (duration > 0) { q(".mx-at-r").max = String(Math.max(0, Math.floor(duration - 3))); }
    }
    q(".mx-from").onchange = () => { showFrom(); if (res) run(true); };
    q(".mx-len").onchange = () => { if (res) run(true); };
    q(".mx-at-r").oninput = showFrom;
    q(".mx-at-r").onchange = () => { if (res) run(true); };
    // the Mix row mirrors the Music section's Smart mix setting (one shared preference)
    function syncMix() {
      const m = opts.mix && opts.mix.get();
      q(".mx-mix").hidden = !(m && m.music);
      if (!m) return;
      q(".mx-mode").value = m.auto ? "auto" : "manual";
      q(".mx-strw").hidden = !m.auto;
      const i = Math.max(0, STRENGTHS.indexOf(m.strength));
      q(".mx-str").value = String(i); q(".mx-str-v").textContent = STRENGTH_LABEL[STRENGTHS[i]] || "Balanced";
      q(".mx-str").setAttribute("aria-valuetext", q(".mx-str-v").textContent);
    }
    q(".mx-mode").onchange = () => { if (opts.mix) opts.mix.set({ auto: q(".mx-mode").value === "auto" }); syncMix(); };
    q(".mx-str").oninput = () => { q(".mx-str-v").textContent = STRENGTH_LABEL[STRENGTHS[+q(".mx-str").value]]; };
    q(".mx-str").onchange = () => { if (opts.mix) opts.mix.set({ strength: STRENGTHS[+q(".mx-str").value] || "balanced" }); syncMix(); };
    syncMix();

    async function run(keepPlace) {
      const body = opts.request();
      if (!body || !body.recording) { status("No take yet — record one first", true); return; }
      const my = ++seq, was = playing(), at = res ? clock().currentTime : 0, same = res && res.recording === body.recording;
      Object.assign(body, { seconds: +q(".mx-len").value, start: startValue() });
      const want = opts.signature();
      pending = false;
      q(".mx-run").disabled = true; rootEl.classList.add("busy");
      const t0 = performance.now();
      clearInterval(busyT);
      const label = res ? "Updating to your settings" : "Rendering the mix";
      status(label + " …"); busyT = setInterval(() => status(`${label} … ${Math.round((performance.now() - t0) / 1000)} s`), 1000);
      let r;
      try {
        const resp = await fetch("/live/export/mix-preview", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
        r = await resp.json();
        if (!resp.ok || !r.ok) throw new Error(r.error || resp.statusText);
      } catch (e) {
        if (my === seq) { clearInterval(busyT); status("Listen to the mix: " + e.message, true); q(".mx-run").disabled = false; rootEl.classList.remove("busy"); }
        return;
      }
      if (my !== seq) return;  // a newer request (settings moved again) wins
      clearInterval(busyT); q(".mx-run").disabled = false; rootEl.classList.remove("busy");
      if (r.duration) setDuration(r.duration);
      stop();
      res = r; sig = want;
      await Promise.all(KINDS.map((k) => new Promise((ok) => {
        const a = A[k]; const done = () => { a.removeEventListener("loadedmetadata", done); a.removeEventListener("error", done); ok(); };
        a.addEventListener("loadedmetadata", done); a.addEventListener("error", done); a.src = r.urls[k]; a.load();
      })));
      const t = keepPlace && same ? Math.min(at, Math.max(0, r.seconds - 0.05)) : 0;
      KINDS.forEach((k) => { A[k].currentTime = t; });
      q(".mx-pos").max = String(r.seconds); q(".mx-pos").value = String(t); q(".mx-time").textContent = fmt(t) + " / " + fmt(r.seconds);
      q(".mx-info").innerHTML = describe(r, opts.target());
      q(".mx-res").hidden = false;
      rootEl.classList.remove("stale");
      setWhich(which);
      status(r.cached ? "" : "Ready");
      try { opts.onResult(r); } catch (_) { /* a readout callback never breaks the player */ }
      if (was || !keepPlace) play();
      if (pending || opts.signature() !== sig) refresh();  // the settings moved while it rendered
    }
    q(".mx-run").onclick = () => run(!!res);

    /** Settings changed: re-render (debounced) when Auto-update is on and a preview exists; else mark it stale. */
    function refresh() {
      syncMix();
      if (!res) return;
      const now = opts.signature();
      if (now === sig) { rootEl.classList.remove("stale"); return; }
      rootEl.classList.add("stale");
      if (!q(".mx-auto").checked) { status("Settings changed — press 🎧 Listen to the mix to hear them"); return; }
      if (q(".mx-run").disabled) { pending = true; return; }
      clearTimeout(timer); timer = setTimeout(() => run(true), 650);
    }
    const api = { run, stop, refresh, setDuration, syncMix, stale: refresh, state: () => ({ res, which, sig, playing: playing() }) };
    rootEl._mx = api;
    return api;
  }

  const api = { make, fmt, lufsClass, matchGains, describe };
  root.KhMixPreview = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
