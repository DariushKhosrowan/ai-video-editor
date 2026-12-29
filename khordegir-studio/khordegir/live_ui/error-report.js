/* Error reports for every Studio dialog and job panel — complete, copyable, and never an empty red box.
 *
 * KhError.fromResponse(resp, where, request)  → a report from an HTTP reply (JSON {ok:false, error, type, traceback} or not)
 * KhError.fromException(err, where, request) → a report from a JS exception / rejected promise
 * KhError.show(el, report)                    → renders it into el (message, when, where + HTTP status, server exception
 *                                              type + traceback, the request summary, the JS stack) with "Copy details"
 * KhError.report(report)                      → the same text on the console, the Studio server's terminal
 *                                              (POST /live/client-error) and the desktop app's terminal (IPC)
 * KhError.text(report)                        → the full plain-text report (what "Copy details" copies)
 * Uncaught JS errors and unhandled promise rejections are reported too (and shown in the open dialog's error box, when
 * one is showing). Pure functions are exported for node tests.
 */
(function (root) {
  "use strict";
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const stamp = () => new Date().toISOString();

  /** What a request asked for, in one short line per key (no file contents, no secrets). */
  function summarize(req) {
    if (!req || typeof req !== "object") return req == null ? "" : String(req).slice(0, 400);
    const p = req.prefs && typeof req.prefs === "object" ? req.prefs : {};
    const out = {};
    const pick = (k, v) => { if (v !== undefined && v !== "" && v !== null) out[k] = v; };
    pick("recording", req.recording);
    pick("crisp", req.crisp);
    pick("quality", req.quality);
    pick("name", req.name);
    if ("voice" in p) pick("voice", p.voice ? (p.voicePreset || "on") + (p.voiceLufs != null ? ` @ ${p.voiceLufs} LUFS` : "") + (p.voiceTruePeak != null ? ` · TP ${p.voiceTruePeak}` : "") : "off");
    pick("voiceFile", req.voiceFile);
    if ("music" in p) pick("music", p.music ? (p.musicTracks || "on") + (p.musicLevel != null ? ` @ ${p.musicLevel} dB` : "") : "off");
    if ("logo" in p) pick("logo", p.logo ? (p.logoFile || "built-in") + " " + (p.logoPos || "") : "off");
    if (Array.isArray(req.extras) && req.extras.length) pick("extras", req.extras.join(","));
    if ("publish" in req) pick("publish", req.publish ? JSON.stringify(req.publish) : "off");
    if (req.profile) pick("profile", req.profile);
    Object.keys(req).forEach((k) => { if (!(k in out) && k !== "prefs" && typeof req[k] !== "object") pick(k, req[k]); });
    return Object.keys(out).map((k) => `${k}=${typeof out[k] === "string" ? out[k] : JSON.stringify(out[k])}`).join(" · ");
  }

  function make(o) {
    const r = Object.assign({ when: stamp(), title: "", where: "", status: null, message: "", type: "", traceback: "", hint: "",
      request: "", stack: "", extra: "" }, o || {});
    if (r.request && typeof r.request === "object") r.request = summarize(r.request);
    if (!String(r.message || "").trim()) {
      r.message = "Unknown error — no message from " + (r.where || "the Studio") + (r.status ? ` (HTTP ${r.status})` : "");
    }
    return r;
  }

  /** A report from an HTTP reply. ``text``: the body already read (else it is read here). */
  async function fromResponse(resp, where, request, text) {
    let body = text;
    if (body == null) { try { body = await resp.text(); } catch (e) { body = ""; } }
    let j = null;
    try { j = body ? JSON.parse(body) : null; } catch (_) { j = null; }
    const status = resp ? resp.status : null;
    if (j && typeof j === "object") {
      return make({ where, status, request, message: j.error || j.message || "", type: j.type || "", traceback: j.traceback || "",
        hint: j.hint || "", extra: j.error ? "" : body.slice(0, 2000) });
    }
    return make({ where, status, request, message: `HTTP ${status} ${(resp && resp.statusText) || ""}`.trim() + (body ? "" : " (empty reply)"),
      extra: body ? "reply (not JSON):\n" + body.slice(0, 2000) : "" });
  }

  function fromException(err, where, request) {
    const e = err && err.reason !== undefined && !(err instanceof Error) ? err.reason : err;
    const isErr = e instanceof Error || (e && typeof e === "object" && "message" in e);
    return make({ where, request, type: isErr ? (e.name || "Error") : typeof e, message: isErr ? e.message : String(e == null ? "" : e),
      stack: isErr && e.stack ? String(e.stack) : "" });
  }

  /** "Export could not start: ValueError: …" — what went wrong, in one line. */
  function headline(r) {
    const typed = r.type && !String(r.message).startsWith(r.type) && !/^(string|undefined|object)$/.test(r.type) ? r.type + ": " : "";
    return (r.title ? r.title + ": " : "") + typed + (r.message || "Unknown error — no message from " + (r.where || "the Studio"));
  }

  function text(r) {
    const L = ["✗ " + headline(r)];
    L.push(`when: ${r.when}`);
    if (r.where) L.push(`where: ${r.where}${r.status ? ` → HTTP ${r.status}` : ""}`);
    if (r.hint) L.push(`fix: ${r.hint}`);
    if (r.request) L.push(`request: ${r.request}`);
    if (r.traceback) L.push("server traceback:\n" + String(r.traceback).trimEnd());
    if (r.stack) L.push("JS stack:\n" + String(r.stack).trimEnd());
    if (r.extra) L.push(String(r.extra).trimEnd());
    try { L.push(`page: ${location.pathname} · ${navigator.userAgent}`); } catch (_) {}
    return L.join("\n");
  }

  const sent = new Set();
  function report(r) {
    const t = text(r);
    const key = t.split("\n").filter((x) => !x.startsWith("when:")).join("\n");
    if (sent.has(key)) return t;  // the same error once (a poll loop would repeat it)
    sent.add(key); if (sent.size > 200) sent.clear();
    try { console.error("[studio error] " + (r.where || "page") + ": " + t); } catch (_) {}
    try {
      if (root.khordegirDesktop && typeof root.khordegirDesktop.reportError === "function") root.khordegirDesktop.reportError(t);
    } catch (_) {}
    try {
      if (r.where !== "/live/client-error" && typeof fetch === "function") {
        fetch("/live/client-error", { method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ where: r.where, text: t }) }).catch(() => {});
      }
    } catch (_) {}
    return t;
  }

  /** Render ``r`` into ``el`` (a red box): the headline, then the full details (open) and "Copy details". */
  function show(el, r) {
    if (!el) return r;
    const t = text(r);
    el.hidden = false;
    el.classList.add("kh-error");
    el.innerHTML = `<div class="kh-err-head">✗ ${esc(headline(r))}</div>` +
      (r.hint ? `<div class="kh-err-hint">Fix: ${esc(r.hint)}</div>` : "") +
      `<div class="kh-err-meta">${esc(r.when)}${r.where ? " · " + esc(r.where) : ""}${r.status ? " · HTTP " + esc(r.status) : ""}</div>` +
      `<details class="kh-err-details" open><summary>Details</summary><pre class="kh-err-text">${esc(t)}</pre></details>` +
      `<button type="button" class="btn kh-err-copy">Copy details</button> <span class="kh-err-copied" aria-live="polite"></span>`;
    const b = el.querySelector(".kh-err-copy");
    b.onclick = async () => {
      let ok = false;
      try { await navigator.clipboard.writeText(t); ok = true; } catch (_) {
        try { const ta = document.createElement("textarea"); ta.value = t; document.body.appendChild(ta); ta.select(); ok = document.execCommand("copy"); ta.remove(); } catch (_) {}
      }
      el.querySelector(".kh-err-copied").textContent = ok ? "copied" : "select the text above and copy it";
    };
    el.dataset.errorText = t;
    return r;
  }

  /** fetch + JSON that turns every failure (network, HTTP error, non-JSON, {ok:false}) into {ok:false, report}. */
  async function fetchJSON(url, opts, request) {
    let resp;
    try { resp = await fetch(url, opts); } catch (e) {
      const r = fromException(e, url, request);
      r.message = "the Studio did not answer (" + r.message + ") — is it still running?";
      return { ok: false, error: r.message, report: r };
    }
    const body = await resp.text().catch(() => "");
    let j = null;
    try { j = body ? JSON.parse(body) : null; } catch (_) { j = null; }
    if (resp.ok && j && typeof j === "object" && j.ok !== false) return j;
    const r = await fromResponse(resp, url, request, body);
    return Object.assign({}, j && typeof j === "object" ? j : {}, { ok: false, error: r.message, report: r });
  }

  // uncaught errors + unhandled rejections: reported, and shown in the error box of an open dialog that has one
  if (root.addEventListener) {
    const onErr = (r) => {
      report(r);
      try {
        const box = document.querySelector("dialog[open] [data-kh-error-box]");
        if (box && box.dataset.khBusy === "1") show(box, r);
      } catch (_) {}
    };
    root.addEventListener("error", (ev) => {
      if (!ev || (!ev.error && !ev.message)) return;  // a failed <img>/<audio> load: not a script error
      const r = fromException(ev.error || ev.message, "page script");
      if (!r.stack && ev.filename) r.stack = `${ev.filename}:${ev.lineno}:${ev.colno}`;
      onErr(r);
    });
    root.addEventListener("unhandledrejection", (ev) => onErr(fromException(ev.reason, "unhandled promise rejection")));
  }

  const api = { summarize, make, headline, fromResponse, fromException, text, report, show, fetchJSON };
  root.KhError = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
