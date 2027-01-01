/* Camera-close prompter — the microphone tap (AudioWorklet, runs on the audio thread).
   Every ~50 ms it posts { db, dt } (the RMS level for the voice-activity pacer) and, when voice follow is on, the same
   audio resampled to 16 kHz mono 16-bit PCM for the offline recogniser. It only READS the mic: its output is silence
   and nothing it sees goes into the take (the recorder takes the mic track itself). */
class KhPrompterMic extends AudioWorkletProcessor {
  constructor(options) {
    super();
    const o = (options && options.processorOptions) || {};
    this.pcmOn = !!o.pcm;
    this.frame = Math.max(128, Math.round(sampleRate * (o.frameSec || 0.05)));
    this.step = sampleRate / 16000;      // input samples per output sample
    this.acc = 0; this.n = 0; this.sum = 0;
    this.phase = 0;                      // fractional read position for the resampler
    this.out = new Int16Array(Math.ceil(this.frame / this.step) + 4); this.outN = 0;
    this.box = 0; this.boxN = 0;         // box filter over each output sample's span (cheap anti-alias)
    this.port.onmessage = (e) => { if (e.data && "pcm" in e.data) this.pcmOn = !!e.data.pcm; };
  }
  process(inputs) {
    const ch = inputs[0] && inputs[0][0];
    if (!ch) return true;
    for (let i = 0; i < ch.length; i++) {
      const v = ch[i];
      this.sum += v * v; this.n++;
      if (this.pcmOn) {
        this.box += v; this.boxN++;
        this.phase += 1;
        if (this.phase >= this.step) {
          this.phase -= this.step;
          const s = Math.max(-1, Math.min(1, this.box / this.boxN));
          if (this.outN < this.out.length) this.out[this.outN++] = s < 0 ? s * 32768 : s * 32767;
          this.box = 0; this.boxN = 0;
        }
      }
      if (this.n >= this.frame) {
        const db = 20 * Math.log10(Math.sqrt(this.sum / this.n) + 1e-7);
        const msg = { db, dt: this.n / sampleRate };
        if (this.pcmOn && this.outN) { const pcm = this.out.slice(0, this.outN); msg.pcm = pcm.buffer; this.port.postMessage(msg, [pcm.buffer]); }
        else this.port.postMessage(msg);
        this.sum = 0; this.n = 0; this.outN = 0;
      }
    }
    return true;
  }
}
registerProcessor("kh-prompter-mic", KhPrompterMic);
