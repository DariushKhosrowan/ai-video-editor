/* Channel branding — crest intro, lower-third and end screen on finished videos (khordegir/branding.py).

   Export → Channel branding… opens this card: three switches (Crest intro · Lower-third · End screen), their timing,
   the channel name / handle / lower-third text it will use (read from channel.yaml and the video's `branding:` block —
   never typed here, so a channel rename is one line in channel.yaml), and a preview of each card. Export → "Channel
   branding on finished videos" switches all three at once, and Export… → Channel branding sets them per export.
   Everything is off by default and lives in the Studio prefs (brandIntro / brandLower / brandEnd / brandIntroSec /
   brandEndSec / brandLowerAt / brandLowerSec). Persian videos get right-to-left cards in Vazirmatn.

   Browser: window.KhBranding · Node: module.exports (the pure helpers). */
(function (root) {
  "use strict";
  const PARTS = [["brandIntro", "intro", "Crest intro", "the crest grows in, channel name + handle, ~2.5 s before the video"],
                 ["brandLower", "lower", "Lower-third", "name / title card at the bottom while you speak"],
                 ["brandEnd", "end", "End screen", "thank-you, Subscribe and a Next-video frame after the video (5–20 s)"]];
  const DEFAULTS = { brandIntro: false, brandLower: false, brandEnd: false, brandIntroSec: 2.5, brandEndSec: 10, brandLowerAt: 3, brandLowerSec: 6 };
  const anyOn = (p) => PARTS.some(([k]) => !!(p || {})[k]);
  const onParts = (p) => PARTS.filter(([k]) => !!(p || {})[k]).map(([, id]) => id);
  function summary(p, who) {
    const on = onParts(p);
    if (!on.length) return "Off";
    const names = { intro: "crest intro", lower: "lower-third", end: "end screen (" + (+(p.brandEndSec || 10)) + " s)" };
    return on.map((x) => names[x]).join(" + ") + (who && who.name ? " · " + who.name + (who.handle ? " " + who.handle : "") : "") + (who && who.rtl ? " · فارسی" : "");
  }
  const API = { PARTS, DEFAULTS, anyOn, onParts, summary };
  if (typeof module !== "undefined" && module.exports) { module.exports = API; return; }

  const $ = (id) => document.getElementById(id);
  const S = () => root.studio || {};
  const prefs = () => (S().prefs ? S().prefs() : {});
  const save = () => { if (S().savePrefs) S().savePrefs(); };
  let who = null;
  async function identity() {
    try { who = await (await fetch("/live/branding")).json(); } catch (e) { who = null; }
    return who;
  }
  function set(patch) {
    Object.assign(prefs(), patch); save(); show();
    const st = root.KhStatus || null; if (st) st(summary(prefs(), who));
  }
  function numIn(id, d, lo, hi) { const v = parseFloat(($(id) || {}).value); return isFinite(v) ? Math.max(lo, Math.min(hi, v)) : d; }

  // ---- the card (built on first use)
  function dlg() {
    let d = $("dlgBrand"); if (d) return d;
    d = document.createElement("dialog"); d.id = "dlgBrand"; d.className = "wide"; d.dataset.feature = "export.branding_dialog";
    d.innerHTML = `<form method="dialog"><h2>Channel branding</h2>
      <p class="hint" id="brWho">…</p>
      ${PARTS.map(([k, , label, hint]) => `<label class="check"><input type="checkbox" id="br_${k}" data-k="${k}"> <span><b>${label}</b> — ${hint}</span></label>`).join("")}
      <div class="row" style="display:flex;gap:1em;flex-wrap:wrap">
        <label>Intro (s) <input type="number" id="brIntroSec" min="1.5" max="4" step="0.5" style="width:5em"></label>
        <label>Lower-third at (s) <input type="number" id="brLowerAt" min="0" max="600" step="0.5" style="width:5em"></label>
        <label>for (s) <input type="number" id="brLowerSec" min="2" max="20" step="0.5" style="width:5em"></label>
        <label>End screen (s) <input type="number" id="brEndSec" min="5" max="20" step="1" style="width:5em"></label>
      </div>
      <p class="hint">Name and handle come from <code>channel.yaml</code> (name / handle); a video can set its own lower-third in video.yaml — <code>branding: {lower_third: {name: …, title: …}, next: …}</code>. Added at Finish → MP4 as the last step; raw takes stay clean.</p>
      <div id="brPrev" style="display:flex;gap:.6em;flex-wrap:wrap"></div>
      <menu><button type="button" class="btn" id="brPreview">Preview cards</button><button value="close" class="btn strong">Done</button></menu></form>`;
    document.body.appendChild(d);
    PARTS.forEach(([k]) => { $("br_" + k).onchange = () => set({ [k]: $("br_" + k).checked }); });
    $("brIntroSec").onchange = () => set({ brandIntroSec: numIn("brIntroSec", 2.5, 1.5, 4) });
    $("brLowerAt").onchange = () => set({ brandLowerAt: numIn("brLowerAt", 3, 0, 600) });
    $("brLowerSec").onchange = () => set({ brandLowerSec: numIn("brLowerSec", 6, 2, 20) });
    $("brEndSec").onchange = () => set({ brandEndSec: numIn("brEndSec", 10, 5, 20) });
    $("brPreview").onclick = () => {
      const t = Date.now();
      $("brPrev").innerHTML = ["title", "lower", "end"].map((c) => `<img alt="${c}" data-card="${c}" src="/live/branding/preview?card=${c}&t=${t}" style="width:31%;min-width:180px;background:#3a5f86;border-radius:6px">`).join("");
    };
    return d;
  }
  function show() {
    const p = Object.assign({}, DEFAULTS, prefs());
    if ($("dlgBrand")) {
      PARTS.forEach(([k]) => { $("br_" + k).checked = !!p[k]; });
      $("brIntroSec").value = p.brandIntroSec; $("brLowerAt").value = p.brandLowerAt; $("brLowerSec").value = p.brandLowerSec; $("brEndSec").value = p.brandEndSec;
      $("brWho").textContent = who ? `${who.name}${who.handle ? " " + who.handle : ""} · lower-third: ${who.lowerName} — ${who.lowerTitle} · ${who.rtl ? "Persian (right-to-left, Vazirmatn)" : "English"}` : "";
    }
    if ($("mBrand")) $("mBrand").checked = anyOn(p);
    exShow(p);
  }
  // Export… → Channel branding (the section's own switches; studio.js exShow() calls this too)
  function exShow(p) {
    p = Object.assign({}, DEFAULTS, p || prefs());
    if (!$("exSecBrand")) return;
    if ($("exBrand")) $("exBrand").checked = anyOn(p);
    PARTS.forEach(([k]) => { const e = $("ex_" + k); if (e) e.checked = !!p[k]; });
    if ($("exBrandEndSec")) $("exBrandEndSec").value = p.brandEndSec;
    $("exSecBrand").classList.toggle("off", !anyOn(p));
    if ($("exBrandWho")) $("exBrandWho").textContent = who ? `${who.name}${who.handle ? " " + who.handle : ""}${who.rtl ? " · Persian (RTL)" : ""} — from channel.yaml` : "";
  }
  function wire() {
    if ($("mBrand")) $("mBrand").onchange = () => { const on = $("mBrand").checked; set({ brandIntro: on, brandLower: on, brandEnd: on }); };
    if ($("exBrand")) $("exBrand").onchange = () => { const on = $("exBrand").checked; set({ brandIntro: on, brandLower: on, brandEnd: on }); };
    PARTS.forEach(([k]) => { const e = $("ex_" + k); if (e) e.onchange = () => set({ [k]: e.checked }); });
    if ($("exBrandEndSec")) $("exBrandEndSec").onchange = () => set({ brandEndSec: numIn("exBrandEndSec", 10, 5, 20) });
    identity().then(show);
  }
  async function open() { const d = dlg(); await identity(); show(); if (!d.open) d.showModal(); return d; }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", wire); else setTimeout(wire, 0);
  root.KhBranding = Object.assign({}, API, { open, show, exShow, identity, who: () => who });
})(typeof window !== "undefined" ? window : globalThis);
