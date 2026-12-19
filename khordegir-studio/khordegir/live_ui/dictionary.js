/* Khordegir Studio — offline English dictionary on the prompter (data-feature="prompter.dictionary").
   Tap / click a word in the prompter: a small English-only popup — the word, its base form, IPA, 🔊 (the offline Studio
   voice /live/tts, else speechSynthesis), then per part of speech: numbered definitions (📌 pins a favourite, remembered
   per word), 1–2 examples, synonyms and antonyms (tap one to look it up), ★ Save (personal word list). Esc closes.
   Persian is OFF unless Preferences → Prompter → "Show Persian translations" (prefs.dictFa): then the popup also shows
   the Persian meaning, a selected phrase is translated, and View → "Persian translation under the prompter" appears.
   View → My words… lists the saved words (remove, export CSV).
   Server: GET /live/dict?word= · /live/translate?text=&to=fa · /live/words(.csv) · POST /live/words(/remove|/pin).
   Never while recording (the popup is outside #stageBox anyway), and never takes the keyboard: its buttons don't keep
   focus, so → / Space / R … keep driving the prompter. Clicks never change slides: the arrow keys do. */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  const esc = (t) => String(t == null ? "" : t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const WORD = /[A-Za-z0-9\u2019'\-]/;
  // the English word around character `i` of `text` (pure: the node test calls it)
  function wordAt(text, i) {
    text = String(text || "");
    if (i > 0 && i >= text.length) i = text.length - 1;
    if (!WORD.test(text[i] || "")) { if (i > 0 && WORD.test(text[i - 1] || "")) i -= 1; else return null; }
    let a = i, b = i + 1;
    while (a > 0 && WORD.test(text[a - 1])) a -= 1;
    while (b < text.length && WORD.test(text[b])) b += 1;
    const w = text.slice(a, b).replace(/^['\u2019\-]+|['\u2019\-]+$/g, "");
    return /[A-Za-z]/.test(w) ? { word: w, start: a, end: b } : null;
  }
  const api = () => (window.studio && window.studio.api) || {};
  const prefs = () => (window.studio && window.studio.prefs ? window.studio.prefs() : {});
  const recording = () => document.body.classList.contains("recording") || !!(api().recording && api().recording());
  const status = (m, bad) => (api().setStatus ? api().setStatus(m, bad) : null);
  const enabled = () => prefs().dictTap !== false && !recording();
  const showFa = () => !!prefs().dictFa; // Persian is opt-in (Preferences → Prompter → Show Persian translations)
  const cache = new Map();
  function getJSON(url) {
    if (cache.has(url)) return cache.get(url);
    const p = fetch(url, { cache: "no-store" }).then(async (r) => {
      let j = {}; try { j = await r.json(); } catch (_) { j = { ok: false, error: "HTTP " + r.status }; }
      if (!r.ok && j.ok !== false) j.ok = false;
      return j;
    }).catch((e) => ({ ok: false, error: "the Studio server is unreachable (" + e.message + ")" }));
    p.then((j) => { if (!j || j.ok === false) cache.delete(url); });
    if (cache.size > 300) cache.delete(cache.keys().next().value);
    cache.set(url, p);
    return p;
  }
  const lookup = (w) => getJSON("/live/dict?word=" + encodeURIComponent(w));
  const translate = (t) => getJSON("/live/translate?to=fa&text=" + encodeURIComponent(t));

  // ---------------------------------------------------------------- popup
  let pop = null, cur = null;
  function popup() {
    if (pop) return pop;
    pop = document.createElement("div");
    pop.id = "dictPop"; pop.className = "dict-pop"; pop.hidden = true;
    pop.setAttribute("data-feature", "prompter.dictionary"); pop.setAttribute("role", "dialog"); pop.setAttribute("aria-label", "Dictionary");
    document.body.appendChild(pop);
    // buttons never take focus: the prompter's keys (→ Space R …) keep working while the popup is open
    pop.addEventListener("mousedown", (ev) => { if (ev.target.closest("button")) ev.preventDefault(); });
    pop.addEventListener("click", (ev) => {
      ev.stopPropagation();
      const b = ev.target.closest("button"); if (!b) return;
      if (b.dataset.do === "close") close();
      else if (b.dataset.do === "speak") speak(b.dataset.text || "");
      else if (b.dataset.do === "save") save(b);
      else if (b.dataset.do === "look" && cur) showWord(b.dataset.word, cur.rect, "", cur.word);
      else if (b.dataset.do === "back" && cur && cur.back) showWord(cur.back, cur.rect, cur.backContext || "");
      else if (b.dataset.do === "pin") pin(b);
      else if (b.dataset.do === "more") { pop.classList.toggle("more"); b.textContent = pop.classList.contains("more") ? "less" : "more…"; }
    });
    return pop;
  }
  function place(rect) {
    const p = popup(), m = 8, vw = window.innerWidth, vh = window.innerHeight;
    p.style.left = "0px"; p.style.top = "0px"; p.hidden = false;
    const w = p.offsetWidth, h = p.offsetHeight;
    let x = Math.min(Math.max(m, rect.left + rect.width / 2 - w / 2), vw - w - m);
    let y = rect.bottom + m; if (y + h > vh - m) y = Math.max(m, rect.top - h - m);
    p.style.left = x + "px"; p.style.top = y + "px";
  }
  function close() { if (pop) { pop.hidden = true; pop.innerHTML = ""; pop.classList.remove("more"); } cur = null; }
  const head = (word, ipa, extra) => `<div class="dp-head"><b class="dp-word" lang="en">${esc(word)}</b>${ipa ? ` <span class="dp-ipa">${esc(ipa)}</span>` : ""}${extra || ""}
    <span class="dp-btns">${cur && cur.back ? `<button type="button" data-do="back" title="Back to “${esc(cur.back)}”">←</button>` : ""}<button type="button" data-do="speak" data-text="${esc(word)}" title="Pronounce" data-feature="dictionary.speak">🔊</button><button type="button" data-do="close" title="Close (Esc)">✕</button></span></div>`;
  const words = (list, cls) => list.map((w) => `<button type="button" class="dp-w ${cls || ""}" data-do="look" data-word="${esc(w)}" title="Look up “${esc(w)}”">${esc(w)}</button>`).join(" ");
  // groups (per part of speech) from the server; older servers only send flat senses
  function groupsOf(d) {
    if (d.groups && d.groups.length) return d.groups;
    const g = {};
    (d.senses || []).forEach((s) => { const k = s.lemma + "|" + s.pos; (g[k] = g[k] || { pos: s.pos, lemma: s.lemma, senses: [], examples: [], synonyms: [], antonyms: [] }).senses.push(s); });
    return Object.values(g).map((x) => Object.assign(x, { examples: [...new Set(x.senses.flatMap((s) => s.examples || []))].slice(0, 2),
      synonyms: [...new Set(x.senses.flatMap((s) => s.synonyms || []))], antonyms: [...new Set(x.senses.flatMap((s) => s.antonyms || []))] }));
  }
  function renderWord(d, word) {
    const p = popup();
    if (d && d.installing) { // the Studio is still setting the dictionary up in the background (autosetup.py)
      p.innerHTML = head(word, "") + `<div class="dp-wait dp-installing">⏳ ${esc(d.hint || "Installing the offline dictionary…")}</div>`;
      if (window.khordegirSetupPoll) window.khordegirSetupPoll();
      return;
    }
    if (!d || d.ok === false && !(d.senses && d.senses.length)) {
      p.innerHTML = head(word, "") + `<div class="dp-err">${esc((d && (d.hint || d.error)) || "not found")}</div>`;
      return;
    }
    const fa = showFa() ? (d.fa || []).slice(0, 3).map((x) => `<div class="dp-fa" dir="rtl" lang="fa">${x.pos ? `<i lang="en" dir="ltr">${esc(x.pos)}</i> ` : ""}${esc(x.text)}</div>`).join("") : "";
    const pinId = d.pinned && d.pinned.id;
    let pinned = "";
    const groups = groupsOf(d).slice(0, 4).map((g, gi) => {
      const defs = g.senses.slice(0, 4).map((s, i) => {
        const on = pinId && s.id === pinId;
        if (on) pinned = `<div class="dp-pinned" data-feature="dictionary.pinned">📌 <i>${esc(s.pos)}</i> ${esc(s.definition)}</div>`;
        const ex = (s.examples || []).slice(0, 2).map((e) => `<div class="dp-sx">“${esc(e)}”</div>`).join("");
        return `<li class="${i > 1 ? "dp-x" : ""}${on ? " on" : ""}">${esc(s.definition)} <button type="button" class="dp-pin" data-do="pin" data-g="${gi}" data-i="${i}" title="${on ? "Unpin" : "Pin as my favourite definition"}" data-feature="dictionary.pin">${on ? "📌" : "📍"}</button><div class="dp-x">${ex}</div></li>`;
      }).join("");
      const ex = (g.examples || []).slice(0, 2).map((e, i) => `<div class="dp-ex${i ? " dp-x" : ""}">“${esc(e)}”</div>`).join("");
      const syn = (g.synonyms || []).slice(0, 24), ant = (g.antonyms || []).slice(0, 16);
      return `<div class="dp-grp"><div class="dp-pos"><i>${esc(g.pos)}</i>${g.lemma && g.lemma !== d.word ? ` <span class="dp-lemma">${esc(g.lemma)}</span>` : ""}</div>`
        + `<ol class="dp-def">${defs}</ol>${ex}`
        + `<div class="dp-syn"><span class="dp-k">Synonyms</span> ${syn.length ? words(syn.slice(0, 6)) + (syn.length > 6 ? ` <span class="dp-x">${words(syn.slice(6))}</span>` : "") : "—"}</div>`
        + `<div class="dp-ant"><span class="dp-k">Antonyms</span> ${ant.length ? words(ant.slice(0, 4), "ant") + (ant.length > 4 ? ` <span class="dp-x">${words(ant.slice(4), "ant")}</span>` : "") : "—"}</div></div>`;
    }).join("");
    const base = d.lemma && d.lemma !== d.word ? ` <span class="dp-lemma">← ${esc(d.lemma)}</span>` : "";
    p.innerHTML = head(d.word || word, d.ipa, base) + fa + pinned + groups
      + `<div class="dp-foot"><button type="button" data-do="save" title="Save to My words" data-feature="dictionary.save"${d.saved ? " disabled" : ""}>${d.saved ? "★ Saved" : "★ Save"}</button>`
      + `<button type="button" class="dp-more" data-do="more">more…</button></div>`
      + `<div class="dp-src dp-x">${esc((d.sources || []).filter((x) => showFa() || !/Persian|Argos|Wiktionary \(CC/.test(x)).join(" · "))}</div>`;
  }
  // background setup finished an item: forget "not installed" answers; an open "Installing…" popup refreshes itself
  if (window.addEventListener) window.addEventListener("khordegir:setup-ready", (ev) => {
    const got = (ev.detail && ev.detail.items) || [];
    if (got.includes("voice")) ttsOk = null;
    if (got.includes("dictionary")) {
      cache.clear();
      if (cur && cur.kind === "word" && cur.data && cur.data.installing) showWord(cur.word, cur.rect, cur.context, cur.back);
    }
  });
  async function showWord(word, rect, context, back) {
    if (!enabled() || !word) return;
    cur = { kind: "word", word, context, data: null, rect, back: back || "", backContext: back && cur ? cur.context : "" };
    const me = cur;
    popup().innerHTML = head(word, "") + `<div class="dp-wait">…</div>`; place(rect);
    const d = await lookup(word);
    if (cur !== me) return;
    me.data = d; renderWord(d, word); place(rect);
  }
  async function showTranslation(text, rect) {
    if (!enabled() || !showFa()) return;
    text = text.replace(/\(pause\)|⏸ pause/gi, " ").replace(/\s+/g, " ").trim().slice(0, 1500);
    if (!text) return;
    cur = { kind: "sentence", text };
    const me = cur, short = text.length > 90 ? text.slice(0, 87) + "…" : text;
    popup().innerHTML = `<div class="dp-head"><span class="dp-en">${esc(short)}</span><span class="dp-btns"><button type="button" data-do="speak" data-text="${esc(text)}" title="Read it aloud">🔊</button><button type="button" data-do="close" title="Close (Esc)">✕</button></span></div><div class="dp-wait">…</div>`;
    place(rect);
    const d = await translate(text);
    if (cur !== me) return;
    const body = d && d.ok !== false ? `<div class="dp-fa dp-sent" dir="rtl" lang="fa">${esc(d.translation)}</div><div class="dp-src">machine translation · Argos Translate (offline)</div>`
      : `<div class="dp-err">${esc((d && (d.hint || d.error)) || "translation failed")}</div>`;
    popup().querySelector(".dp-wait").outerHTML = body; place(rect);
  }

  // ---------------------------------------------------------------- 🔊 pronunciation
  let ttsOk = null, audio = null;
  async function speak(text) {
    text = String(text || "").trim(); if (!text) return;
    if (recording()) return;
    if (ttsOk === null) ttsOk = fetch("/live/tts/status", { cache: "no-store" }).then((r) => r.json()).then((s) => !!(s && s.engine && (s.engine !== "piper" || s.model_ready))).catch(() => false);
    const rate = Math.max(0.5, Math.min(1.3, +prefs().readRate || 0.9));
    if (await ttsOk) {
      try {
        const r = await fetch(`/live/tts?rate=${rate.toFixed(2)}&text=${encodeURIComponent(text)}`);
        if (!r.ok) throw new Error("HTTP " + r.status);
        const url = URL.createObjectURL(await r.blob());
        if (audio) { try { audio.pause(); } catch (_) {} }
        audio = new Audio(url); audio.onended = () => URL.revokeObjectURL(url);
        await audio.play(); return;
      } catch (_) { /* fall through to the browser's voice */ }
    }
    const synth = window.speechSynthesis;
    if (!synth || typeof SpeechSynthesisUtterance !== "function") { status("No voice to pronounce it — install the offline voice: python3 -m khordegir voices --install", true); return; }
    try {
      synth.cancel();
      const u = new SpeechSynthesisUtterance(text), v = synth.getVoices().filter((x) => /^en/i.test(x.lang)).sort((a, b) => (b.localService ? 1 : 0) - (a.localService ? 1 : 0))[0];
      if (v) { u.voice = v; u.lang = v.lang; } else u.lang = "en-US";
      u.rate = rate; u.onerror = (e) => { if (e.error !== "interrupted" && e.error !== "canceled") status(`The browser's voice failed (${e.error}) — install the offline voice: python3 -m khordegir voices --install`, true); };
      synth.speak(u);
    } catch (e) { status("Could not pronounce it: " + e.message, true); }
  }

  // ---------------------------------------------------------------- ★ My words
  async function save(btn) {
    const c = cur; if (!c || c.kind !== "word") return;
    const d = c.data || {};
    const body = { word: d.word || c.word, lemma: d.lemma || "", fa: showFa() ? (d.fa || []).map((x) => x.text).join(" | ").slice(0, 400) : "",
      definition: (d.pinned && d.pinned.definition) || ((d.senses || [])[0] || {}).definition || "", context: c.context || "" };
    try {
      const r = await (await fetch("/live/words", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })).json();
      if (r.ok === false) throw new Error(r.error);
      btn.textContent = "★ Saved"; btn.disabled = true; d.saved = true;
      status(`★ “${body.word}” saved — View → My words… (${r.words.length})`);
    } catch (e) { status("Could not save the word: " + e.message, true); }
  }
  // 📌 a favourite definition, remembered per word (kept with My words; pinning saves the word)
  async function pin(btn) {
    const c = cur; if (!c || c.kind !== "word" || !c.data) return;
    const d = c.data, s = ((groupsOf(d)[+btn.dataset.g] || {}).senses || [])[+btn.dataset.i]; if (!s) return;
    const off = d.pinned && d.pinned.id === s.id;
    const pinned = off ? null : { id: s.id || "", pos: s.pos, definition: s.definition };
    try {
      const r = await (await fetch("/live/words/pin", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ word: d.word || c.word, pinned, lemma: d.lemma || "", context: c.context || "" }) })).json();
      if (r.ok === false) throw new Error(r.error);
      d.pinned = pinned; if (pinned) d.saved = true;
      if (cur === c) { const open = pop.classList.contains("more"); renderWord(d, c.word); if (open) pop.classList.add("more"); place(c.rect); }
      status(pinned ? `📌 Pinned for “${d.word}” — kept with My words` : `Unpinned “${d.word}”`);
    } catch (e) { status("Could not pin it: " + e.message, true); }
  }
  function wordsDialog() {
    let d = $("dlgWords");
    if (d) return d;
    d = document.createElement("dialog"); d.id = "dlgWords"; d.className = "wide"; d.setAttribute("data-feature", "view.my_words_dialog");
    d.innerHTML = `<form method="dialog"><h2>My words</h2><p class="hint">Words you saved with ★ in the prompter popup (kept in your Khordegir settings folder, for every project).</p>
      <div id="wordsBody"></div><menu><a class="btn" id="wordsCsv" href="/live/words.csv" download="my-words.csv" data-feature="view.my_words_csv">Export CSV</a><button class="primary">Close</button></menu></form>`;
    document.body.appendChild(d);
    d.addEventListener("click", async (ev) => {
      const b = ev.target.closest("button[data-del]"); if (!b) return;
      ev.preventDefault();
      try { const r = await (await fetch("/live/words/remove", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ word: b.dataset.del }) })).json(); fill(r.words || []); } catch (_) {}
    });
    return d;
  }
  function fill(words) {
    const fa = showFa();
    $("wordsBody").innerHTML = words.length ? `<table class="words"><thead><tr><th>Word</th><th>Meaning</th>${fa ? "<th>Persian</th>" : ""}<th></th></tr></thead><tbody>${words.map((w) =>
      `<tr><td><b>${esc(w.word)}</b>${w.lemma && w.lemma !== w.word ? ` <small>(${esc(w.lemma)})</small>` : ""}</td><td>${w.pinned ? "📌 " : ""}${esc(w.definition)}${w.context ? `<br><small>“${esc(w.context)}”</small>` : ""}</td>${fa ? `<td dir="rtl" lang="fa" class="fa">${esc(w.fa)}</td>` : ""}<td><button type="button" data-del="${esc(w.word)}" title="Remove">×</button></td></tr>`).join("")}</tbody></table>`
      : `<p>No words yet — tap a word in the prompter, then ★ Save.</p>`;
  }
  async function openWords() {
    const d = wordsDialog();
    let words = [];
    try { words = (await (await fetch("/live/words", { cache: "no-store" })).json()).words || []; } catch (_) {}
    fill(words);
    if (!d.open) d.showModal();
  }

  // ---------------------------------------------------------------- Persian line under the prompter
  let lineTimer = 0, lineFor = "";
  function beatText() {
    const now = $("now"); if (!now) return "";
    const c = now.cloneNode(true); c.querySelectorAll(".pause").forEach((x) => x.replaceWith(" "));
    return c.textContent.replace(/\s+/g, " ").trim();
  }
  function lineEl() {
    let el = $("faLine");
    if (!el && $("now")) { el = document.createElement("div"); el.id = "faLine"; el.dir = "rtl"; el.lang = "fa"; el.setAttribute("data-feature", "prompter.fa_line"); el.hidden = true; $("now").after(el); }
    return el;
  }
  function updateLine() {
    clearTimeout(lineTimer);
    const el = lineEl(); if (!el) return;
    if (!prefs().dictLine || !showFa()) { el.hidden = true; lineFor = ""; return; }
    lineTimer = setTimeout(async () => {
      const t = beatText();
      if (!t || /^\(no narration/.test(t) || t === "Loading…") { el.hidden = true; return; }
      if (t === lineFor) return;
      lineFor = t; el.hidden = false; el.textContent = "…";
      const d = await translate(t);
      if (lineFor !== t) return;
      el.textContent = d && d.ok !== false ? d.translation : (d && (d.hint || d.error)) || "";
      el.classList.toggle("err", !(d && d.ok !== false));
    }, 250);
  }

  // ---------------------------------------------------------------- wiring
  function caretAt(x, y) {
    if (document.caretPositionFromPoint) { const c = document.caretPositionFromPoint(x, y); return c && { node: c.offsetNode, offset: c.offset }; }
    if (document.caretRangeFromPoint) { const r = document.caretRangeFromPoint(x, y); return r && { node: r.startContainer, offset: r.startOffset }; }
    return null;
  }
  function wordFromPoint(x, y) {
    const c = caretAt(x, y);
    if (!c || !c.node || c.node.nodeType !== 3 || !$("now").contains(c.node)) return null;
    const hit = wordAt(c.node.data, c.offset); if (!hit) return null;
    const r = document.createRange(); r.setStart(c.node, hit.start); r.setEnd(c.node, hit.end);
    const rect = r.getBoundingClientRect();
    // the caret snaps to the nearest text even beside a line: only a click ON the word counts
    if (!(x >= rect.left - 2 && x <= rect.right + 2 && y >= rect.top - 2 && y <= rect.bottom + 2)) return null;
    const sentence = (c.node.parentElement && c.node.parentElement.closest("#now") ? beatText() : "").split(/(?<=[.!?…])\s+/).find((s) => s.includes(hit.word)) || "";
    return { word: hit.word, rect, context: sentence.slice(0, 300) };
  }
  function selectionInPrompter() {
    const s = window.getSelection && window.getSelection();
    if (!s || s.isCollapsed || !s.rangeCount) return null;
    const r = s.getRangeAt(0), text = s.toString().trim();
    if (!text || !$("read").contains(r.commonAncestorContainer)) return null;
    return { text, rect: r.getBoundingClientRect() };
  }
  let lastSel = "", selTimer = 0;
  // A selection is looked up in the dictionary: a word, or a phrase of up to 5 words (thin out, look up, ice cream).
  // A longer selection is translated, only when Persian is switched on in Preferences.
  function openSel(sel) {
    const words = sel.text.replace(/\(pause\)|⏸ pause/gi, " ").match(/[A-Za-z][A-Za-z'\u2019\-]*/g) || [];
    if (words.length && words.length <= 5) showWord(words.join(" "), sel.rect, "");
    else if (showFa()) showTranslation(sel.text, sel.rect);
  }
  function init() {
    const read = $("read"); if (!read) return;
    // capture phase: runs before any other click handler on the prompter
    read.addEventListener("click", (ev) => {
      if (!enabled()) return;
      const sel = selectionInPrompter();
      if (sel) {
        ev.stopPropagation();
        if (sel.text !== lastSel || !pop || pop.hidden) { lastSel = sel.text; openSel(sel); }
        return;
      }
      const hit = wordFromPoint(ev.clientX, ev.clientY);
      if (!hit) { close(); return; } // blank space: nothing (slides move with the arrow keys only)
      ev.stopPropagation();
      if (cur && cur.kind === "word" && cur.word === hit.word && pop && !pop.hidden) { close(); return; }
      showWord(hit.word, hit.rect, hit.context);
    }, true);
    // touch: a long-press selection never fires a click
    document.addEventListener("selectionchange", () => {
      clearTimeout(selTimer);
      selTimer = setTimeout(() => {
        const sel = selectionInPrompter();
        if (!sel) { lastSel = ""; return; }
        if (!enabled()) return;
        if (sel.text === lastSel && pop && !pop.hidden) return; // already showing it
        lastSel = sel.text; openSel(sel);
      }, 700);
    });
    // Esc closes; nothing else is intercepted (studio.js owns every other key)
    window.addEventListener("keydown", (ev) => { if (ev.key === "Escape" && pop && !pop.hidden) close(); });
    document.addEventListener("mousedown", (ev) => { if (pop && !pop.hidden && !pop.contains(ev.target) && !$("read").contains(ev.target)) close(); });
    // a new beat (or Read aloud re-rendering the text): the popup belongs to the old text
    const mo = new MutationObserver(() => { if (cur && cur.kind === "word") close(); updateLine(); });
    mo.observe($("now"), { childList: true, characterData: true, subtree: false });
    // recording starts: hide everything at once (CSS does too)
    new MutationObserver(() => { if (recording()) { close(); if (window.getSelection) window.getSelection().removeAllRanges(); } })
      .observe(document.body, { attributes: true, attributeFilter: ["class"] });
    apply(prefs());
  }
  function apply(p) {
    p = p || prefs();
    document.body.classList.toggle("dict-off", p.dictTap === false);
    document.body.classList.toggle("dict-line", !!p.dictLine && !!p.dictFa);
    document.body.classList.toggle("dict-fa", !!p.dictFa);
    if (p.dictTap === false) close();
    updateLine();
  }
  window.KhordegirDict = { wordAt, apply, openWords, close, showWord, showTranslation, speak, lookup, translate };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
