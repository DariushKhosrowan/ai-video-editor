/* Export → Upload + schedule on YouTube: the upload fields, shown and editable right on the export page.
   Title · Description · Tags · Playlist · AI-content, with YouTube's limits counted live, where each value comes from,
   the thumbnail and the checks. Every edit is SAVED (POST /live/publish/edits → <episode>/upload-edits.json) so the
   upload after the export, Channel → Publish to YouTube and `khordegir publish` all use it. "Use generated" removes
   your edits. window.KhUploadFields.make(root, {onChange}) → {load(), state(), errors()}. */
(function (root) {
  "use strict";
  const esc = (s) => String(s == null ? "" : s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const FIELDS = ["title", "description", "tags", "playlist", "contains_synthetic_media"];

  function bytes(s) { return typeof TextEncoder !== "undefined" ? new TextEncoder().encode(s).length : unescape(encodeURIComponent(s)).length; }
  function tagList(s) { return String(s || "").split(",").map((t) => t.trim()).filter(Boolean); }
  /** YouTube counts a tag with a space as if quoted (+2), plus a comma between tags. */
  function tagsLength(tags) { return tags.reduce((a, x) => a + x.length + (x.includes(" ") ? 2 : 0), 0) + Math.max(0, tags.length - 1); }
  /** The checks that matter before an export: the video itself does not exist yet, so its errors are not shown. */
  function fieldErrors(checks) { return ((checks && checks.errors) || []).filter((x) => !/video|mp4/i.test(x)); }
  /** Only the fields that differ from what is shown (= generated + saved edits). */
  function diff(vals, meta) {
    const o = {};
    for (const k of FIELDS) if (JSON.stringify(vals[k]) !== JSON.stringify(meta[k])) o[k] = vals[k];
    return o;
  }

  function make(host, opts) {
    opts = opts || {};
    host.classList.add("uf");
    host.innerHTML = `
      <p class="hint uf-head"><span class="uf-src"></span> <span class="uf-saved" aria-live="polite"></span>
        <button type="button" class="btn uf-reset" title="Forget your edits: use the generated title, description, tags and playlist again" hidden>Use generated</button></p>
      <div class="uf-grid">
        <div class="uf-main">
          <label class="uf-f">Title <span class="uf-n" data-n="title"></span></label>
          <input type="text" class="uf-title" data-k="title" spellcheck="true" aria-label="YouTube title">
          <label class="uf-f">Description <span class="uf-n" data-n="description"></span></label>
          <textarea class="uf-desc" data-k="description" rows="7" aria-label="YouTube description"></textarea>
          <label class="uf-f">Tags (comma-separated) <span class="uf-n" data-n="tags"></span></label>
          <input type="text" class="uf-tags" data-k="tags" aria-label="YouTube tags">
          <div class="uf-row"><label class="uf-f">Playlist <input type="text" class="uf-pl" data-k="playlist" aria-label="Playlist"></label>
            <label class="check"><input type="checkbox" class="uf-ai" data-k="contains_synthetic_media"> Altered or synthetic content</label></div>
        </div>
        <div class="uf-side"><img class="uf-thumb" alt="Thumbnail" hidden><p class="hint uf-when"></p><p class="hint uf-fixed"></p><ul class="pub-checks uf-checks"></ul></div>
      </div>`;
    const q = (s) => host.querySelector(s);
    const S = { meta: null, timer: 0, saving: null, err: "", loaded: false };

    function values() {
      return { title: q(".uf-title").value, description: q(".uf-desc").value, tags: tagList(q(".uf-tags").value),
        playlist: q(".uf-pl").value.trim(), contains_synthetic_media: q(".uf-ai").checked };
    }
    function counts() {
      const L = (S.meta && S.meta.limits) || { title: 100, description: 5000, tags: 500 };
      const v = values();
      const set = (k, n, max) => { const el = host.querySelector(`[data-n=${k}]`); el.textContent = `${n}/${max}`; el.classList.toggle("bad", n > max); };
      set("title", v.title.length, L.title); set("description", bytes(v.description), L.description); set("tags", tagsLength(v.tags), L.tags);
    }
    function show(m, keepTyping) {
      S.meta = m; S.loaded = true;
      const active = keepTyping && host.contains(document.activeElement) ? document.activeElement : null;
      const put = (sel, val) => { const el = q(sel); if (el !== active) { if (el.type === "checkbox") el.checked = !!val; else el.value = val; } };
      put(".uf-title", m.title || ""); put(".uf-desc", m.description || ""); put(".uf-tags", (m.tags || []).join(", "));
      put(".uf-pl", m.playlist || ""); put(".uf-ai", m.contains_synthetic_media);
      const ed = m.edited || [];
      q(".uf-reset").hidden = !ed.length;
      const src = (m.sources && m.sources.title) || "";
      q(".uf-src").textContent = ed.length ? `Your edits are saved (${ed.join(", ").replace("contains_synthetic_media", "AI content")}) — every upload of this episode uses them.`
        : `Generated${src ? " from " + src : ""}. Change anything here — it is saved and used for the upload.`;
      const img = q(".uf-thumb");
      if (m.thumbnail) { img.src = "/live/publish/thumb?t=" + Date.now(); img.hidden = false; } else img.hidden = true;
      q(".uf-when").textContent = m.publish_at ? `Scheduled slot now: ${m.publish_at}${m.sources && m.sources.publish_at ? " (" + m.sources.publish_at + ")" : ""}` : "No publish time: it stays private";
      q(".uf-fixed").textContent = `Category ${m.category_id}${m.category_id === "27" ? " (Education)" : ""} · ${m.default_language} · made for kids: ${m.made_for_kids ? "yes" : "no"} · notify subscribers: ${m.notify_subscribers ? "yes" : "no"}`;
      paintChecks();
      counts();
    }
    function paintChecks() {
      const m = S.meta || {};
      const errs = fieldErrors(m.checks), warns = ((m.checks && m.checks.warnings) || []).slice(0, 4);
      q(".uf-checks").innerHTML = (S.err ? `<li class="e">✗ ${esc(S.err)}</li>` : "") + errs.map((x) => `<li class="e">✗ ${esc(x)}</li>`).join("")
        + warns.map((x) => `<li class="w">⚠ ${esc(x)}</li>`).join("") + (errs.length || S.err ? "" : `<li class="ok">✓ every field within YouTube's limits</li>`);
      if (opts.onChange) opts.onChange(api);
    }
    async function load() {
      try {
        const j = await (await fetch("/live/publish/preview", { cache: "no-store" })).json();
        if (j.ok === false) throw new Error(j.error);
        S.err = ""; show(j.meta);
      } catch (e) { S.err = e.message; paintChecks(); }
    }
    async function post(body) {
      const r = await fetch("/live/publish/edits", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      return r.json();
    }
    async function saveNow() {
      clearTimeout(S.timer); S.timer = 0;
      if (!S.meta) return;
      const ch = diff(values(), S.meta);
      if (!Object.keys(ch).length) return;
      q(".uf-saved").textContent = "Saving…";
      const p = post({ fields: ch }).catch((e) => ({ ok: false, error: e.message }));
      S.saving = p;
      const j = await p;
      if (S.saving === p) S.saving = null;
      if (j.ok === false) { S.err = j.error; q(".uf-saved").textContent = ""; paintChecks(); return; }
      S.err = ""; show(j.meta, true);
      q(".uf-saved").textContent = "✓ Saved";
      setTimeout(() => { if (q(".uf-saved").textContent === "✓ Saved") q(".uf-saved").textContent = ""; }, 2500);
    }
    host.addEventListener("input", (ev) => {
      if (!ev.target.dataset.k) return;
      counts(); q(".uf-saved").textContent = "Editing…";
      clearTimeout(S.timer); S.timer = setTimeout(saveNow, 700);
    });
    host.addEventListener("change", (ev) => { if (ev.target.dataset.k) saveNow(); });
    q(".uf-reset").onclick = async () => {
      if (!confirm("Forget your edits and use the generated title, description, tags and playlist again?")) return;
      const j = await post({ reset: true }).catch((e) => ({ ok: false, error: e.message }));
      if (j.ok === false) { S.err = j.error; paintChecks(); return; }
      S.err = ""; show(j.meta);
    };
    const api = {
      load, saveNow,
      /** Wait for a pending save (the export starts only after your last keystroke is saved). */
      async flush() { if (S.timer) await saveNow(); if (S.saving) await S.saving; },
      errors() { return (S.err ? [S.err] : []).concat(fieldErrors(S.meta && S.meta.checks)); },
      state() { return { loaded: S.loaded, meta: S.meta, values: values(), err: S.err }; },
    };
    return api;
  }

  const api = { make, tagList, tagsLength, fieldErrors, diff, bytes };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  root.KhUploadFields = api;
})(typeof window !== "undefined" ? window : globalThis);
