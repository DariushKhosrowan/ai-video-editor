/* Lossless raw voice — the microphone tap (AudioWorklet, audio thread). Every ~0.2 s it posts the samples it got,
   one Float32Array per channel, exactly as the microphone delivered them (no gain, no filter, no resampling: the
   context runs at the track's own rate). While paused it drops what it hears (the take is paused too). Its output is
   silence; nothing here reaches the take — the MediaRecorder reads the same track on its own. */
class KhRawVoice extends AudioWorkletProcessor {
  constructor(options) {
    super();
    const o = (options && options.processorOptions) || {};
    this.nc = Math.max(1, Math.min(2, o.channels || 1));
    this.size = Math.max(1024, Math.round(sampleRate * (o.batchSec || 0.2)));
    this.buf = []; this.n = 0; this.paused = false; this.total = 0; this.first = -1;
    this.alloc();
    this.port.onmessage = (e) => {
      const d = e.data || {};
      if (d.cmd === "pause") { this.post(); this.paused = true; }
      else if (d.cmd === "resume") { this.paused = false; this.port.postMessage({ resumed: this.total }); }
      else if (d.cmd === "flush") { this.post(); this.port.postMessage({ flushed: this.total }); }
    };
  }
  alloc() { this.buf = Array.from({ length: this.nc }, () => new Float32Array(this.size)); this.n = 0; }
  post() {
    if (!this.n) return;
    const chs = this.buf.map((b) => b.slice(0, this.n));
    this.port.postMessage({ chs, at: this.total - this.n }, chs.map((c) => c.buffer));
    this.alloc();
  }
  process(inputs) {
    const inp = inputs[0];
    if (!inp || !inp.length || this.paused) return true;
    const len = inp[0].length;
    if (this.first < 0) { this.first = currentTime; this.port.postMessage({ started: currentTime }); }
    let i = 0;
    while (i < len) {
      const k = Math.min(len - i, this.size - this.n);
      for (let c = 0; c < this.nc; c++) {
        const src = inp[c] || inp[0]; // a channel the source does not have: the first one (never happens with explicit count)
        this.buf[c].set(src.subarray(i, i + k), this.n);
      }
      this.n += k; i += k; this.total += k;
      if (this.n >= this.size) this.post();
    }
    return true;
  }
}
registerProcessor("kh-raw-voice", KhRawVoice);
