// Runs live_ui/dictionary.js in node with a fake browser: 🌐 accent preference, variants (record: noun / verb), the
// rate-limit "busy" message (never "offline"), and that pronunciations go through the Studio sound output (sound-output.js).
// Usage: node pron_v2.cjs <dictionary.js> → one JSON object of scenario results (test_sound_output.py / test_pronounce_chain).
"use strict";
const fs = require("fs");
const src = fs.readFileSync(process.argv[2], "utf8");

function harness(opts) {
  const calls = [], played = [], statuses = [], events = [], spoken = [];
  const prefs = Object.assign({}, opts.prefs || {});
  const listeners = {};
  const window = {
    studio: { prefs: () => prefs, api: { setStatus: (m, bad) => statuses.push({ m, bad: !!bad }), recording: () => !!opts.recording } },
    addEventListener: (t, f) => { (listeners[t] = listeners[t] || []).push(f); },
    dispatchEvent: (e) => { events.push({ type: e.type, detail: e.detail }); return true; },
    speechSynthesis: {
      getVoices: () => opts.voices || [{ name: "Google US English", lang: "en-US", localService: false }, { name: "eSpeak en", lang: "en-US", localService: true }],
      cancel: () => {}, speak: (u) => spoken.push({ text: u.text, voice: u.voice && u.voice.name }),
    },
    innerWidth: 1200, innerHeight: 800,
  };
  const routed = [];
  if (opts.sound) window.KhordegirSound = { playUrl: (u, f) => { routed.push({ u, f }); played.push(u); return { audio: { onended: null }, done: Promise.resolve() }; } };
  window.window = window;
  const document = { readyState: "loading", addEventListener: () => {}, body: { classList: { contains: () => !!opts.recording, toggle: () => {} } }, getElementById: () => null };
  class Audio { constructor(u) { this.src = u; } play() { played.push(this.src); return Promise.resolve(); } pause() {} }
  class SpeechSynthesisUtterance { constructor(t) { this.text = t; } }
  class CustomEvent { constructor(type, init) { this.type = type; this.detail = init && init.detail; } }
  let blobN = 0;
  const URL_ = { createObjectURL: () => "blob:" + (++blobN), revokeObjectURL: () => {} };
  const resp = (status, body, json, hdrs) => ({ ok: status >= 200 && status < 300, status, json: async () => json || {}, blob: async () => ({ body }), headers: { get: (n) => (hdrs || {})[n] || null } });
  const fetch = (url, init) => {
    calls.push(url);
    if (url.startsWith("/live/tts/status")) return Promise.resolve(resp(200, "", opts.tts === false ? { engine: null } : { engine: "piper", model_ready: true }));
    if (url.startsWith("/live/tts?")) return Promise.resolve(resp(200, "wav"));
    if (url.startsWith("/live/dict/say")) {
      const mode = opts.say || "ok";
      if (url.startsWith("/live/dict/say/variants")) return Promise.resolve(resp(200, "", { ok: true, status: "found", variants: [{ id: "n1", label: "noun · US" }, { id: "v1", label: "verb · US" }] }));
      if (mode === "ratelimited") return Promise.resolve(resp(503, "", { ok: false, reason: "busy", retry_after: 5 }));
      if (mode === "multi") return Promise.resolve(resp(200, "ogg", null, { "X-Khordegir-Variant": url.indexOf("variant=v1") >= 0 ? "v1" : "n1", "X-Khordegir-Variants": "2", "X-Khordegir-Label": encodeURIComponent(url.indexOf("variant=v1") >= 0 ? "verb · US" : "noun · US") }));
      if (mode === "ok") return Promise.resolve(resp(200, "ogg"));
      if (mode === "none") return Promise.resolve(resp(404, "", { ok: false, reason: "none" }));
      if (mode === "offline") return Promise.resolve(resp(503, "", { ok: false, reason: "offline" }));
      if (mode === "throw") return Promise.reject(new TypeError("Failed to fetch"));
      if (mode === "hang") return new Promise((_res, rej) => { const s = init && init.signal; if (s) s.addEventListener("abort", () => rej(new Error("aborted"))); });
    }
    return Promise.reject(new Error("unexpected fetch " + url));
  };
  const fn = new Function("window", "document", "fetch", "Audio", "SpeechSynthesisUtterance", "CustomEvent", "URL", "MutationObserver", src);
  fn(window, document, fetch, Audio, SpeechSynthesisUtterance, CustomEvent, URL_, class { observe() {} });
  return { D: window.KhordegirDict, calls, played, statuses, events, spoken, prefs, routed };
}

const say = (h) => h.calls.filter((u) => u.startsWith("/live/dict/say"));
(async () => {
  const out = {};
  let h = harness({});
  await h.D.speak("apple", { source: "online" });
  out.accent_default = { url: say(h)[0], accent: h.D.pronAccent() };
  h = harness({ prefs: { dictPronAccent: "uk" } });
  await h.D.speak("apple", { source: "online" });
  out.accent_uk = say(h)[0];
  h = harness({ say: "ratelimited" });
  await h.D.speak("apple", { source: "online" });
  out.ratelimited = { status: h.statuses.map((s) => s.m), bad: h.statuses.some((s) => s.bad) };
  h = harness({ say: "ratelimited", prefs: { dictPronSource: "online" } });
  await h.D.speak("apple");
  out.ratelimited_pref = { status: h.statuses.map((s) => s.m), tts: h.calls.filter((u) => u.startsWith("/live/tts?")).length };
  h = harness({ say: "multi" });
  await h.D.speak("record", { source: "online" });
  await h.D.speak("record", { source: "online", variant: "v1" });
  out.variants = { calls: say(h), status: h.statuses.map((s) => s.m), events: h.events.filter((e) => e.type === "khordegir:dict-sample").map((e) => e.detail) };
  h = harness({ sound: true });
  await h.D.speak("apple", { source: "online" }); await h.D.speak("apple");
  out.routed = h.routed.map((r) => r.f);
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(e && e.stack || e); process.exit(1); });
