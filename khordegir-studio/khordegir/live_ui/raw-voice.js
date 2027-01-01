/* Lossless raw voice beside every take (browser path). The Studio's MediaRecorder writes the take (Opus / AAC); this
   writes the microphone's own samples next to it as <take>.voice.wav — 24-bit PCM, the mic's native rate, every
   channel it delivers, untouched — streamed to the Studio server while recording (a crash keeps what was sent). At
   Stop the server lines it up with the take and puts it in the take as lossless FLAC (khordegir/raw_voice.py).

   window.KhRawVoice.start({ track, takeId }) → writer | null
     writer.pause() / resume()   follow the take's pause (the WAV skips the same stretch; resume points are marked)
     writer.stop() → { frames, rate, channels, pauses, lead, lost, file }   (after every chunk reached the server)
   Pure helpers for tests: toS24(chs, n) (interleaved little-endian 24-bit), detectSide(levels). */
(function () {
  "use strict";
  const HEADER = 44;
  const WORKLET = "/live_ui/raw-voice-worklet.js?v=20270101a";

  function toS24(chs, n) {
    const nc = chs.length, out = new Uint8Array(n * nc * 3);
    let o = 0;
    for (let i = 0; i < n; i += 1) {
      for (let c = 0; c < nc; c += 1) {
        let v = chs[c][i];
        v = v > 1 ? 1 : v < -1 ? -1 : v;
        let s = Math.round(v * 8388607); // symmetric: +1 → 0x7FFFFF, -1 → -0x7FFFFF (no asymmetric clip)
        if (s < 0) s += 0x1000000;
        out[o] = s & 255; out[o + 1] = (s >> 8) & 255; out[o + 2] = (s >> 16) & 255; o += 3;
      }
    }
    return out;
  }

  // Auto channel: levels = [{l, r}] speech-frame RMS (linear) of a stereo input. Returns "left" | "right" | "" (both
  // carry the voice, or not enough speech to tell). A side 20 dB under the other while speaking = an empty input.
  function detectSide(levels, minFrames) {
    const loud = levels.filter((f) => Math.max(f.l, f.r) > 0.003); // ≈ -50 dBFS: speech, not the room
    if (loud.length < (minFrames || 20)) return "";
    let l = 0, r = 0;
    for (const f of loud) { l += f.l * f.l; r += f.r * f.r; }
    const d = 10 * Math.log10((l + 1e-20) / (r + 1e-20));
    return d >= 20 ? "left" : d <= -20 ? "right" : "";
  }

  async function post(url, body) {
    const r = await fetch(url, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
    const j = await r.json().catch(() => ({}));
    if (!r.ok || !j.ok) throw new Error(j.error || "HTTP " + r.status);
    return j;
  }

  async function start(o) {
    const track = o && o.track;
    if (!track || track.readyState !== "live" || !o.takeId) return null;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC || !window.AudioWorkletNode) return null;
    const st = track.getSettings ? track.getSettings() : {};
    const channels = Math.min(2, Math.max(1, st.channelCount || 1));
    let ctx = null;
    try {
      // the context at the track's own rate: no resampler between the mic and the file
      ctx = new AC(Object.assign({ latencyHint: "playback" }, st.sampleRate ? { sampleRate: st.sampleRate } : {}));
      await ctx.audioWorklet.addModule(WORKLET);
      const info = await post("/live/rec/voice/start", { take: o.takeId, rate: ctx.sampleRate, channels });
      const src = ctx.createMediaStreamSource(new MediaStream([track]));
      const node = new AudioWorkletNode(ctx, "kh-raw-voice", { numberOfInputs: 1, numberOfOutputs: 1, outputChannelCount: [1],
        channelCount: channels, channelCountMode: "explicit", channelInterpretation: "discrete",
        processorOptions: { channels, batchSec: 0.2 } });
      const mute = ctx.createGain(); mute.gain.value = 0; // a node must reach the destination to be pulled; it adds silence
      src.connect(node); node.connect(mute); mute.connect(ctx.destination);
      if (ctx.state === "suspended") await ctx.resume().catch(() => {});
      const w = { id: info.id, file: info.file, rate: ctx.sampleRate, channels, frames: 0, sent: 0, pauses: [], lost: 0,
        startedAt: performance.now(), lead: 0, failed: "", chain: Promise.resolve(), pending: [], pendingBytes: 0, waiters: {} };
      const flushBytes = Math.round(w.rate * channels * 3); // ~1 s per upload
      const send = (bytes) => {
        const offset = HEADER + w.sent; w.sent += bytes.length;
        w.chain = w.chain.then(async () => {
          if (w.failed) return;
          for (let a = 0; a < 6; a += 1) {
            try {
              const r = await fetch(`/live/rec/append?id=${w.id}&offset=${offset}`, { method: "POST", body: bytes });
              if (r.ok) return;
              if (r.status === 404 || r.status === 409) break;
            } catch (_) { /* retry */ }
            await new Promise((res) => setTimeout(res, 250 * (a + 1)));
          }
          w.failed = "the server did not take the raw voice"; // the take itself is unaffected
        });
      };
      const flush = () => {
        if (!w.pendingBytes) return;
        const all = new Uint8Array(w.pendingBytes); let o2 = 0;
        for (const p of w.pending) { all.set(p, o2); o2 += p.length; }
        w.pending = []; w.pendingBytes = 0; send(all);
      };
      node.port.onmessage = (e) => {
        const d = e.data || {};
        if (d.chs) {
          const n = d.chs[0].length, b = toS24(d.chs, n);
          w.frames += n; w.pending.push(b); w.pendingBytes += b.length;
          if (w.pendingBytes >= flushBytes) flush();
        } else if (d.started != null) w.firstAt = performance.now(); // the first sample reached the file (≈ now)
        else if (d.resumed != null) { w.pauses.push(d.resumed); }
        else if (d.flushed != null && w.waiters.flush) { const f = w.waiters.flush; w.waiters.flush = null; f(d.flushed); }
      };
      // where the WAV starts on the take's clock: the recorder's start vs the worklet's first block (either can be first)
      w.markStart = () => { w.recAt = performance.now(); };
      const leadNow = () => (w.recAt && w.firstAt ? (w.recAt - w.firstAt) / 1000 : 0);
      w.pause = () => node.port.postMessage({ cmd: "pause" });
      w.resume = () => node.port.postMessage({ cmd: "resume" });
      w.stop = async () => {
        const flushed = await Promise.race([new Promise((res) => { w.waiters.flush = res; node.port.postMessage({ cmd: "flush" }); }),
          new Promise((res) => setTimeout(() => res(null), 1500))]);
        await new Promise((res) => setTimeout(res, 20)); // the last batch message lands before the flush answer; one tick more
        flush();
        try { src.disconnect(); node.disconnect(); } catch (_) {}
        ctx.close().catch(() => {});
        await w.chain;
        let fin = null;
        try { fin = await post(`/live/rec/voice/stop?id=${w.id}`, {}); } catch (e) { w.failed = w.failed || e.message; }
        return { file: w.file, frames: fin ? fin.frames : w.frames, rate: w.rate, channels, pauses: w.pauses.slice(), lead: leadNow(),
          lost: flushed != null && flushed !== w.frames ? Math.abs(flushed - w.frames) : 0, failed: w.failed };
      };
      return w;
    } catch (e) {
      if (ctx) ctx.close().catch(() => {});
      if (o.onError) o.onError(e);
      return null;
    }
  }

  window.KhRawVoice = { start, toS24, detectSide, HEADER };
})();
