// Runs live_ui/dictionary.js in node with a fake browser and checks where a word's pronunciation comes from.
// Usage: node pron_source.cjs <dictionary.js> → prints one JSON object of scenario results (test_pronunciation_source.py).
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
  window.window = window;
  const document = { readyState: "loading", addEventListener: () => {}, body: { classList: { contains: () => !!opts.recording, toggle: () => {} } }, getElementById: () => null };
  class Audio { constructor(u) { this.src = u; } play() { played.push(this.src); return Promise.resolve(); } pause() {} }
  class SpeechSynthesisUtterance { constructor(t) { this.text = t; } }
  class CustomEvent { constructor(type, init) { this.type = type; this.detail = init && init.detail; } }
  let blobN = 0;
  const URL_ = { createObjectURL: () => "blob:" + (++blobN), revokeObjectURL: () => {} };
  const resp = (status, body, json) => ({ ok: status >= 200 && status < 300, status, json: async () => json || {}, blob: async () => ({ body }) });
  const fetch = (url, init) => {
    calls.push(url);
    if (url.startsWith("/live/tts/status")) return Promise.resolve(resp(200, "", opts.tts === false ? { engine: null } : { engine: "piper", model_ready: true }));
    if (url.startsWith("/live/tts?")) return Promise.resolve(resp(200, "wav"));
    if (url.startsWith("/live/dict/say")) {
      const mode = opts.say || "ok";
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
  return { D: window.KhordegirDict, calls, played, statuses, events, spoken, prefs };
}

const say = (h) => h.calls.filter((u) => u.startsWith("/live/dict/say"));
const tts = (h) => h.calls.filter((u) => u.startsWith("/live/tts?"));
const ev = (h) => h.events.filter((e) => e.type === "khordegir:dict-speak").map((e) => e.detail);

(async () => {
  const out = {};
  // 1. defaults: ▶ is offline, nothing goes to the online sample
  let h = harness({});
  await h.D.speak("apple");
  out.default = { pron: h.D.pronSource(), say: say(h).length, tts: tts(h).length, played: h.played.length, ev: ev(h) };
  // 2. defaults, no Studio voice: only an on-device browser voice (never Google's online one)
  h = harness({ tts: false });
  await h.D.speak("apple");
  out.default_browser = { say: say(h).length, spoken: h.spoken };
  // 2b. no on-device voice at all: says so, never uses the online voice
  h = harness({ tts: false, voices: [{ name: "Microsoft Aria Online (Natural)", lang: "en-US", localService: false }] });
  await h.D.speak("apple");
  out.no_local_voice = { spoken: h.spoken.length, status: h.statuses.map((s) => s.m) };
  // 3. explicit 🌐: online sample, fetched once and cached
  h = harness({});
  await h.D.speak("apple", { source: "online" });
  await h.D.speak("Apple", { source: "online" });
  out.explicit = { say: say(h).length, tts: tts(h).length, played: h.played.length, ev: ev(h), status: h.statuses.map((s) => s.m) };
  // 4. explicit 🌐, network fails: said quietly (not an error), the offline ▶ still works
  h = harness({ say: "throw" });
  await h.D.speak("apple", { source: "online" });
  const afterFail = { tts: tts(h).length, played: h.played.length, status: h.statuses.map((s) => s.m), bad: h.statuses.some((s) => s.bad) };
  await h.D.speak("apple");
  out.explicit_fail = Object.assign(afterFail, { tts_after_play: tts(h).length, played_after: h.played.length });
  // 5. setting "online sample when available": sample first
  h = harness({ prefs: { dictPronSource: "online" } });
  await h.D.speak("apple");
  out.pref_online = { pron: h.D.pronSource(), say: say(h).length, tts: tts(h).length, played: h.played.length };
  // 6. setting online, server offline / no recording: the offline voice plays
  h = harness({ prefs: { dictPronSource: "online" }, say: "offline" });
  await h.D.speak("apple");
  out.pref_online_offline = { say: say(h).length, tts: tts(h).length, played: h.played.length, status: h.statuses.map((s) => s.m), bad: h.statuses.some((s) => s.bad) };
  h = harness({ prefs: { dictPronSource: "online" }, say: "none" });
  await h.D.speak("apple"); await h.D.speak("apple");
  out.pref_online_none = { say: say(h).length, tts: tts(h).length };
  // 7. setting online, slow network: gives up and reads offline (no endless wait)
  h = harness({ prefs: { dictPronSource: "online" }, say: "hang" });
  const t0 = Date.now();
  await h.D.speak("apple");
  out.pref_online_slow = { ms: Date.now() - t0, tts: tts(h).length, played: h.played.length };
  // 8. a phrase never asks for an online sample; recording: nothing at all
  h = harness({ prefs: { dictPronSource: "online" } });
  await h.D.speak("ice cream"); await h.D.speak("ice cream", { source: "online" });
  out.phrase = { say: say(h).length, tts: tts(h).length };
  h = harness({ recording: true });
  await h.D.speak("apple", { source: "online" }); await h.D.speak("apple");
  out.recording = { calls: h.calls.length, played: h.played.length };
  // 9. the 🌐 button markup: only for a single word
  h = harness({});
  out.button = { word: h.D.onlineButton("apple", 'data-do="speak-online"'), phrase: h.D.onlineButton("ice cream", 'data-do="speak-online"') };
  console.log(JSON.stringify(out));
})().catch((e) => { console.error(e && e.stack || e); process.exit(1); });
