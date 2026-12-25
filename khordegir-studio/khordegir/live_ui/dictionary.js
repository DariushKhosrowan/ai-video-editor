/* Khordegir Studio — offline English dictionary on the prompter (data-feature="prompter.dictionary").
   Tap / click a word in the prompter: a small English-only popup — the word, its base form, IPA, a frequency band, ▶
   (offline: the Studio voice /live/tts, else an on-device browser voice; never the network) and 🌐 Online sample (a
   real speaker's recording, only when tapped or with Preferences → Pronunciation source = online), pictures of its senses (Wikimedia Commons thumbnails when
   online, OpenMoji icons offline; tap to enlarge, with author + licence), the Simple definitions (Simple English
   Wiktionary, offline) and, as "More detail", WordNet per part of speech: numbered definitions (📌 pins a favourite,
   remembered per word), 1–2 examples, synonyms and antonyms. Every word of a definition / example / synonym is a link:
   tap it to look it up (← walks back). 🔍 search box with offline autocomplete (also in ★ My words). ★ Save. Esc closes.
   Preferences → Prompter: Simple or WordNet first (prefs.dictFirst), pictures (prefs.dictPics), and "Read the word aloud
   when tapped" (prefs.dictSpeak, also in the View menu; off by default; never while recording).
   Persian is OFF unless Preferences → Prompter → "Show Persian translations" (prefs.dictFa): then the popup also shows
   the Persian meaning, a selected phrase is translated, and View → "Persian translation under the prompter" appears.
   View → My words… lists the saved words (remove, export CSV).
   Server: GET /live/dict?word= · /live/dict/suggest?q= · /live/dict/emoji/<hex>.svg · /live/translate?text=&to=fa ·
   /live/words(.csv) · POST /live/words(/remove|/pin).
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
  // every English word of a text as a tappable link (pure: the node test calls it); punctuation stays plain text
  const TOKEN = /[A-Za-z][A-Za-z\u2019'\-]*[A-Za-z]|[A-Za-z]/g;
  function linkify(text) {
    text = String(text == null ? "" : text);
    let out = "", last = 0, m;
    TOKEN.lastIndex = 0;
    while ((m = TOKEN.exec(text))) {
      out += esc(text.slice(last, m.index)) + `<span class="dp-t" data-do="look" data-word="${esc(m[0])}">${esc(m[0])}</span>`;
      last = m.index + m[0].length;
    }
    return out + esc(text.slice(last));
  }
  const short = (t, n) => { const w = String(t || "").split(/\s+/); return w.length > n ? w.slice(0, n).join(" ") + "…" : w.join(" "); };
  const api = () => (window.studio && window.studio.api) || {};
  const prefs = () => (window.studio && window.studio.prefs ? window.studio.prefs() : {});
  const recording = () => document.body.classList.contains("recording") || !!(api().recording && api().recording());
  const status = (m, bad) => (api().setStatus ? api().setStatus(m, bad) : null);
  const enabled = () => prefs().dictTap !== false && !recording();
  const showFa = () => !!prefs().dictFa; // Persian is opt-in (Preferences → Prompter → Show Persian translations)
  const simpleFirst = () => prefs().dictFirst !== "wordnet"; // Preferences → Prompter → "Show first": Simple (default) or WordNet
  const showPics = () => prefs().dictPics !== false;
  const speakOnTap = () => !!prefs().dictSpeak && !recording(); // Read the word aloud when tapped (off by default)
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
  const suggestions = (q) => getJSON("/live/dict/suggest?limit=8&q=" + encodeURIComponent(q));
  const translate = (t) => getJSON("/live/translate?to=fa&text=" + encodeURIComponent(t));

  // ---------------------------------------------------------------- popup
  let pop = null, cur = null;
  const body = () => popup().querySelector(".dp-body");
  function popup() {
    if (pop) return pop;
    pop = document.createElement("div");
    pop.id = "dictPop"; pop.className = "dict-pop"; pop.hidden = true;
    pop.setAttribute("data-feature", "prompter.dictionary"); pop.setAttribute("role", "dialog"); pop.setAttribute("aria-label", "Dictionary");
    pop.innerHTML = `<div class="dp-body"></div><div class="dp-zoom" hidden></div>${searchBox("dp-search-pop")}`;
    document.body.appendChild(pop);
    // buttons / word links never take focus: the prompter's keys (→ Space R …) keep working while the popup is open.
    // Only the 🔍 box takes the keyboard, while you type in it (Enter looks up and hands the keys back).
    pop.addEventListener("mousedown", (ev) => { if (ev.target.closest("button, a, [data-do], img")) ev.preventDefault(); });
    pop.addEventListener("click", (ev) => {
      ev.stopPropagation();
      const b = ev.target.closest("[data-do]"); if (!b) return;
      const act = b.dataset.do;
      if (act === "close") close();
      else if (act === "speak") speak(b.dataset.text || ""); // ▶: Preferences → Pronunciation source (offline by default)
      else if (act === "speak-online") speak(b.dataset.text || "", { source: "online" });
      else if (act === "speak-variant") speak(b.dataset.text || "", { source: "online", variant: b.dataset.variant || "" }); // one of several recordings (record: noun / verb)
      else if (act === "save") save(b);
      else if (act === "look" && b.dataset.word) { hideSugg(pop); tapWord(b.dataset.word); }
      else if (act === "back" && cur && cur.hist && cur.hist.length) back();
      else if (act === "pin") pin(b);
      else if (act === "zoom") zoom(+b.dataset.pic);
      else if (act === "unzoom") unzoom();
      else if (act === "more") { pop.classList.toggle("more"); b.textContent = pop.classList.contains("more") ? "less" : "more…"; if (pop.classList.contains("more")) loadPictures(); }
      else if (act === "detail") { pop.classList.toggle("detail"); }
    });
    wireSearch(pop, () => (cur && cur.rect) || pop.getBoundingClientRect());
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
  function close() {
    if (pop) { pop.hidden = true; body().innerHTML = ""; pop.classList.remove("more", "detail"); unzoom(); hideSugg(pop); const q = pop.querySelector(".dp-q"); if (q) { q.value = ""; q.blur(); } }
    cur = null;
  }
  // a word tapped inside the popup (definition, example, synonym, suggestion): look it up here, ← comes back
  function tapWord(word) {
    if (!cur) return;
    showWord(word, cur.rect, "", { from: cur, tap: true });
  }
  function back() {
    const h = cur.hist.slice(), prev = h.pop();
    showWord(prev.word, cur.rect, prev.context || "", { hist: h });
  }
  const head = (word, ipa, extra) => `<div class="dp-head"><b class="dp-word" lang="en">${esc(word)}</b>${ipa ? ` <span class="dp-ipa">${esc(ipa)}</span>` : ""}${extra || ""}
    <span class="dp-btns">${cur && cur.hist && cur.hist.length ? `<button type="button" data-do="back" title="Back to “${esc(cur.hist[cur.hist.length - 1].word)}”">←</button>` : ""}<button type="button" data-do="speak" data-text="${esc(word)}" title="${esc(playTitle())}" aria-label="Pronounce" data-feature="dictionary.speak">▶</button>${onlineButton(word, 'data-do="speak-online"', "dp-online")}<button type="button" data-do="close" title="Close (Esc)">✕</button></span></div>`;
  const words = (list, cls) => list.map((w) => `<button type="button" class="dp-w ${cls || ""}" data-do="look" data-word="${esc(w)}" title="Look up “${esc(w)}”">${esc(w)}</button>`).join(" ");
  // groups (per part of speech) from the server; older servers only send flat senses
  function groupsOf(d) {
    if (d.groups && d.groups.length) return d.groups;
    const g = {};
    (d.senses || []).forEach((s) => { const k = s.lemma + "|" + s.pos; (g[k] = g[k] || { pos: s.pos, lemma: s.lemma, senses: [], examples: [], synonyms: [], antonyms: [] }).senses.push(s); });
    return Object.values(g).map((x) => Object.assign(x, { examples: [...new Set(x.senses.flatMap((s) => s.examples || []))].slice(0, 2),
      synonyms: [...new Set(x.senses.flatMap((s) => s.synonyms || []))], antonyms: [...new Set(x.senses.flatMap((s) => s.antonyms || []))] }));
  }

  // ---------------------------------------------------------------- pictures
  // The index is offline; images are Wikimedia Commons thumbnails (network). Offline / a failed image: the sense's
  // OpenMoji icon (served by the Studio, offline) or nothing.
  const online = () => typeof navigator === "undefined" || navigator.onLine !== false;
  // Wikimedia pictures go through the Studio's picture cache: downloaded once, then from the disk (no data, offline too)
  const cached = (u) => (/^https:\/\/(commons|upload)\.wikimedia\.org\//.test(u || "") ? "/live/dict/img?u=" + encodeURIComponent(u) : u);
  function picHtml(x, i, cls) {
    const pic = x.picture || (x.pictures || [])[0], emo = x.emoji;
    const cap = `${x.pos ? x.pos + " · " : ""}${short(x.definition, 9)}`;
    const credit = pic ? `${pic.artist || "Unknown author"} · ${pic.licence} · Wikimedia Commons` : emo ? emo.credit : "";
    const fallback = emo ? ` data-emoji="${esc(emo.url)}"` : "";
    const src = pic ? cached(pic.thumb) : emo ? emo.url : "";
    if (!src) return "";
    return `<button type="button" class="${cls}" data-do="zoom" data-pic="${i}" title="${esc(cap)} — ${esc(credit)} (tap to enlarge)" data-feature="dictionary.picture">`
      + `<img src="${esc(src)}" alt="${esc(cap)}" loading="lazy" decoding="async" referrerpolicy="no-referrer"${fallback}${pic && src === cached(pic.thumb) ? "" : ' class="emo"'}>`
      + (cls === "dp-gthumb" ? `<span class="dp-gcap">${esc(short(x.definition, 4))}</span>` : "") + `</button>`;
  }
  function fixImages(root) { // a thumbnail that cannot load (offline, blocked): its icon, else hide it
    root.querySelectorAll("img").forEach((im) => {
      im.addEventListener("error", () => {
        if (im.dataset.emoji && im.src.indexOf(im.dataset.emoji) < 0) { im.src = im.dataset.emoji; im.classList.add("emo"); }
        else { const b = im.closest("button"); if (b) b.hidden = true; const g = im.closest(".dp-gal"); if (g && !g.querySelector("button:not([hidden])")) g.hidden = true; }
      }, { once: false });
    });
  }
  function zoom(i) {
    const x = cur && cur.pics && cur.pics[i]; if (!x) return;
    const pic = x.picture || (x.pictures || [])[0], emo = x.emoji, z = pop.querySelector(".dp-zoom");
    const big = pic ? cached(pic.full) : emo ? emo.url : "";
    const credit = pic ? `Picture: ${esc(pic.artist || "Unknown author")} · <a href="${esc(pic.licence_url || pic.page)}" target="_blank" rel="noopener">${esc(pic.licence)}</a> · <a href="${esc(pic.page)}" target="_blank" rel="noopener">Wikimedia Commons</a>`
      : emo ? `Icon: <a href="https://openmoji.org" target="_blank" rel="noopener">OpenMoji</a> · CC BY-SA 4.0` : "";
    z.innerHTML = `<div class="dp-zhead"><span class="dp-k">${esc(x.lemma || "")} · ${esc(x.pos || "")}</span><button type="button" data-do="unzoom" title="Back to the entry">✕</button></div>`
      + `<img src="${esc(big)}" alt="${esc(x.definition || "")}" referrerpolicy="no-referrer"${emo ? ` data-emoji="${esc(emo.url)}"` : ""}>`
      + `<div class="dp-zcap">${linkify(x.definition || "")}</div><div class="dp-credit" data-feature="dictionary.picture_credit">${credit}</div>`;
    z.hidden = false; pop.classList.add("zoomed"); fixImages(z);
  }
  function unzoom() { if (!pop) return; const z = pop.querySelector(".dp-zoom"); if (z) { z.hidden = true; z.innerHTML = ""; } pop.classList.remove("zoomed"); }

  // ---------------------------------------------------------------- the entry
  function simpleHtml(d, compact) {
    const pinId = d.pinned && d.pinned.id;
    return (d.simple || []).slice(0, 4).map((g, gi) => {
      const defs = g.senses.slice(0, 4).map((s, i) => {
        const on = pinId && s.id === pinId;
        const ex = (s.examples || []).slice(0, 2).map((e, k) => `<div class="dp-sx${i || k ? " dp-x" : ""}">“${linkify(e)}”</div>`).join("");
        const lab = (s.labels || []).length ? `<i class="dp-lab">${esc(s.labels.join(", "))}</i> ` : "";
        return `<li class="${i > (compact ? 0 : 1) ? "dp-x" : ""}${on ? " on" : ""}">${lab}${linkify(s.definition)} <button type="button" class="dp-pin" data-do="pin" data-k="simple" data-g="${gi}" data-i="${i}" title="${on ? "Unpin" : "Pin as my favourite definition"}" data-feature="dictionary.pin">${on ? "📌" : "📍"}</button>${ex}</li>`;
      }).join("");
      const src = g.source === "wikt" ? `<span class="dp-tag" title="${esc(g.source_name || "")}">Wiktionary</span>` : `<span class="dp-tag simple" title="${esc(g.source_name || "")}">Simple</span>`;
      return `<div class="dp-sgrp" data-feature="dictionary.simple"><div class="dp-pos"><i>${esc(g.pos)}</i>${g.lemma && g.lemma !== d.word ? ` <span class="dp-lemma">${esc(g.word || g.lemma)}</span>` : ""} ${src}</div><ol class="dp-def">${defs}</ol></div>`;
    }).join("");
  }
  function wordnetHtml(d, compact) {
    const pinId = d.pinned && d.pinned.id, pics = cur ? cur.pics : [];
    return groupsOf(d).slice(0, 4).map((g, gi) => {
      const defs = g.senses.slice(0, 4).map((s, i) => {
        const on = pinId && s.id === pinId;
        const ex = (s.examples || []).slice(0, 2).map((e) => `<div class="dp-sx">“${linkify(e)}”</div>`).join("");
        const thumb = ""; // pictures: one gallery at the bottom, under more… (loaded only when it is opened)
        return `<li class="${i > (compact ? 0 : 1) ? "dp-x" : ""}${on ? " on" : ""}">${thumb}${linkify(s.definition)} <button type="button" class="dp-pin" data-do="pin" data-g="${gi}" data-i="${i}" title="${on ? "Unpin" : "Pin as my favourite definition"}" data-feature="dictionary.pin">${on ? "📌" : "📍"}</button><div class="dp-x">${ex}</div></li>`;
      }).join("");
      const ex = (g.examples || []).slice(0, 2).map((e, i) => `<div class="dp-ex${i || compact ? " dp-x" : ""}">“${linkify(e)}”</div>`).join("");
      const syn = (g.synonyms || []).slice(0, 24), ant = (g.antonyms || []).slice(0, 16);
      return `<div class="dp-grp"><div class="dp-pos"><i>${esc(g.pos)}</i>${g.lemma && g.lemma !== d.word ? ` <span class="dp-lemma">${esc(g.lemma)}</span>` : ""}</div>`
        + `<ol class="dp-def">${defs}</ol>${ex}`
        + `<div class="dp-syn"><span class="dp-k">Synonyms</span> ${syn.length ? words(syn.slice(0, 6)) + (syn.length > 6 ? ` <span class="dp-x">${words(syn.slice(6))}</span>` : "") : "—"}</div>`
        + `<div class="dp-ant"><span class="dp-k">Antonyms</span> ${ant.length ? words(ant.slice(0, 4), "ant") + (ant.length > 4 ? ` <span class="dp-x">${words(ant.slice(4), "ant")}</span>` : "") : "—"}</div></div>`;
    }).join("");
  }
  function pinnedSense(d) {
    const id = d.pinned && d.pinned.id; if (!id) return null;
    for (const g of d.simple || []) for (const s of g.senses) if (s.id === id) return s;
    for (const g of groupsOf(d)) for (const s of g.senses) if (s.id === id) return s;
    return d.pinned.definition ? d.pinned : null;
  }
  function renderWord(d, word) {
    const p = popup(), b = body();
    unzoom();
    if (d && d.installing) { // the Studio is still setting the dictionary up in the background (autosetup.py)
      b.innerHTML = head(word, "") + `<div class="dp-wait dp-installing">⏳ ${esc(d.hint || "Installing the offline dictionary…")}</div>`;
      if (window.khordegirSetupPoll) window.khordegirSetupPoll();
      return;
    }
    if (!d || d.ok === false && !(d.senses && d.senses.length) && !(d.simple && d.simple.length)) {
      b.innerHTML = head(word, "") + `<div class="dp-err">${esc((d && (d.hint || d.error)) || "not found")}</div>`;
      return;
    }
    if (cur) cur.pics = [];
    const fa = showFa() ? (d.fa || []).slice(0, 3).map((x) => `<div class="dp-fa" dir="rtl" lang="fa">${x.pos ? `<i lang="en" dir="ltr">${esc(x.pos)}</i> ` : ""}${esc(x.text)}</div>`).join("") : "";
    const ps = pinnedSense(d);
    const pinned = ps ? `<div class="dp-pinned" data-feature="dictionary.pinned">📌 <i>${esc(ps.pos)}</i> ${linkify(ps.definition)}</div>` : "";
    const hasSimple = !!(d.simple && d.simple.length), hasWn = groupsOf(d).length > 0;
    // pictures of the senses (captioned with the sense, so each picture says which meaning it shows)
    // At the bottom, under more…: nothing is downloaded until more… is opened (then once, from the picture cache).
    const gallery = showPics() && d.pictures && d.pictures.length
      ? `<div class="dp-sec dp-x dp-pics-sec"><span class="dp-k">Pictures</span></div><div class="dp-gal dp-x" data-feature="dictionary.pictures" data-lazy="1"></div>` : "";
    const sFirst = simpleFirst() || !hasWn;
    const simple = hasSimple ? simpleHtml(d, !sFirst) : "";
    const wnet = hasWn ? wordnetHtml(d, hasSimple && sFirst) : "";
    const lvl = d.level && d.level.band ? ` <span class="dp-level" title="How often it is used (wordfreq Zipf ${esc(d.level.zipf)})" data-feature="dictionary.level">${esc(d.level.band)}</span>` : "";
    const base = d.lemma && d.lemma !== d.word ? ` <span class="dp-lemma">← ${esc(d.lemma)}</span>` : "";
    let main;
    if (hasSimple && hasWn) {
      const second = (label) => `<div class="dp-sec"><span class="dp-k">${label}</span></div>`;
      main = sFirst ? simple + second("More detail · WordNet") + wnet : wnet + second("Simple definitions") + simple;
    } else main = simple + wnet;
    b.innerHTML = head(d.word || word, d.ipa, base + lvl) + fa + pinned + main + gallery
      + `<div class="dp-foot"><button type="button" data-do="save" class="${d.saved ? "on" : ""}" aria-pressed="${d.saved ? "true" : "false"}" title="${d.saved ? "Saved — tap to remove it from My words" : "Save to My words"}" data-feature="dictionary.save">${d.saved ? "★ Saved" : "☆ Save"}</button>`
      + `<button type="button" class="dp-more" data-do="more">${p.classList.contains("more") ? "less" : "more…"}</button></div>`
      + `<div class="dp-src dp-x">${esc((d.sources || []).filter((x) => showFa() || !/Persian|Argos|koreader/.test(x)).join(" · "))}</div>`;
    fixImages(b);
    if (p.classList.contains("more")) loadPictures();
  }
  function loadPictures() { // fill the bottom gallery the first time more… shows it
    const g = pop && pop.querySelector(".dp-gal[data-lazy]"), d = cur && cur.data;
    if (!g || !d || !cur) return;
    g.removeAttribute("data-lazy");
    cur.pics = [];
    const items = (d.pictures || []).slice(0, 6).map((x) => { cur.pics.push(x); return picHtml(x, cur.pics.length - 1, "dp-gthumb"); }).filter(Boolean);
    if (!items.length) { g.hidden = true; const s = pop.querySelector(".dp-pics-sec"); if (s) s.hidden = true; return; }
    g.innerHTML = items.join(""); fixImages(g);
  }
  // background setup finished an item: forget "not installed" answers; an open "Installing…" popup refreshes itself
  if (window.addEventListener) window.addEventListener("khordegir:setup-ready", (ev) => {
    const got = (ev.detail && ev.detail.items) || [];
    if (got.includes("voice")) ttsOk = null;
    if (got.includes("dictionary")) {
      cache.clear();
      if (cur && cur.kind === "word" && cur.data && cur.data.installing) showWord(cur.word, cur.rect, cur.context, { hist: cur.hist });
    }
  });
  // opts: {from: the entry it was tapped in (← goes back to it) | hist: history to keep, tap: a tap (read aloud if on), force}
  async function showWord(word, rect, context, opts) {
    if (typeof opts === "string") opts = opts ? { hist: [{ word: opts, context: "" }] } : {}; // old signature: (…, backWord)
    opts = opts || {};
    if (!word || recording() || (!enabled() && !opts.force)) return;
    const hist = opts.from ? (opts.from.hist || []).concat([{ word: opts.from.word, context: opts.from.context || "" }]).slice(-30) : (opts.hist || []);
    if (opts.tap && speakOnTap()) speak(word); // inside the tap's own event: the browser lets it play
    cur = { kind: "word", word, context, data: null, rect, hist, pics: [] };
    const me = cur;
    if (pop) pop.classList.remove("more", "detail");
    body().innerHTML = head(word, "") + `<div class="dp-wait">…</div>`; place(rect);
    popup().scrollTop = 0;
    const d = await lookup(word);
    if (cur !== me) return;
    me.data = d; renderWord(d, word); place(rect);
  }

  // ---------------------------------------------------------------- 🔍 search (offline autocomplete)
  function searchBox(id) {
    return `<div class="dp-search" data-feature="dictionary.search"><input type="search" class="dp-q" id="${id}" placeholder="🔍 Look up any word…" autocomplete="off" autocapitalize="off" spellcheck="false" aria-label="Look up a word" enterkeyhint="search"><div class="dp-sugg" role="listbox" hidden></div></div>`;
  }
  function hideSugg(root) { const s = root && root.querySelector(".dp-sugg"); if (s) { s.hidden = true; s.innerHTML = ""; } }
  // root: the popup or the My words dialog; at(): where the popup opens for a looked-up word
  function wireSearch(root, at, onLook) {
    const q = root.querySelector(".dp-q"), box = root.querySelector(".dp-sugg");
    if (!q || q.dataset.wired) return; q.dataset.wired = "1";
    let t = 0, sel = -1, seq = 0;
    const go = (w) => {
      w = String(w || "").trim(); if (!w) return;
      hideSugg(root); q.value = ""; q.blur(); // hand the keyboard back to the prompter
      if (onLook) onLook(w); else showWord(w, at(), "", cur ? { from: cur, tap: true, force: true } : { tap: true, force: true });
    };
    q.addEventListener("input", () => {
      clearTimeout(t); sel = -1;
      const v = q.value.trim();
      if (!v) { hideSugg(root); return; }
      t = setTimeout(async () => {
        const me = ++seq, r = await suggestions(v);
        if (me !== seq || q.value.trim() !== v) return;
        const list = (r && r.words) || [];
        box.innerHTML = list.map((w) => `<button type="button" role="option" data-do="look" data-word="${esc(w)}" class="dp-sopt">${esc(w)}</button>`).join("");
        box.hidden = !list.length;
      }, 120);
    });
    q.addEventListener("keydown", (ev) => {
      const opts = [...box.querySelectorAll("button")];
      if (ev.key === "Enter") { ev.preventDefault(); ev.stopPropagation(); go(sel >= 0 && opts[sel] ? opts[sel].dataset.word : q.value); }
      else if (ev.key === "ArrowDown" || ev.key === "ArrowUp") {
        ev.preventDefault(); ev.stopPropagation(); if (!opts.length) return;
        sel = (sel + (ev.key === "ArrowDown" ? 1 : -1) + opts.length) % opts.length;
        opts.forEach((o, i) => o.classList.toggle("on", i === sel));
      } else if (ev.key === "Escape") { ev.preventDefault(); ev.stopPropagation(); if (q.value) { q.value = ""; hideSugg(root); } else q.blur(); }
      else ev.stopPropagation(); // typing: no prompter shortcut sees these keys
    });
    if (onLook) box.addEventListener("click", (ev) => { const b = ev.target.closest("[data-word]"); if (b) { ev.preventDefault(); ev.stopPropagation(); go(b.dataset.word); } });
    box.addEventListener("mousedown", (ev) => ev.preventDefault());
  }
  async function showTranslation(text, rect) {
    if (!enabled() || !showFa()) return;
    text = text.replace(/\(pause\)|⏸ pause/gi, " ").replace(/\s+/g, " ").trim().slice(0, 1500);
    if (!text) return;
    cur = { kind: "sentence", text };
    const me = cur, short = text.length > 90 ? text.slice(0, 87) + "…" : text;
    popup(); body().innerHTML = `<div class="dp-head"><span class="dp-en">${esc(short)}</span><span class="dp-btns"><button type="button" data-do="speak" data-text="${esc(text)}" title="Read it aloud — offline voice">🔊</button><button type="button" data-do="close" title="Close (Esc)">✕</button></span></div><div class="dp-wait">…</div>`;
    place(rect);
    const d = await translate(text);
    if (cur !== me) return;
    const html = d && d.ok !== false ? `<div class="dp-fa dp-sent" dir="rtl" lang="fa">${esc(d.translation)}</div><div class="dp-src">machine translation · Argos Translate (offline)</div>`
      : `<div class="dp-err">${esc((d && (d.hint || d.error)) || "translation failed")}</div>`;
    popup().querySelector(".dp-wait").outerHTML = html; place(rect);
  }

  // ---------------------------------------------------------------- ▶ pronunciation: offline by default, 🌐 online sample on request
  // ▶ (the default) is OFFLINE and never waits on the network: the Studio's own voice (/live/tts — Piper / espeak-ng on
  // this computer), else one of the browser's ON-DEVICE voices (never an online Google / Microsoft voice). A real
  // speaker's recording (Wiktionary / Commons, /live/dict/say) plays only when asked: the 🌐 Online sample button, or
  // Preferences → Prompter → Dictionary → Pronunciation source = "Online sample when available" (prefs.dictPronSource).
  // Downloaded once (server disk cache + this page's memory); a slow / failed network is said quietly in the status bar
  // and the offline ▶ keeps working.
  let ttsOk = null, audio = null;
  const isWord = (t) => /^[A-Za-z][A-Za-z'\-]*$/.test(String(t || ""));
  const pronSource = () => (prefs().dictPronSource === "online" ? "online" : "offline"); // default: offline
  const playTitle = () => (pronSource() === "online" ? "Pronounce — the online sample when there is one (Preferences → Prompter → Pronunciation source), else the offline voice" : "Pronounce — offline voice (no internet needed)");
  const samples = new Map(); // word|variant → {url, variant, count} of an online sample (fetched once)
  const noSample = new Set(); // words no free source has a recording of (this session)
  const ONLINE_WAIT = { button: 20000, pref: 6000 }; // ms: the explicit button waits longer than the setting
  // Preferences → Prompter → Dictionary → Accent of online samples: US (default) / UK / any — the preferred one first
  const pronAccent = () => (["us", "uk", "any"].indexOf(prefs().dictPronAccent) >= 0 ? prefs().dictPronAccent : "us");
  // every Studio sound goes to the chosen output (sound-output.js: Preferences → Sound output device; the
  // dictionary's own "Pronunciation output" can override it); without that module: the system default
  function play(url, keep) {
    if (audio) { try { audio.pause(); } catch (_) {} }
    const S = window.KhordegirSound;
    if (S && S.playUrl) { const h = S.playUrl(url, "pron"); audio = h.audio || null; if (audio && !keep) audio.onended = () => URL.revokeObjectURL(url); return h.done; }
    audio = new Audio(url); if (!keep) audio.onended = () => URL.revokeObjectURL(url);
    return audio.play();
  }
  // the 🌐 button for a word (Word Play / Word Levels / the popup use it); attrs: the button's action attribute(s)
  function onlineButton(word, attrs, cls) {
    if (!isWord(word)) return "";
    return `<button type="button" class="say-online ${cls || ""}" ${attrs} data-text="${esc(word)}" title="Online sample — a real speaker's recording (Wiktionary / Commons, Lingua Libre, Free Dictionary API); needs the internet once, then it is kept. ▶ is the offline voice" aria-label="Online sample" data-feature="dictionary.online_sample">🌐</button>`;
  }
  // several recordings of one word (record: noun · US, verb · US): small 🌐 buttons under the popup's head
  async function showVariants(word, current) {
    const pop = document.getElementById("dictPop"); if (!pop || pop.hidden || !cur || String(cur.word || "").toLowerCase() !== word.toLowerCase()) return;
    let j = null;
    try { j = await (await fetch(`/live/dict/say/variants?cached=1&accent=${pronAccent()}&word=${encodeURIComponent(word)}`)).json(); } catch (_) { return; }
    const vs = (j && j.variants) || []; if (vs.length < 2) return;
    let box = pop.querySelector(".dp-variants");
    if (!box) { box = document.createElement("div"); box.className = "dp-variants"; const h = pop.querySelector(".dp-head"); if (!h) return; h.insertAdjacentElement("afterend", box); }
    box.innerHTML = `<span class="dp-variants-h">${vs.length} recordings:</span> ` + vs.map((v) => `<button type="button" class="${v.id === current ? "say-online dp-variant on" : "say-online dp-variant"}" data-do="speak-variant" data-text="${esc(word)}" data-variant="${esc(v.id)}" title="${esc((v.label || "recording") + " — " + (v.source_name || v.source || ""))}">🌐 ${esc(v.label || v.source || "recording")}</button>`).join(" ");
  }
  // → "played" | "none" (no recording) | "offline" (network failed / too slow) | "ratelimited" (servers busy) | "busy" (recording)
  async function playSample(word, waitMs, variant) {
    const w = word.toLowerCase(), k = w + "|" + (variant || "") + "|" + pronAccent();
    if (samples.has(k)) { const c = samples.get(k); await play(c.url, true); lastSample = c; return "played"; }
    if (noSample.has(w)) return "none";
    const ctl = typeof AbortController === "function" ? new AbortController() : null;
    const timer = ctl ? setTimeout(() => ctl.abort(), waitMs) : 0;
    try {
      const r = await fetch(`/live/dict/say?word=${encodeURIComponent(word)}&accent=${pronAccent()}${variant ? "&variant=" + encodeURIComponent(variant) : ""}&timeout=${Math.max(1, Math.round(waitMs / 2000))}`, ctl ? { signal: ctl.signal } : {});
      if (!r.ok) {
        let j = {}; try { j = await r.json(); } catch (_) {}
        if (j.reason === "none" || j.reason === "invalid") { noSample.add(w); return "none"; }
        return j.reason === "busy" ? "ratelimited" : "offline"; // a rate limit is never reported as "offline"
      }
      const h = (n) => (r.headers && r.headers.get ? r.headers.get(n) || "" : "");
      let label = ""; try { label = decodeURIComponent(h("X-Khordegir-Label")); } catch (_) {}
      const c = { url: URL.createObjectURL(await r.blob()), variant: h("X-Khordegir-Variant"), count: +h("X-Khordegir-Variants") || 0, label };
      samples.set(k, c); if (samples.size > 200) samples.delete(samples.keys().next().value);
      lastSample = c;
      if (recording()) return "busy";
      await play(c.url, true); return "played";
    } catch (_) { return "offline"; } finally { clearTimeout(timer); }
  }
  let lastSample = null;
  // the offline voice: never the network
  async function speakOffline(text) {
    if (ttsOk === null) ttsOk = fetch("/live/tts/status", { cache: "no-store" }).then((r) => r.json()).then((s) => !!(s && s.engine && (s.engine !== "piper" || s.model_ready))).catch(() => false);
    const rate = Math.max(0.5, Math.min(1.3, +prefs().readRate || 0.9));
    if (await ttsOk) {
      try {
        const r = await fetch(`/live/tts?rate=${rate.toFixed(2)}&text=${encodeURIComponent(text)}`);
        if (!r.ok) throw new Error("HTTP " + r.status);
        if (recording()) return;
        await play(URL.createObjectURL(await r.blob())); return;
      } catch (_) { /* the browser's on-device voice below */ }
    }
    const synth = window.speechSynthesis;
    // on-device voices only: an online one (Google, Microsoft "Online (Natural)") would need the network
    const v = synth && typeof SpeechSynthesisUtterance === "function" ? synth.getVoices().filter((x) => /^en/i.test(x.lang) && x.localService)[0] : null;
    if (!v) { status("No offline voice to pronounce it — install it: python3 -m khordegir voices --install", true); return; }
    try {
      synth.cancel();
      const u = new SpeechSynthesisUtterance(text);
      u.voice = v; u.lang = v.lang; u.rate = rate;
      u.onerror = (e) => { if (e.error !== "interrupted" && e.error !== "canceled") status(`The browser's voice failed (${e.error}) — install the offline voice: python3 -m khordegir voices --install`, true); };
      synth.speak(u);
    } catch (e) { status("Could not pronounce it: " + e.message, true); }
  }
  // opts.source: "offline" (▶) | "online" (🌐, explicit) | omitted = the preference (offline unless the user chose online)
  async function speak(text, opts) {
    text = String(text || "").trim(); if (!text) return;
    if (recording()) return;
    opts = opts || {};
    const explicit = opts.source === "online", wantOnline = isWord(text) && (explicit || (!opts.source && pronSource() === "online"));
    try { window.dispatchEvent(new CustomEvent("khordegir:dict-speak", { detail: { text, source: wantOnline ? "online" : "offline", explicit } })); } catch (_) {} // tests / other panels can listen
    if (explicit && !isWord(text)) { status("An online sample is only for a single English word — ▶ reads it with the offline voice"); return; }
    if (!wantOnline) return speakOffline(text);
    if (explicit && !samples.has(text.toLowerCase() + "|" + (opts.variant || "") + "|" + pronAccent())) status(`🌐 Getting the online sample of “${text}”…`);
    const got = await playSample(text, explicit ? ONLINE_WAIT.button : ONLINE_WAIT.pref, opts.variant || "");
    try { window.dispatchEvent(new CustomEvent("khordegir:dict-sample", { detail: { text, result: got, variant: lastSample && got === "played" ? lastSample.variant : "" } })); } catch (_) {}
    if (got === "played") {
      const c = lastSample || {};
      if (explicit) status(`🌐 Online sample of “${text}”${c.label ? " (" + c.label + ")" : ""}${c.count > 1 ? ` — ${c.count} recordings, tap one under the word` : ""}`);
      if (c.count > 1) showVariants(text, c.variant).catch(() => {});
      return;
    }
    if (got === "busy") return;
    const why = got === "none" ? `No online sample for “${text}”`
      : got === "ratelimited" ? "🌐 The pronunciation servers are busy right now — try again in a moment"
      : "The online sample could not be loaded (offline or slow network)";
    if (explicit) { status(`${why} — ▶ plays the offline voice`); return; } // quietly; the offline ▶ stays available
    status(`${why} — offline voice instead`);
    return speakOffline(text); // the setting asked for "online when available": fall back to the offline voice
  }

  // ---------------------------------------------------------------- ★ My words
  async function save(btn) {
    const c = cur; if (!c || c.kind !== "word") return;
    const d = c.data || {};
    if (d.saved) { // ★ Saved again: unsave (remove from My words)
      const w = d.word || c.word;
      try {
        btn.disabled = true;
        const r = await (await fetch("/live/words/remove", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ word: w }) })).json();
        if (r.ok === false) throw new Error(r.error);
        d.saved = false; btn.textContent = "☆ Save"; btn.classList.remove("on"); btn.setAttribute("aria-pressed", "false"); btn.title = "Save to My words";
        status(`“${w}” removed from My words (${(r.words || []).length})`);
      } catch (e) { status("Could not remove the word: " + e.message, true); }
      btn.disabled = false;
      return;
    }
    const body = { word: d.word || c.word, lemma: d.lemma || "", fa: showFa() ? (d.fa || []).map((x) => x.text).join(" | ").slice(0, 400) : "",
      definition: (d.pinned && d.pinned.definition) || firstDefinition(d), context: c.context || "" };
    try {
      const r = await (await fetch("/live/words", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) })).json();
      if (r.ok === false) throw new Error(r.error);
      btn.textContent = "★ Saved"; btn.classList.add("on"); btn.setAttribute("aria-pressed", "true"); btn.title = "Saved — tap to remove it from My words"; d.saved = true;
      status(`★ “${body.word}” saved — View → My words… (${r.words.length})`);
    } catch (e) { status("Could not save the word: " + e.message, true); }
  }
  // the definition the popup shows first (Simple or WordNet, per Preferences)
  function firstDefinition(d) {
    const s = (((d.simple || [])[0] || {}).senses || [])[0], w = (d.senses || [])[0];
    return ((simpleFirst() ? s || w : w || s) || {}).definition || "";
  }
  // 📌 a favourite definition, remembered per word (kept with My words; pinning saves the word)
  async function pin(btn) {
    const c = cur; if (!c || c.kind !== "word" || !c.data) return;
    const d = c.data, gs = btn.dataset.k === "simple" ? d.simple || [] : groupsOf(d), s = ((gs[+btn.dataset.g] || {}).senses || [])[+btn.dataset.i]; if (!s) return;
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
    d.innerHTML = `<form method="dialog"><h2>My words <span class="cloud-dot" data-cloud-dot data-feature="cloud_sync.dot_words" hidden></span></h2><p class="hint">Words you saved with ★ in the prompter popup (kept in your Khordegir settings folder, for every project).</p>
      ${searchBox("wordsSearch")}<div id="wordsBody"></div><menu><button type="button" class="primary" id="wordsPlay" data-feature="view.word_play_from_words" title="Word Play: a short game with these words (spaced review)">▶ Play</button><button type="button" id="wordsLevels" data-feature="view.word_levels_from_words" title="Word Levels: learn new words world by world, the most useful first">🗺 Levels</button><a class="btn" id="wordsCsv" href="/live/words.csv" download="my-words.csv" data-feature="view.my_words_csv">Export CSV</a><button class="primary">Close</button></menu></form>`;
    document.body.appendChild(d);
    // 🔍 type any word: the popup opens over the dialog (inside it: a modal dialog keeps everything else inert)
    wireSearch(d, null, (w) => {
      const p = popup(); if (p.parentNode !== d) d.appendChild(p);
      const r = d.querySelector(".dp-search").getBoundingClientRect();
      showWord(w, r, "", cur && cur.kind === "word" && !pop.hidden ? { from: cur, tap: true, force: true } : { tap: true, force: true });
    });
    d.querySelector(".dp-search").addEventListener("click", (ev) => ev.stopPropagation());
    d.querySelector(".dp-q").addEventListener("input", (ev) => { // also filters your saved words
      const v = ev.target.value.trim().toLowerCase();
      d.querySelectorAll("table.words tbody tr").forEach((tr) => { tr.hidden = !!v && !tr.textContent.toLowerCase().includes(v); });
    });
    d.addEventListener("close", () => { if (pop && pop.parentNode === d) { close(); document.body.appendChild(pop); } });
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
  // cloud sync brought words from another computer: show them at once (cloud-sync.js)
  if (typeof window.addEventListener === "function") window.addEventListener("khordegir:cloud-synced", async () => {
    const d = $("dlgWords"); if (!d || !d.open) return;
    try { fill((await (await fetch("/live/words", { cache: "no-store" })).json()).words || []); } catch (_) {}
  });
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
      showWord(hit.word, hit.rect, hit.context, { tap: true });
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
    window.addEventListener("keydown", (ev) => {
      if (ev.key !== "Escape" || !pop || pop.hidden) return;
      if (pop.classList.contains("zoomed")) unzoom(); else close();
    });
    document.addEventListener("mousedown", (ev) => {
      if (!pop || pop.hidden || pop.contains(ev.target) || $("read").contains(ev.target)) return;
      if (pop.parentNode !== document.body && ev.target.closest && ev.target.closest(".dp-search")) return; // My words 🔍
      close();
    });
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
    document.body.classList.toggle("dict-speak", !!p.dictSpeak);
    if (p.dictTap === false) close();
    updateLine();
  }
  window.KhordegirDict = { wordAt, linkify, apply, openWords, close, showWord, showTranslation, speak, onlineButton, pronSource, pronAccent, playTitle, lookup, translate, suggestions };
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})();
