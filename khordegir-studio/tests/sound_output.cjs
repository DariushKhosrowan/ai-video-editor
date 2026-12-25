// Runs live_ui/sound-output.js (+ vibe-music.js for the output list helpers) in node with a fake browser.
// Usage: node sound_output.cjs <live_ui dir> → one JSON object of scenario results (test_sound_output.py).
"use strict";
const fs = require("fs");
const path = require("path");
const vm = require("vm");
const dir = process.argv[2];

function load(opts) {
  opts = opts || {};
  const played = [], sinks = [], posts = [], fetched = [], notes = [], enabled = [];
  class El {
    constructor(src) { this.src = src; this.sinkId = ""; this.dataset = {}; this.muted = false; }
    play() { played.push({ src: this.src, sink: this.sinkId }); return Promise.resolve(); }
    pause() {}
  }
  if (opts.setSink !== false) El.prototype.setSinkId = function (id) { if (opts.failSink && id) return Promise.reject(new Error("NotFoundError")); sinks.push(id); this.sinkId = id; return Promise.resolve(); };
  class AC { constructor() { this.sinkId = ""; } }
  if (opts.setSink !== false) AC.prototype.setSinkId = function (id) { sinks.push("ctx:" + id); this.sinkId = id; return Promise.resolve(); };
  const win = { HTMLMediaElement: El, Audio: El, AudioContext: AC };
  win.fetch = (url, init) => {
    fetched.push(url);
    if (init && init.method === "POST") { posts.push({ url, body: init.body }); return Promise.resolve({ json: async () => ({ ok: true }) }); }
    return Promise.resolve({ blob: async () => "BLOB:" + url });
  };
  const ctx = vm.createContext({ window: win, globalThis: win, Promise, console, setTimeout, clearTimeout });
  ctx.window = win;
  vm.runInContext(fs.readFileSync(path.join(dir, "vibe-music.js"), "utf8").replace("typeof window !== \"undefined\" ? window : globalThis", "window"), ctx);
  vm.runInContext(fs.readFileSync(path.join(dir, "sound-output.js"), "utf8").replace("typeof window !== \"undefined\" ? window : globalThis", "window"), ctx);
  const S = win.KhordegirSound, Vb = win.KhordegirVibe;
  const prefs = Object.assign({}, opts.prefs || {});
  const server = { outputs: [
    { id: "pulse:jack", sink: "alsa_output.pci.analog-stereo", label: "Built-in Audio — Headphones", description: "Built-in Audio Analog Stereo", kind: "jack" },
    { id: "speakers", sink: "khordegir_speakers", label: "Laptop speakers (hidden by the jack — choosing it makes them available)", description: "Laptop speakers", kind: "speakers", virtual: true },
  ] };
  if (opts.realSpeakers) server.outputs.push({ id: "pulse:khordegir_speakers", sink: "khordegir_speakers", label: "Laptop speakers", description: "Laptop speakers", kind: "speakers" });
  const devs = [{ kind: "audiooutput", deviceId: "default", label: "Default" }, { kind: "audiooutput", deviceId: "dev-jack", label: "Built-in Audio Analog Stereo" },
    { kind: "audiooutput", deviceId: "dev-usb", label: "USB Speaker" }];
  if (opts.realSpeakers && opts.browserSeesSpeakers) devs.push({ kind: "audiooutput", deviceId: "dev-spk", label: "Laptop speakers" });
  S.configure({ prefs: () => prefs, outputs: Vb.mergeOutputs(server, devs), caps: { setSink: opts.setSink !== false, server: opts.server !== false },
    onNote: (t) => notes.push(t), enable: (f) => enabled.push(f) });
  return { S, win, prefs, played, sinks, posts, fetched, notes, enabled, El, AC };
}
const tick = () => new Promise((r) => setTimeout(r, 5));

