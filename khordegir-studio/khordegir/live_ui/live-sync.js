/* Khordegir live sync — shared by /stage and /prompter (served by `khordegir live`).
   Server-Sent Events from /live/events carry the one shared {beat,total,blank,seq}; keys POST to /live/go.
   BroadcastChannel relays between pages of the same browser, so they stay in lock-step even if the
   server is briefly unreachable (the server stays the source of truth whenever it answers). */
(function () {
  "use strict";
  const KEY_ACTIONS = {
    ArrowRight: "next", " ": "next", Spacebar: "next", PageDown: "next", ArrowDown: "next", Enter: "next", n: "next", N: "next",
    ArrowLeft: "prev", PageUp: "prev", ArrowUp: "prev", Backspace: "prev", p: "prev", P: "prev",
    b: "blank", B: "blank", ".": "blank", Home: "first", End: "last",
  };
  // Optional custom bindings (studio Preferences): { next: ["ArrowRight", ...], prev: [...], blank: [...], ... }.
  let custom = null;
  try { const raw = localStorage.getItem("khordegir_live_keys"); if (raw) custom = JSON.parse(raw); } catch (_) { custom = null; }
  function setBindings(map) {
    custom = map && typeof map === "object" ? map : null;
    try { if (custom) localStorage.setItem("khordegir_live_keys", JSON.stringify(custom)); else localStorage.removeItem("khordegir_live_keys"); } catch (_) {}
  }
  function actionForKey(ev) {
    if (ev.ctrlKey || ev.metaKey || ev.altKey) return null;
    if (custom) {
      for (const a of Object.keys(custom)) if (Array.isArray(custom[a]) && custom[a].includes(ev.key)) return a;
    }
    return KEY_ACTIONS[ev.key] || null;
  }

  // opts.passive: no EventSource of its own (embedded stage in /studio, prompter thumbnails). Browsers allow only
  // ~6 open HTTP/1.1 connections per host, so every embedded page holding an SSE stream starved the key POSTs once
  // a studio, a prompter (2 thumbnails) and a stage were open together. Passive pages read /live/state once and then
  // follow the BroadcastChannel, which every SSE page re-broadcasts to.
  function create(onState, opts) {
    opts = opts || {};
    let state = null;
    const bc = typeof BroadcastChannel === "function" ? new BroadcastChannel("khordegir-live") : null;
    // pressedAt: performance.now() of the key press / click that caused this state (this page only). A recorder stamps
    // the beat change at the press, not when the server answered, so a slow laptop or network never shifts the timing.
    let lastPress = 0; // the SSE echo of our own press can arrive before the POST's answer: it still carries the press time
    function accept(s, pressedAt) {
      if (!s || typeof s.beat !== "number") return;
      if (state && s.seq < state.seq && s.startedAt === state.startedAt) return; // stale
      if (state && s.seq === state.seq && s.startedAt === state.startedAt && s.beat === state.beat && s.blank === state.blank
          && ((s.cue || {}).n || 0) === ((state.cue || {}).n || 0)) return; // duplicate relay
      if (!pressedAt && lastPress && performance.now() - lastPress < 3000) pressedAt = lastPress;
      if (pressedAt) lastPress = 0;
      state = s;
      onState(s, pressedAt ? { pressedAt } : {});
    }
    if (bc) bc.onmessage = (ev) => {
      const m = ev.data || {};
      if (m.type === "state") accept(m.state);
      else if (m.type === "local" && state) localApply(m.action, false, m.beat);
    };
    // Offline fallback (server down): apply locally and relay to sibling pages.
    function localApply(action, relay, beat, pressedAt) {
      if (!state) return;
      const s = Object.assign({}, state);
      if (action === "next") { s.beat = Math.min(s.total, s.beat + 1); s.blank = false; }
      else if (action === "prev") { s.beat = Math.max(1, s.beat - 1); s.blank = false; }
      else if (action === "first") { s.beat = 1; s.blank = false; }
      else if (action === "last") { s.beat = s.total; s.blank = false; }
      else if (action === "goto" && beat) { s.beat = Math.max(1, Math.min(s.total, beat)); s.blank = false; }
      else if (action === "blank") s.blank = !s.blank;
      s.seq += 1;
      state = s; onState(s, pressedAt ? { pressedAt } : {});
      if (relay && bc) bc.postMessage({ type: "local", action, beat });
    }
    async function go(action, beat, at) {
      const pressedAt = typeof at === "number" && at > 0 ? at : (typeof performance !== "undefined" ? performance.now() : 0);
      lastPress = pressedAt;
      try {
        const r = await fetch("/live/go", { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action, beat }) });
        const s = await r.json();
        if (s && s.ok) { accept(s, pressedAt); if (bc) bc.postMessage({ type: "state", state: s }); }
      } catch (_) { localApply(action, true, beat, pressedAt); }
    }
    function connect() {
      if (opts.passive) {
        fetch("/live/state").then((r) => r.json()).then(accept).catch(() => {});
        return null;
      }
      const es = new EventSource("/live/events");
      es.onmessage = (ev) => {
        try {
          const s = JSON.parse(ev.data); const before = state;
          accept(s);
          if (bc && state === s && state !== before) bc.postMessage({ type: "state", state: s });
        } catch (_) {}
      };
      es.onerror = () => { document.documentElement.classList.add("live-offline"); };
      es.onopen = () => { document.documentElement.classList.remove("live-offline"); };
      return es;
    }
    // Jump: type the beat number, then Enter (or G). Digits time out after 2 s; plain Enter = next.
    let digits = "", digitsAt = 0;
    if (!opts.noKeys) window.addEventListener("keydown", (ev) => {
      const tag = (ev.target && ev.target.tagName) || "";
      const typing = (tag === "INPUT" && !/^(checkbox|radio|button)$/i.test(ev.target.type || "")) || tag === "TEXTAREA" || tag === "SELECT";
      if (typing || ev.defaultPrevented || document.querySelector("dialog.timeline[open]")) return;
      // a floating panel (Export…) keeps only the keys of its own fields and keyboard-focused controls (float-window.js)
      if (window.KhFloat && window.KhFloat.keyOwner(ev) === "dialog") return;
      if (window.KhPower && window.KhPower.on) return;  // Upload-only mode: the Studio is paused
      if (!ev.ctrlKey && !ev.metaKey && !ev.altKey && /^[0-9]$/.test(ev.key)) {
        if (Date.now() - digitsAt > 2000) digits = "";
        digits = (digits + ev.key).slice(-3); digitsAt = Date.now();
        document.dispatchEvent(new CustomEvent("khordegir-live-digits", { detail: digits }));
        return;
      }
      if (digits && Date.now() - digitsAt <= 2000 && (ev.key === "Enter" || ev.key === "g" || ev.key === "G")) {
        ev.preventDefault();
        const n = parseInt(digits, 10); digits = "";
        document.dispatchEvent(new CustomEvent("khordegir-live-digits", { detail: "" }));
        if (n >= 1) go("goto", n, ev.timeStamp);
        return;
      }
      const a = actionForKey(ev);
      if (!a) return;
      ev.preventDefault();
      if (!ev.repeat) go(a, undefined, ev.timeStamp);
    });
    connect();
    return { go, get state() { return state; } };
  }
  window.KhordegirLive = { create, actionForKey, setBindings, KEY_ACTIONS };
})();
