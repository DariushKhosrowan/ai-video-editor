/* Editor autosave + crash recovery (shared by the editor page and server.js / node tests).
 *
 * Every edit is kept twice before you press Save:
 *   1. at once in this browser (localStorage "khordegir_editor_draft:<project>") — survives a server crash / restart;
 *   2. a moment later on the server (PUT /api/projects/<name>/draft, debounced, at most every `maxWait` ms during a
 *      burst; a closing tab sends the last one with navigator.sendBeacon) — survives a browser crash, another browser,
 *      a cleared cache. The server writes it atomically to <project>/.khordegir-drafts/editor.json.
 * Saving video.yaml clears both. When a project opens and a draft that differs from video.yaml is found (the newest
 * of the two), the editor offers "Restore unsaved changes from <time>?" — Restore / Discard. A draft made on an older
 * video.yaml (it was saved elsewhere since) says so.
 */
export const DRAFT_PREFIX = "khordegir_editor_draft:";

/** FNV-1a 32-bit of a string, hex — the identity of the video.yaml text a draft was made on. */
export function hashText(s) {
  let h = 0x811c9dc5;
  const str = String(s == null ? "" : s);
  for (let i = 0; i < str.length; i++) {
    h ^= str.charCodeAt(i);
    h = Math.imul(h, 0x01000193) >>> 0;
  }
  return h.toString(16).padStart(8, "0");
}

export function draftUrl(project) {
  return `/api/projects/${encodeURIComponent(project)}/draft`;
}

/** A well-formed draft: { v, project, base, savedAt (unix s), activeIndex, data: { slides: [...] } }. */
export function isDraft(d) {
  return !!(d && typeof d === "object" && d.data && typeof d.data === "object" && Array.isArray(d.data.slides));
}

export function createAutosave(opts = {}) {
  const fetchImpl = opts.fetch || (typeof fetch !== "undefined" ? fetch.bind(globalThis) : null);
  const storage = opts.storage || (typeof localStorage !== "undefined" ? localStorage : null);
  const delay = opts.delay ?? 1200;
  const maxWait = opts.maxWait ?? 8000;
  const now = opts.now || (() => Date.now());
  const setT = opts.setTimeout || ((f, ms) => setTimeout(f, ms));
  const clearT = opts.clearTimeout || ((t) => clearTimeout(t));
  let project = null;
  let base = "";
  let timer = 0;
  let burstStart = 0;
  let pending = null;
  let inflight = Promise.resolve(true);
  let lastSaved = 0;

  const key = () => DRAFT_PREFIX + project;

  function start(name, baseHash) {
    cancel();
    project = name;
    base = baseHash || "";
  }

  function cancel() {
    if (timer) clearT(timer);
    timer = 0;
    burstStart = 0;
    pending = null;
  }

  /** Call on every edit (setDirty(true)): the local copy at once, the server copy debounced. */
  function changed(data, activeIndex = 0) {
    if (!project || !data) return null;
    const d = { v: 1, project, base, savedAt: now() / 1000, activeIndex, data: JSON.parse(JSON.stringify(data)) };
    pending = d;
    try {
      if (storage) storage.setItem(key(), JSON.stringify(d));
    } catch (_) {
      // quota / private mode: the server copy still follows
    }
    if (timer) clearT(timer);
    if (!burstStart) burstStart = now();
    const wait = Math.max(0, Math.min(delay, maxWait - (now() - burstStart)));
    timer = setT(flush, wait);
    return d;
  }

  /** Send the pending draft to the server now (resolves true when it was stored). */
  function flush() {
    if (timer) clearT(timer);
    timer = 0;
    burstStart = 0;
    const d = pending;
    pending = null;
    if (!d || !fetchImpl) return inflight;
    inflight = inflight
      .then(() => fetchImpl(draftUrl(d.project), { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(d) }))
      .then((r) => {
        const ok = !!(r && r.ok);
        if (ok) lastSaved = d.savedAt;
        return ok;
      })
      .catch(() => {
        pending = pending || d; // server down: keep it for the next try (the local copy is already safe)
        return false;
      });
    return inflight;
  }

  /** Tab closing: hand the last unsent draft to the browser (it is delivered after the page is gone). */
  function beacon(sendBeacon) {
    if (!pending || !sendBeacon) return false;
    const d = pending;
    pending = null;
    if (timer) clearT(timer);
    timer = 0;
    try {
      return !!sendBeacon(draftUrl(d.project), new Blob([JSON.stringify(d)], { type: "text/plain" }));
    } catch (_) {
      return false;
    }
  }

  /** After Save (or Discard): forget both copies. */
  async function clear() {
    cancel();
    try {
      if (storage && project) storage.removeItem(key());
    } catch (_) {
      // ignore
    }
    if (fetchImpl && project) {
      try {
        await inflight;
        await fetchImpl(draftUrl(project), { method: "DELETE" });
      } catch (_) {
        // the server copy is cleared on the next save
      }
    }
  }

  /** The draft to offer when the project opens: the newest of server + local that differs from what was loaded. */
  async function find(currentData, currentBase) {
    let server = null;
    if (fetchImpl && project) {
      try {
        const r = await fetchImpl(draftUrl(project), { cache: "no-store" });
        if (r && r.ok) server = (await r.json()).draft || null;
      } catch (_) {
        server = null;
      }
    }
    let local = null;
    try {
      local = storage ? JSON.parse(storage.getItem(key()) || "null") : null;
    } catch (_) {
      local = null;
    }
    const cands = [server, local].filter((d) => isDraft(d) && (!d.project || d.project === project));
    if (!cands.length) return null;
    cands.sort((a, b) => (+b.savedAt || 0) - (+a.savedAt || 0));
    const d = cands[0];
    if (JSON.stringify(d.data) === JSON.stringify(currentData)) {
      await clear(); // nothing unsaved after all
      return null;
    }
    return Object.assign({}, d, { from: d === server ? "server" : "browser", stale: !!(d.base && currentBase && d.base !== currentBase) });
  }

  return {
    start, changed, flush, beacon, clear, find, cancel,
    get project() { return project; },
    get pending() { return pending; },
    get lastSaved() { return lastSaved; },
  };
}

/** "Restore unsaved changes from 14:32 (today)?" */
export function recoveryQuestion(d, lang = "en", nowMs = Date.now()) {
  const t = new Date((+d.savedAt || 0) * 1000);
  const sameDay = new Date(nowMs).toDateString() === t.toDateString();
  const when = sameDay ? t.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" }) : t.toLocaleString([], { dateStyle: "medium", timeStyle: "short" });
  const stale = d.stale ? (lang === "fa" ? " (video.yaml پس از آن جای دیگری ذخیره شده است)" : " (video.yaml was saved elsewhere since)") : "";
  return lang === "fa" ? `بازیابی تغییرات ذخیره‌نشده از ${when}؟${stale}` : `Restore unsaved changes from ${when}?${stale}`;
}