(async () => {
  const out = {};
  // 1. defaults: System default everywhere; the pronunciation follows the Studio sound
  let h = load({});
  out.defaults = { studio: h.S.target("studio").plan, pron: h.S.choice({ dictPronOut: "@studio" }, "pron"), pronUndef: h.S.choice({}, "pron"),
    list: h.S.outputs.map((o) => o.label) };
  // 2. Studio sound → USB; the pronunciation (Same as Studio sound) follows; its own "System default" wins over it
  h = load({ prefs: { soundOut: "browser:dev-usb", soundOutLabel: "USB Speaker", dictPronOut: "@studio" } });
  let r = h.S.playUrl("blob:1", "pron"); await r.done;
  const a = { pronPlayed: h.played.slice(), studioPlan: h.S.target("studio").plan };
  h.prefs.dictPronOut = ""; r = h.S.playUrl("blob:2", "pron"); await r.done;
  out.override = Object.assign(a, { ownDefault: h.played[h.played.length - 1] });
  // 3. the vibe picker: its own choice, or Same as Studio sound
  out.vibe = { own: h.S.choice({ vibeOut: "", soundOut: "browser:dev-usb" }, "vibe"), same: h.S.choice({ vibeOut: "@studio", soundOut: "browser:dev-usb", soundOutLabel: "USB Speaker" }, "vibe") };
  // 4. Laptop speakers hidden by the jack: listed; choosing them asks for the forcing helper (studio.js → audio_out)
  h = load({ prefs: { soundOut: "speakers", soundOutLabel: "Laptop speakers" } });
  r = h.S.playUrl("blob:3", "studio"); await r.done;
  out.hidden_speakers = { listed: h.S.outputs.some((o) => o.virtual && /Laptop speakers/.test(o.label)), plan: h.S.target("studio").plan, enabled: h.enabled, played: h.played };
  // 4b. once available and listed by the browser: the page plays there itself
  h = load({ prefs: { soundOut: "speakers" }, realSpeakers: true, browserSeesSpeakers: true });
  r = h.S.playUrl("blob:4", "pron"); await r.done;
  out.real_speakers = { plan: h.S.target("pron").plan, played: h.played };
  // 5. a browser without setSinkId (Firefox) or a sink the browser doesn't list: the Studio server plays the clip
  h = load({ prefs: { soundOut: "speakers" }, realSpeakers: true, setSink: false });
  r = h.S.playUrl("blob:5", "pron"); await r.done;
  out.server_path = { plan: h.S.target("pron").plan, posts: h.posts.map((p) => p.url), played: h.played.length };
  h = load({ prefs: { soundOut: "speakers" }, realSpeakers: true, setSink: false, server: false });
  out.unreachable = h.S.target("pron").plan;
  // 6. every other media element follows the Studio output; the vibe's own elements and muted ones are left alone
  h = load({ prefs: { soundOut: "browser:dev-usb", soundOutLabel: "USB Speaker" } });
  const e1 = new h.El("/preview.wav"); await e1.play();
  const e2 = new h.El("/vibe.mp3"); e2.__ksSkip = true; await e2.play();
  const e3 = new h.El("/cam"); e3.muted = true; await e3.play();
  const e4 = new h.El("/word.ogg"); e4.dataset.soundFeature = "pron"; h.prefs.dictPronOut = ""; await e4.play();
  out.install = { played: h.played };
  // 7. AudioContexts (notification chime, stage sound effects)
  const c = new h.AC(); await h.S.applyCtx(c, "studio");
  out.ctx = { sink: c.sinkId };
  // 7b. the stage frame's sound effects: an AudioContext made inside the frame follows too (stage engine untouched)
  class FrameAC { constructor() { this.sinkId = ""; } setSinkId(id) { this.sinkId = id; return Promise.resolve(); } }
  const frame = { AudioContext: FrameAC };
  const hooked = h.S.installFrame(frame), again = h.S.installFrame(frame);
  const fc = new frame.AudioContext(); await new Promise((r) => setTimeout(r, 0));
  out.frame = { hooked, again, sink: fc.sinkId, isAC: fc instanceof FrameAC, cross: h.S.installFrame(null) };
  // 8. a device that refuses: back to System default, said quietly
  h = load({ prefs: { soundOut: "browser:dev-usb", soundOutLabel: "USB Speaker" }, failSink: true });
  r = h.S.playUrl("blob:6", "studio"); await r.done;
  out.refused = { played: h.played, notes: h.notes };
  // 9. an unplugged remembered device: System default
  h = load({ prefs: { soundOut: "browser:gone", soundOutLabel: "Old headset" } });
  out.missing = { t: h.S.target("studio") };
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(e && e.stack || e); process.exit(1); });
