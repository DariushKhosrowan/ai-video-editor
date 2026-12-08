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
  function actionForKey(ev) {
    if (ev.ctrlKey || ev.metaKey || ev.altKey) return null;
    return KEY_ACTIONS[ev.key] || null;
  }

  function create(onState) {
    let state = null;
    const bc = typeof BroadcastChannel === "function" ? new BroadcastChannel("khordegir-live") : null;
    function accept(s) {
      if (!s || typeof s.beat !== "number") return;
      if (state && s.seq < state.seq && s.startedAt === state.startedAt) return; // stale
      state = s;
      onState(s);
    }
    if (bc) bc.onmessage = (ev) => {
      const m = ev.data || {};
      if (m.type === "state") accept(m.state);
      else if (m.type === "local" && state) localApply(m.action, false);
    };
    // Offline fallback (server down): apply locally and relay to sibling pages.
    function localApply(action, relay) {
      if (!state) return;
      const s = Object.assign({}, state);
      if (action === "next") { s.beat = Math.min(s.total, s.beat + 1); s.blank = false; }
      else if (action === "prev") { s.beat = Math.max(1, s.beat - 1); s.blank = false; }
      else if (action === "first") { s.beat = 1; s.blank = false; }
      else if (action === "last") { s.beat = s.total; s.blank = false; }
      else if (action === "blank") s.blank = !s.blank;
      s.seq += 1;
      state = s; onState(s);
      if (relay && bc) bc.postMessage({ type: "local", action });
    }
    async function go(action, beat) {
      try {
        const r = await fetch("/live/go", { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ action, beat }) });
        const s = await r.json();
        if (s && s.ok) { accept(s); if (bc) bc.postMessage({ type: "state", state: s }); }
      } catch (_) { localApply(action, true); }
    }
    function connect() {
      const es = new EventSource("/live/events");
      es.onmessage = (ev) => { try { accept(JSON.parse(ev.data)); } catch (_) {} };
      es.onerror = () => { document.documentElement.classList.add("live-offline"); };
      es.onopen = () => { document.documentElement.classList.remove("live-offline"); };
      return es;
    }
    window.addEventListener("keydown", (ev) => {
      const tag = (ev.target && ev.target.tagName) || "";
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      const a = actionForKey(ev);
      if (!a) return;
      ev.preventDefault();
      if (!ev.repeat) go(a);
    });
    connect();
    return { go, get state() { return state; } };
  }
  window.KhordegirLive = { create, actionForKey, KEY_ACTIONS };
})();
