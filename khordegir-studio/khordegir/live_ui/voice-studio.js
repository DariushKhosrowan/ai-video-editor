/* Voice studio page (live_ui/voice-studio.html): microphone, level meter, takes, markers, clean-up, export.
   Server side: khordegir/voice_studio_api.py (/voice-studio/*). Pure helpers: voice-studio-logic.js. */
(function () {
  "use strict";
  const L = window.VoiceStudioLogic;
  const $ = (id) => document.getElementById(id);
  const API = "/voice-studio";
  const st = { session: null, stream: null, ctx: null, analyser: null, rec: null, chunks: [], t0: 0, markers: [],
               hold: null, raf: 0, mime: null, status: null, busy: false };
  window.__voiceStudio = st; // tests read this

  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  function say(msg, bad) { const s = $("status"); s.textContent = msg || ""; s.className = bad ? "err" : ""; }

  async function call(path, body, opts) {
    const r = await fetch(API + path, Object.assign(body === undefined ? {} : {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) }, opts || {}));
    const j = await r.json().catch(() => ({ ok: false, error: `HTTP ${r.status}` }));
    if (!r.ok || j.ok === false) { const e = new Error(j.error || `HTTP ${r.status}`); e.info = j; throw e; }
    return j;
  }

  // ------------------------------------------------------------------ sessions
  async function loadState(pick) {
    st.status = await call("/state");
    const sel = $("sessionSel");
    sel.innerHTML = st.status.sessions.map((s) => `<option value="${esc(s.id)}">${esc(s.name)} · ${s.takes} take(s)</option>`).join("")
      || `<option value="">—</option>`;
    $("rootLine").textContent = "Saved in: " + st.status.root + (st.status.ffmpeg ? "" : " · ffmpeg is missing: takes cannot be saved");
    const want = pick || (st.session && st.session.id) || localStorage.getItem("voiceStudio.session") || "";
    const has = st.status.sessions.some((s) => s.id === want);
    if (has) sel.value = want;
    if (sel.value) await openSession(sel.value); else { st.session = null; renderTakes(); }
  }

  async function openSession(id) {
    const j = await call("/session?id=" + encodeURIComponent(id));
    st.session = j.session;
    localStorage.setItem("voiceStudio.session", id);
    renderTakes();
  }

  async function newSession() {
    const j = await call("/session", { name: $("newName").value });
    $("newName").value = "";
    await loadState(j.session.id);
    say("New session: " + j.session.name);
    return j.session;
  }

  // ------------------------------------------------------------------ microphone + meter
  async function listMics() {
    if (!navigator.mediaDevices || !navigator.mediaDevices.enumerateDevices) return;
    const mics = L.micList(await navigator.mediaDevices.enumerateDevices());
    const sel = $("micSel"), cur = sel.value || localStorage.getItem("voiceStudio.mic") || "";
    sel.innerHTML = mics.map((m) => `<option value="${esc(m.id)}">${esc(m.label)}</option>`).join("") || `<option value="">Default microphone</option>`;
    if (mics.some((m) => m.id === cur)) sel.value = cur;
  }

  async function enableMic() {
    if (st.rec && st.rec.state === "recording") return;
    stopMic();
    const id = $("micSel").value;
    const ns = $("browserNs").checked;
    try {
      st.stream = await navigator.mediaDevices.getUserMedia({ audio: {
        deviceId: id ? { exact: id } : undefined, echoCancellation: false, noiseSuppression: ns, autoGainControl: false,
        channelCount: 1, sampleRate: 48000 } });
    } catch (e) {
      say("The microphone could not be opened: " + (e.message || e.name), true);
      return false;
    }
    localStorage.setItem("voiceStudio.mic", id);
    st.ctx = new (window.AudioContext || window.webkitAudioContext)();
    const src = st.ctx.createMediaStreamSource(st.stream);
    st.analyser = st.ctx.createAnalyser();
    st.analyser.fftSize = 2048;
    src.connect(st.analyser);
    await listMics(); // labels appear once permission is granted
    const track = st.stream.getAudioTracks()[0];
    if (track && track.getSettings) { const d = track.getSettings().deviceId; if (d && [...$("micSel").options].some((o) => o.value === d)) $("micSel").value = d; }
    $("recBtn").disabled = false;
    $("micOn").textContent = "میکروفون فعال است · Mic on";
    meterLoop();
    say("Microphone on: " + (track ? track.label || "default" : "default"));
    return true;
  }

  function stopMic() {
    cancelAnimationFrame(st.raf);
    if (st.stream) st.stream.getTracks().forEach((t) => t.stop());
    if (st.ctx) st.ctx.close().catch(() => {});
    st.stream = st.ctx = st.analyser = null;
  }

  function meterLoop() {
    const buf = new Float32Array(st.analyser ? st.analyser.fftSize : 2048);
    const tick = () => {
      if (!st.analyser) return;
      st.analyser.getFloatTimeDomainData(buf);
      const lv = L.blockLevel(buf);
      st.level = lv;
      st.hold = L.peakHold(st.hold, lv.peakDb, performance.now());
      const bar = $("meterBar");
      bar.style.width = (L.meterFraction(lv.rmsDb) * 100).toFixed(1) + "%";
      bar.className = L.zone(lv.peakDb) === "clip" ? "clip" : L.zone(lv.peakDb) === "hot" ? "hot" : "";
      $("meterPeak").style.left = (L.meterFraction(st.hold.db) * 100).toFixed(1) + "%";
      $("meterDb").textContent = (st.hold.db <= -90 ? "-∞" : st.hold.db.toFixed(1)) + " dBFS";
      if (lv.clipped) { $("clipLamp").classList.add("on"); clearTimeout(st.clipT); st.clipT = setTimeout(() => $("clipLamp").classList.remove("on"), 1500); }
      if (st.rec && st.rec.state === "recording") $("timer").textContent = L.fmtTime((performance.now() - st.t0) / 1000);
      st.raf = requestAnimationFrame(tick);
    };
    tick();
  }

  // ------------------------------------------------------------------ recording
  async function toggleRecord() {
    if (st.rec && st.rec.state === "recording") return stopRecord();
    if (!st.stream && !(await enableMic())) return;
    if (!st.session) await newSession();
    st.mime = L.pickMime((m) => window.MediaRecorder && MediaRecorder.isTypeSupported(m));
    st.chunks = []; st.markers = [];
    st.rec = new MediaRecorder(st.stream, st.mime.mime ? { mimeType: st.mime.mime, audioBitsPerSecond: 192000 } : undefined);
    st.rec.ondataavailable = (e) => { if (e.data && e.data.size) st.chunks.push(e.data); };
    st.rec.onstop = uploadTake;
    st.rec.start(1000); // a chunk a second: a crash loses at most the last second in memory
    st.t0 = performance.now();
    $("recBtn").classList.add("on"); $("recBtn").textContent = "■ توقف · Stop";
    $("markBtn").disabled = false; $("micSel").disabled = true;
    renderLiveMarkers();
    say("Recording…");
  }

  function stopRecord() {
    if (!st.rec || st.rec.state !== "recording") return;
    st.rec.stop();
    $("recBtn").classList.remove("on"); $("recBtn").textContent = "● ضبط · Record";
    $("markBtn").disabled = true; $("micSel").disabled = false;
  }

  function mark() {
    if (st.rec && st.rec.state === "recording") {
      st.markers = L.addMarker(st.markers, (performance.now() - st.t0) / 1000);
      renderLiveMarkers();
      return;
    }
    const a = document.activeElement && document.activeElement.closest && document.activeElement.closest(".take");
    const playing = a || [...document.querySelectorAll(".take")].find((el) => { const au = el.querySelector("audio"); return au && !au.paused; });
    if (playing) addMarkerToTake(playing.dataset.id, playing.querySelector("audio").currentTime);
  }

  function renderLiveMarkers() {
    $("liveMarkers").innerHTML = st.markers.map((m) => `<span class="chip">⚑ ${esc(m.label)} · <span class="en">${L.fmtTime(m.t)}</span></span>`).join("");
  }

  async function uploadTake() {
    const blob = new Blob(st.chunks, { type: st.mime.mime || "audio/webm" });
    st.chunks = [];
    if (!blob.size) return say("Nothing was recorded.", true);
    say("Saving the take…");
    const dev = ($("micSel").selectedOptions[0] || {}).textContent || "";
    const q = `?session=${encodeURIComponent(st.session.id)}&ext=${st.mime.ext}&device=${encodeURIComponent(dev)}`;
    try {
      const j = await call("/take" + q, undefined, { method: "POST", body: blob,
        headers: { "Content-Type": blob.type, "X-Markers": encodeURIComponent(JSON.stringify(st.markers)) } });
      st.session = j.session;
      st.markers = []; renderLiveMarkers();
      renderTakes();
      say(`Saved ${j.take.name} (${L.fmtTime(j.take.duration)}) — ${L.levelAdvice(j.take.level)}`);
    } catch (e) { say("The take could not be saved: " + e.message, true); }
  }

  // ------------------------------------------------------------------ takes
  function audioUrl(t, kind) {
    return `${API}/audio?session=${encodeURIComponent(st.session.id)}&take=${t.id}&kind=${kind || "audio"}&v=${encodeURIComponent(t.clean || "")}`;
  }

  function renderTakes() {
    const box = $("takes");
    if (!st.session) { box.innerHTML = `<p class="meta">هنوز جلسه‌ای نیست. ضبط کنید تا یکی ساخته شود. · No session yet — press Record to start one.</p>`; return; }
    const takes = st.session.takes || [];
    if (!takes.length) { box.innerHTML = `<p class="meta">هنوز برداشتی نیست. · No takes yet.</p>`; return; }
    box.innerHTML = takes.map((t) => {
      const lv = t.level || {}, pr = t.processing;
      const adv = L.levelAdvice(lv);
      return `<div class="take${t.keep ? " keep" : ""}" data-id="${t.id}">
        <div class="row"><button data-a="keep" title="keep">${t.keep ? "★" : "☆"}</button>
          <input type="text" data-a="name" value="${esc(t.name)}" aria-label="take name">
          <span class="meta en">${L.fmtTime(t.duration)} · peak ${lv.peak_db} dBFS · ${lv.lufs} LUFS</span>
          <span class="meta ${lv.clipped || lv.peak_db < -24 || lv.noise_floor_db > -45 ? "warn" : ""}">${esc(adv)}</span></div>
        <audio controls preload="none" src="${audioUrl(t)}"></audio>
        <div class="chips">${(t.markers || []).map((m, i) => `<span class="chip" data-a="seek" data-t="${m.t}">⚑ ${esc(m.label)} <span class="en">${L.fmtTime(m.t)}</span><b data-a="unmark" data-i="${i}">×</b></span>`).join("")}</div>
        <div class="row" style="margin-top:6px">
          <button data-a="mark">⚑ علامت اینجا · Marker here</button>
          <select data-a="denoise"><option value="light">نویز: سبک · Noise: light</option><option value="podcast">نویز: پادکست · Noise: podcast (ML)</option><option value="off">بدون حذف نویز · No noise cleanup</option></select>
          <label><input type="checkbox" data-a="normalize" checked> نرمال‌سازی · Normalize</label>
          <input type="number" data-a="lufs" value="${st.status ? st.status.lufs : -16}" min="-30" max="-9" step="1" style="width:64px" aria-label="LUFS"><span class="en">LUFS</span>
          <button data-a="process">تمیز کردن · Clean up</button>
          ${t.clean ? `<button data-a="unprocess">بازگشت به اصل · Original</button>` : ""}
          <button data-a="transcript">رونوشت · Transcript</button>
          <a href="${audioUrl(t)}&download=1">WAV</a>
          <button data-a="delete">حذف · Delete</button>
        </div>
        ${pr ? `<div class="meta">✓ cleaned: noise ${esc(pr.denoise)}${pr.normalize ? ` · ${pr.lufs} LUFS` : ""} → <span class="en">${pr.after.lufs} LUFS, peak ${pr.after.peak_db} dBFS</span></div>` : ""}
        ${t.transcript ? `<pre class="tr">${esc(t.transcript.text)}</pre>` : ""}
      </div>`;
    }).join("");
  }

  async function addMarkerToTake(id, t) {
    const j = await call("/take/update", { session: st.session.id, take: id, addMarker: { t, label: "" } });
    st.session = j.session; renderTakes();
  }

  async function onTakeClick(ev) {
    const el = ev.target.closest("[data-a]"), box = ev.target.closest(".take");
    if (!el || !box || el.tagName === "INPUT" || el.tagName === "SELECT") return;
    const id = box.dataset.id, t = st.session.takes.find((x) => x.id === id), a = el.dataset.a;
    const audio = box.querySelector("audio");
    if (st.busy && ["process", "transcript", "delete"].includes(a)) return;
    try {
      if (a === "keep") st.session = (await call("/take/update", { session: st.session.id, take: id, keep: !t.keep })).session;
      else if (a === "seek") { audio.currentTime = Number(el.dataset.t); audio.play().catch(() => {}); return; }
      else if (a === "unmark") { ev.stopPropagation(); const markers = L.removeMarker(t.markers, Number(el.dataset.i)); st.session = (await call("/take/update", { session: st.session.id, take: id, markers })).session; }
      else if (a === "mark") return addMarkerToTake(id, audio.currentTime || 0);
      else if (a === "process") {
        st.busy = true; say(`Cleaning up ${t.name}…`);
        st.session = (await call("/take/process", { session: st.session.id, take: id, denoise: box.querySelector("[data-a=denoise]").value,
          normalize: box.querySelector("[data-a=normalize]").checked, lufs: Number(box.querySelector("[data-a=lufs]").value) })).session;
        say(`${t.name} cleaned up.`);
      } else if (a === "unprocess") st.session = (await call("/take/unprocess", { session: st.session.id, take: id })).session;
      else if (a === "transcript") {
        st.busy = true; say(`Transcribing ${t.name} (offline)…`);
        st.session = (await call("/transcript", { session: st.session.id, take: id, lang: "auto" })).session;
        say("Transcript ready.");
      } else if (a === "delete") {
        if (!confirm(`Delete ${t.name}? The recording is removed from disk.`)) return;
        st.session = (await call("/take/delete", { session: st.session.id, take: id })).session;
      }
      renderTakes();
    } catch (e) {
      say(e.message + (e.info && e.info.install ? ` — install: ${e.info.install}` : ""), true);
    } finally { st.busy = false; }
  }

  async function onTakeChange(ev) {
    const el = ev.target;
    if (el.dataset.a !== "name") return;
    const id = el.closest(".take").dataset.id;
    try { st.session = (await call("/take/update", { session: st.session.id, take: id, name: el.value })).session; }
    catch (e) { say(e.message, true); }
  }

  async function doExport() {
    if (!st.session) return say("No session to export.", true);
    say("Exporting…");
    try {
      const j = await call("/export", { session: st.session.id, format: $("fmt").value, processed: $("useClean").checked, gap: Number($("gap").value) });
      const dl = (n) => `${API}/download?session=${encodeURIComponent(st.session.id)}&name=${encodeURIComponent(n)}`;
      $("exports").insertAdjacentHTML("afterbegin", `<div><a href="${dl(j.file)}">⬇ ${esc(j.file)}</a><a href="${dl(j.labels)}">markers.txt</a><a href="${dl(j.csv)}">markers.csv</a><span class="meta en">${L.fmtTime(j.duration)} · ${j.takes.length} take(s)</span></div>`);
      say(`Exported ${j.file}.`);
    } catch (e) { say("Export failed: " + e.message, true); }
  }

  // ------------------------------------------------------------------ wiring
  $("newSession").onclick = () => newSession().catch((e) => say(e.message, true));
  $("sessionSel").onchange = (e) => openSession(e.target.value).catch((x) => say(x.message, true));
  $("micOn").onclick = () => enableMic();
  $("micSel").onchange = () => { if (st.stream) enableMic(); };
  $("browserNs").onchange = () => { if (st.stream) enableMic(); };
  $("recBtn").onclick = () => toggleRecord();
  $("markBtn").onclick = () => mark();
  $("exportBtn").onclick = () => doExport();
  $("takes").addEventListener("click", onTakeClick);
  $("takes").addEventListener("change", onTakeChange);
  document.addEventListener("keydown", (e) => {
    if (e.target && /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return;
    if (e.code === "Space" && !e.repeat) { e.preventDefault(); if (!$("recBtn").disabled || !st.stream) toggleRecord(); }
    else if (e.key === "m" || e.key === "M") { e.preventDefault(); mark(); }
  });
  if (navigator.mediaDevices && navigator.mediaDevices.addEventListener) navigator.mediaDevices.addEventListener("devicechange", () => listMics());
  window.addEventListener("beforeunload", (e) => { if (st.rec && st.rec.state === "recording") { e.preventDefault(); e.returnValue = ""; } });
  listMics().catch(() => {});
  loadState().catch((e) => say("The voice studio server did not answer: " + e.message, true));
  window.__voiceStudioApi = { toggleRecord, stopRecord, mark, enableMic, doExport, loadState };
})();
