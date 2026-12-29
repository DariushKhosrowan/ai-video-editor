/* Khordegir Studio — Word Play (data-feature="view.word_play"): a short game that teaches the words saved with ★ in the
   dictionary popup (View → ★ My words). Opened from View → ▶ Word Play… and the ▶ Play button of ★ My words.
   A session is ~10 rounds mixing: picture → word, simple definition → word, word → definition, ▶ listen → type the
   spelling, fill the gap in an example, synonym / antonym, and one matching-pairs board. Only the saved words (their
   pinned / simple / WordNet definitions, examples, synonyms, antonyms, pictures and IPA from /live/dict) are asked;
   distractors come from the other saved words, or from similar dictionary words when few are saved. Everything is
   offline except the Wikimedia pictures, which load only when online (and Preferences → Prompter → Show pictures is on).
   Review scheduling: Leitner boxes 1–5 (1, 2, 4, 8, 16 days), saved in ~/.khordegir/words-progress.json through
   GET/POST /live/words/progress in batches (every 4 reviewed words, at the end, on close). XP, a day streak, due count.
   Never while recording: it does not open, closes when Record starts, and reads nothing aloud then. A word is read aloud
   by itself only when "Read the word aloud when tapped" is on (prefs.dictSpeak); ▶ always works on a tap
   (offline voice by default) and 🌐 plays the online sample of the word only when tapped.
   Keyboard: 1–4 pick (pairs: 1–4 words, 5–8 meanings), Enter checks / next, Esc closes. Touch: big buttons.
   Cheap by design: one innerHTML per round, feedback by class toggles, CSS-only celebration (no canvas), no timers. */
(function (root) {
  "use strict";
  // ====================================================================== pure logic (node tests call these)
  const BOX_DAYS = [0, 1, 2, 4, 8, 16]; // box → days until the next review
  const MAX_BOX = 5;
  const MODES = ["picture", "def2word", "word2def", "listen", "gap", "synant", "pairs"];
  const COMMON = ["apple", "journey", "brave", "whisper", "ancient", "gather", "borrow", "curious", "bright", "river", "honest", "quiet"];
  const XP = { right: 10, listen: 12, pair: 4, perfectPairs: 5, combo: 2, comboMax: 5 };

  function pad(n) { return (n < 10 ? "0" : "") + n; }
  function localDay(d) { d = d || new Date(); return d.getFullYear() + "-" + pad(d.getMonth() + 1) + "-" + pad(d.getDate()); }
  function addDays(day, n) {
    const p = String(day).split("-").map(Number), t = new Date(Date.UTC(p[0], p[1] - 1, p[2] + n));
    return t.getUTCFullYear() + "-" + pad(t.getUTCMonth() + 1) + "-" + pad(t.getUTCDate());
  }
  function isDue(st, day) { return !st || !st.due || st.due <= day; }
  // Leitner: right → one box up (only when it was due: practising early never inflates), due in BOX_DAYS[box] days;
  // wrong → box 1, due today (it comes back in the next session)
  function review(st, correct, day) {
    const old = st || null, s = Object.assign({ box: 1, due: day, reps: 0, lapses: 0, right: 0, wrong: 0, last: "" }, st || {});
    s.box = Math.max(1, Math.min(MAX_BOX, s.box | 0 || 1));
    if (correct) {
      s.right += 1; s.reps += 1;
      if (isDue(old, day)) { s.box = old ? Math.min(MAX_BOX, s.box + 1) : 2; s.due = addDays(day, BOX_DAYS[s.box]); }
    } else {
      s.wrong += 1; if (old && old.reps) s.lapses += 1;
      s.box = 1; s.due = day;
    }
    s.last = day;
    return s;
  }
  function dueCount(words, progress, day) { return words.filter((w) => isDue(progress[w], day)).length; }
  function nextStreak(stats, day) {
    stats = stats || {};
    if (stats.day === day) return stats.streak || 1;
    return stats.day === addDays(day, -1) ? (stats.streak || 0) + 1 : 1;
  }
  // a seeded random (tests) or Math.random
  function rng(seed) {
    if (seed == null) return Math.random;
    let a = seed >>> 0;
    return function () { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  }
  function shuffle(arr, rnd) { const a = arr.slice(); for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rnd() * (i + 1)); const t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  // which words this session asks: due ones first (lowest box, oldest due), then up to 5 new, then the rest (soonest due)
  function pickSession(words, progress, day, n, rnd) {
    rnd = rnd || Math.random; n = n || 10;
    const seen = words.filter((w) => progress[w]), fresh = shuffle(words.filter((w) => !progress[w]), rnd);
    const due = seen.filter((w) => isDue(progress[w], day)).sort((a, b) => (progress[a].box - progress[b].box) || String(progress[a].due).localeCompare(progress[b].due));
    const rest = seen.filter((w) => !isDue(progress[w], day)).sort((a, b) => String(progress[a].due).localeCompare(progress[b].due));
    const out = due.slice(0, n);
    fresh.slice(0, Math.max(0, Math.min(5, n - out.length))).forEach((w) => out.push(w));
    fresh.slice(5).concat(rest).forEach((w) => { if (out.length < n && out.indexOf(w) < 0) out.push(w); });
    return out;
  }
  const clean = (t) => String(t == null ? "" : t).replace(/\s+/g, " ").trim();
  const firstSense = (groups) => { for (const g of groups || []) for (const s of g.senses || []) if (s && s.definition) return s; return null; };
  const oneWord = (w) => /^[A-Za-z][A-Za-z'\-]*$/.test(w);
  // a saved word + its /live/dict entry → a card the rounds use
  function cardFrom(saved, d, filler) {
    saved = saved || {}; d = d && d.ok !== false ? d : {};
    const word = clean(saved.word || d.word).toLowerCase(), lemma = clean(d.lemma || saved.lemma || word).toLowerCase();
    const groups = d.groups && d.groups.length ? d.groups : (d.senses || []).length ? [{ pos: (d.senses[0] || {}).pos, senses: d.senses }] : [];
    const sim = firstSense(d.simple), wn = firstSense(groups), pin = saved.pinned && saved.pinned.definition ? saved.pinned : null;
    const simple = sim ? clean(sim.definition) : "";
    const meaning = clean((pin && pin.definition) || simple || (wn && wn.definition) || saved.definition || "");
    const pos = (pin && pin.pos) || (sim && sim.pos) || (wn && wn.pos) || ((d.simple || [])[0] || {}).pos || "";
    const examples = [];
    const addEx = (e) => { e = clean(e); if (e && examples.indexOf(e) < 0) examples.push(e); };
    (d.simple || []).forEach((g) => (g.senses || []).forEach((s) => (s.examples || []).forEach(addEx)));
    groups.forEach((g) => { (g.senses || []).forEach((s) => (s.examples || []).forEach(addEx)); (g.examples || []).forEach(addEx); });
    if (saved.context) addEx(saved.context);
    const uniq = (list) => [...new Set(list.map((x) => clean(x).toLowerCase()))].filter((x) => x && x !== word && x !== lemma && oneWord(x));
    const synonyms = uniq([].concat(...groups.map((g) => (g.synonyms || []).concat(...(g.senses || []).map((s) => s.synonyms || [])))));
    const antonyms = uniq([].concat(...groups.map((g) => (g.antonyms || []).concat(...(g.senses || []).map((s) => s.antonyms || [])))));
    let pic = null;
    const pics = d.pictures || [];
    const px = (pin && pics.find((x) => x.id === pin.id)) || pics.find((x) => x.picture || x.emoji);
    if (px) pic = { thumb: px.picture ? px.picture.thumb : "", credit: px.picture ? px.picture.credit || "" : (px.emoji || {}).credit || "", emoji: px.emoji ? px.emoji.url : "", definition: px.definition || "" };
    return { word, lemma, pos: String(pos || ""), ipa: d.ipa || "", meaning, simple: simple || meaning, examples, synonyms, antonyms, picture: pic, filler: !!filler };
  }
  const reEsc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  // hide the word (and its forms: run / running / runs) in a sentence or a definition
  function maskWord(text, card) {
    const forms = [...new Set([card.word, card.lemma].filter(Boolean))].sort((a, b) => b.length - a.length);
    if (!forms.length) return { text: String(text || ""), hit: false };
    const stems = forms.map((f) => reEsc(f.length > 4 && /e$/.test(f) ? f.slice(0, -1) : f));
    const re = new RegExp("\\b(" + stems.join("|") + ")[a-z']*\\b", "gi");
    let hit = false;
    const out = String(text || "").replace(re, () => { hit = true; return "_____"; });
    return { text: out, hit };
  }
  // n distractors for `target` from `pool` (cards): never the same word / lemma / meaning, never one of its synonyms;
  // similar ones first (same part of speech, same first letter, similar length), saved words before dictionary fillers
  function pickDistractors(target, pool, n, rnd, by) {
    rnd = rnd || Math.random; by = by || "word";
    const bad = new Set([target.word, target.lemma].concat(target.synonyms || [], target.antonyms || []));
    const seen = new Set([by === "word" ? target.word : clean(target.meaning).toLowerCase()]);
    const cand = pool.filter((c) => c && c.word && !bad.has(c.word) && !bad.has(c.lemma) && c.lemma !== target.lemma && (by === "word" || c.meaning))
      .map((c) => {
        let s = rnd() * 1.5;
        if (c.pos && c.pos === target.pos) s += 2;
        if (c.word[0] === target.word[0]) s += 1;
        if (Math.abs(c.word.length - target.word.length) <= 2) s += 1;
        if (!c.filler) s += 1.5;
        return { c, s };
      }).sort((a, b) => b.s - a.s);
    const out = [];
    for (const x of cand) {
      const k = by === "word" ? x.c.word : clean(x.c.meaning).toLowerCase();
      if (seen.has(k)) continue;
      seen.add(k); out.push(x.c);
      if (out.length >= n) break;
    }
    return out;
  }
  // which modes a card can be asked in (opts: {pics, online, pool})
  function modesFor(card, opts) {
    opts = opts || {};
    const pool = opts.pool || [], others = pool.filter((c) => c.word !== card.word);
    const withMeaning = others.filter((c) => c.meaning);
    const m = [];
    if (opts.pics !== false && card.picture && ((opts.online !== false && card.picture.thumb) || card.picture.emoji) && others.length >= 3) m.push("picture");
    if (card.simple && maskWord(card.simple, card).text !== "_____" && others.length >= 3) m.push("def2word");
    if (card.meaning && withMeaning.length >= 3) m.push("word2def");
    if (oneWord(card.word)) m.push("listen");
    if (others.length >= 3 && card.examples.some((e) => maskWord(e, card).hit)) m.push("gap");
    if ((card.synonyms.length || card.antonyms.length) && synPool(card, pool).length >= 3) m.push("synant");
    if (card.meaning && withMeaning.length >= 3) m.push("pairs");
    return m;
  }
  function synPool(card, pool) {
    const bad = new Set([card.word, card.lemma].concat(card.synonyms, card.antonyms));
    const out = [];
    pool.forEach((c) => { [c.word].concat(c.synonyms || []).forEach((w) => { if (w && !bad.has(w) && oneWord(w) && out.indexOf(w) < 0) out.push(w); }); });
    return out;
  }
  // one round for a card in a mode
  function makeRound(mode, card, pool, rnd) {
    const r = { mode, word: card.word, card };
    if (mode === "pairs") {
      const set = [card].concat(pickDistractors(card, pool.filter((c) => c.meaning), 3, rnd, "meaning"));
      r.left = shuffle(set.map((c) => c.word), rnd);
      r.right = shuffle(set.map((c) => ({ word: c.word, text: shortMeaning(c) })), rnd);
      return r;
    }
    if (mode === "listen") { r.answer = card.word; return r; }
    if (mode === "synant") {
      const syn = card.synonyms.length && (!card.antonyms.length || rnd() < 0.6);
      const right = (syn ? card.synonyms : card.antonyms)[0];
      r.kind = syn ? "synonym" : "antonym";
      const opts = shuffle([right].concat(shuffle(synPool(card, pool), rnd).slice(0, 3)), rnd);
      r.options = opts; r.answer = opts.indexOf(right);
      return r;
    }
    if (mode === "word2def") {
      const ds = pickDistractors(card, pool, 3, rnd, "meaning");
      const opts = shuffle([card].concat(ds), rnd);
      r.options = opts.map((c) => maskWord(shortMeaning(c, 22), c).text); r.answer = opts.indexOf(card);
      return r;
    }
    const ds = pickDistractors(card, pool, 3, rnd, "word"), opts = shuffle([card].concat(ds), rnd);
    r.options = opts.map((c) => c.word); r.answer = opts.indexOf(card);
    if (mode === "def2word") r.clue = maskWord(card.simple, card).text;
    if (mode === "gap") r.clue = maskWord(shuffle(card.examples.filter((e) => maskWord(e, card).hit), rnd)[0], card).text;
    if (mode === "picture") r.clue = card.picture;
    return r;
  }
  function shortMeaning(c, n) { const w = clean(c.meaning).split(" "); n = n || 12; return w.length > n ? w.slice(0, n).join(" ") + "…" : w.join(" "); }
  // ~n rounds over the session's cards; every mode the cards allow, not the same mode twice in a row, one pairs board
  function buildRounds(cards, pool, opts) {
    opts = opts || {}; const rnd = opts.rnd || Math.random, n = opts.n || 10;
    const all = pool.slice(); cards.forEach((c) => { if (!all.some((x) => x.word === c.word)) all.push(c); });
    const usable = cards.filter((c) => modesFor(c, Object.assign({}, opts, { pool: all })).length);
    if (!usable.length) return [];
    const used = {}, rounds = []; let last = "", pairsDone = false;
    for (let i = 0; i < n; i++) {
      const card = usable[i % usable.length];
      let ms = modesFor(card, Object.assign({}, opts, { pool: all })).filter((m) => m !== last);
      if (pairsDone || i < 3 || i === n - 1) ms = ms.filter((m) => m !== "pairs");
      if (!ms.length) ms = modesFor(card, Object.assign({}, opts, { pool: all })).filter((m) => m !== "pairs") ;
      if (!ms.length) continue;
      const least = Math.min.apply(null, ms.map((m) => used[m] || 0));
      const pick = shuffle(ms.filter((m) => (used[m] || 0) === least), rnd)[0];
      used[pick] = (used[pick] || 0) + 1; last = pick; if (pick === "pairs") pairsDone = true;
      rounds.push(makeRound(pick, card, all, rnd));
    }
    return rounds;
  }
  function norm(t) { return String(t || "").toLowerCase().replace(/[’‘]/g, "'").replace(/[^a-z' \-]/g, "").replace(/\s+/g, " ").trim(); }
  function lev(a, b) {
    const m = a.length, n = b.length, d = Array.from({ length: m + 1 }, (_, i) => [i].concat(new Array(n).fill(0)));
    for (let j = 1; j <= n; j++) d[0][j] = j;
    for (let i = 1; i <= m; i++) for (let j = 1; j <= n; j++) d[i][j] = Math.min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    return d[m][n];
  }
  // "right" | "close" (one letter off — counts as wrong, says so) | "wrong"
  function checkSpelling(input, card) {
    const v = norm(input); if (!v) return "wrong";
    if (v === norm(card.word) || v === norm(card.lemma)) return "right";
    return Math.min(lev(v, norm(card.word)), lev(v, norm(card.lemma))) <= 1 ? "close" : "wrong";
  }
  function xpFor(mode, correct, combo) { return correct ? (mode === "listen" ? XP.listen : XP.right) + XP.combo * Math.min(Math.max(0, combo - 1), XP.comboMax) : 0; }

  const logic = { BOX_DAYS, MODES, COMMON, XP, localDay, addDays, isDue, review, dueCount, nextStreak, rng, shuffle, pickSession, cardFrom,
    maskWord, pickDistractors, modesFor, makeRound, buildRounds, checkSpelling, xpFor };
  if (typeof module !== "undefined" && module.exports) module.exports = logic;
  root.KhordegirWordPlay = Object.assign(root.KhordegirWordPlay || {}, logic);
  if (typeof document === "undefined" || !document.createElement) return;

  // ====================================================================== the game in the Studio
  const $ = (id) => document.getElementById(id);
  const esc = (t) => String(t == null ? "" : t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const studio = () => root.studio || {};
  const prefs = () => (studio().prefs ? studio().prefs() : {});
  const api = () => studio().api || {};
  const recording = () => document.body.classList.contains("recording") || !!(api().recording && api().recording());
  const status = (m, bad) => (api().setStatus ? api().setStatus(m, bad) : null);
  const online = () => typeof navigator === "undefined" || navigator.onLine !== false;
  const showPics = () => prefs().dictPics !== false;
  const D = () => root.KhordegirDict || {};
  const lookup = (w) => (D().lookup ? D().lookup(w) : fetch("/live/dict?word=" + encodeURIComponent(w)).then((r) => r.json()).catch(() => ({ ok: false })));
  const getJSON = (u) => fetch(u, { cache: "no-store" }).then((r) => r.json()).catch((e) => ({ ok: false, error: e.message }));
  const postJSON = (u, b) => fetch(u, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(b) }).then((r) => r.json());
  // ▶ = the preferred pronunciation (offline unless Preferences → Pronunciation source says online); 🌐 = the online sample
  function speak(text, source) { if (!text || recording()) return; if (D().speak) D().speak(text, source ? { source } : undefined); }
  // in a round the word is not written into the page (listen → spell): the click reads it from the round
  const sampleBtn = (w, big, list) => { const h = D().onlineButton ? D().onlineButton(w, 'data-wp="say-online"', "wp-say" + (big ? " big" : "")) : ""; return list ? h : h.replace(/ data-text="[^"]*"/, ""); };
  const autoSpeak = () => !!prefs().dictSpeak && !recording();

  const G = { day: "", words: [], saved: {}, progress: {}, stats: {}, due: 0, rounds: [], i: 0, answered: false, combo: 0, xp: 0, right: 0,
    graded: {}, missed: [], baseXp: 0, done: false, pending: { reviews: {}, xp: 0, rounds: 0 }, pick: null, pairs: null, busy: false, seq: 0 };
  root.KhordegirWordPlay._state = G; // tests read the current round from here

  function dialog() {
    let d = $("dlgWordPlay");
    if (d) return d;
    d = document.createElement("dialog"); d.id = "dlgWordPlay"; d.className = "wide wp"; d.setAttribute("data-feature", "view.word_play_dialog");
    d.setAttribute("aria-label", "Word Play");
    d.innerHTML = `<div class="wp-top"><h2>▶ Word Play <span class="cloud-dot" data-cloud-dot data-feature="cloud_sync.dot_play" hidden></span></h2><div class="wp-hud">
        <span class="wp-chip" title="Days in a row you played" data-feature="word_play.streak">🔥 <b id="wpStreak">0</b></span>
        <span class="wp-chip" title="Experience points" data-feature="word_play.xp">⭐ <b id="wpXp">0</b> XP</span>
        <span class="wp-chip" title="Saved words due for review today" data-feature="word_play.due">📅 <b id="wpDue">0</b> due</span>
        <span class="wp-chip wp-prog" id="wpProg"></span><span class="wp-float" id="wpFloat"></span></div>
        <button type="button" class="wp-lv" data-wp="levels" data-feature="word_play.levels" title="Word Levels: learn new words world by world, the most useful first">🗺 Levels</button>
        <button type="button" class="wp-x" data-wp="close" title="Close (Esc)">✕</button></div>
      <div class="wp-bar"><i id="wpBar"></i></div>
      <div class="wp-stage" id="wpStage" tabindex="-1"></div>
      <div class="wp-keys hint">1–4 choose · Enter check / next · Esc close</div>`;
    document.body.appendChild(d);
    d.addEventListener("click", onClick);
    // on the document: a tapped answer button is disabled at once, and the keyboard focus falls back to <body>
    document.addEventListener("keydown", (ev) => { if (d.open && !(ev.target && ev.target.closest && ev.target.closest("#dictPop"))) onKey(ev); }, true);
    d.addEventListener("close", () => { flush(); G.rounds = []; });
    return d;
  }
  const stage = () => $("wpStage");
  function hud() {
    const n = G.rounds.length;
    $("wpXp").textContent = String((G.baseXp || 0) + G.xp);
    $("wpStreak").textContent = String(G.right || G.xp ? nextStreak(G.stats, G.day) : (G.stats.streak || 0));
    $("wpDue").textContent = String(dueCount(G.words, G.progress, G.day));
    $("wpProg").textContent = G.done ? "done" : n ? `${Math.min(G.i + 1, n)} / ${n}` : "";
    $("wpBar").style.transform = `scaleX(${G.done ? 1 : n ? (G.i + (G.answered ? 1 : 0)) / n : 0})`;
  }
  function floatXp(n) {
    const f = $("wpFloat"); if (!n) return;
    const s = document.createElement("span"); s.textContent = "+" + n; s.className = "wp-plus";
    f.textContent = ""; f.appendChild(s); setTimeout(() => s.remove(), 900);
  }

  async function open() {
    if (recording()) { status("Word Play waits until the recording stops", true); return; }
    const w = $("dlgWords"); if (w && w.open) w.close();
    const d = dialog(); if (!d.open) d.showModal();
    G.day = localDay(); G.seq += 1; const me = G.seq;
    stage().innerHTML = `<div class="wp-wait">Loading your words…</div>`; G.rounds = []; G.i = 0; hud();
    const [wj, pj] = await Promise.all([getJSON("/live/words"), getJSON("/live/words/progress?today=" + G.day)]);
    if (me !== G.seq) return;
    const list = (wj && wj.words) || [];
    G.words = list.map((x) => x.word); G.saved = {}; list.forEach((x) => { G.saved[x.word] = x; });
    G.progress = (pj && pj.progress) || {}; G.stats = (pj && pj.stats) || {}; G.baseXp = G.stats.xp || 0; G.xp = 0; G.done = false;
    hud();
    if (G.words.length < 4) return intro();
    start();
  }
  // 0–3 saved words: offer common words to add (and play with what there is)
  function intro() {
    const n = G.words.length, sugg = COMMON.filter((w) => !G.saved[w]).slice(0, 8);
    stage().innerHTML = `<div class="wp-intro" data-feature="word_play.suggest"><p class="wp-big">${n ? `You have <b>${n}</b> saved word${n > 1 ? "s" : ""}.` : "No saved words yet."}</p>
      <p class="hint">Word Play asks the words you save with ★ in the dictionary popup (tap a word in the prompter). Add a few common words to start:</p>
      <div class="wp-sugg">${sugg.map((w, i) => `<label class="wp-tag"><input type="checkbox" value="${esc(w)}"${i < 6 ? " checked" : ""}> ${esc(w)}</label>`).join("")}</div>
      <div class="wp-row"><button type="button" class="primary" data-wp="addplay">★ Add and play</button>${n ? `<button type="button" data-wp="start">▶ Play with my ${n} word${n > 1 ? "s" : ""}</button>` : ""}</div></div>`;
    G.rounds = []; hud();
  }
  async function addAndPlay() {
    const pick = [...stage().querySelectorAll(".wp-sugg input:checked")].map((x) => x.value);
    if (!pick.length) return start();
    stage().innerHTML = `<div class="wp-wait">Adding ${pick.length} words…</div>`;
    for (const w of pick) {
      const d = await lookup(w); const c = cardFrom({ word: w }, d);
      try { await postJSON("/live/words", { word: w, lemma: c.lemma, definition: c.meaning, context: "" }); } catch (_) {}
    }
    return open();
  }

  async function start() {
    if (!G.words.length) return intro();
    const me = ++G.seq;
    stage().innerHTML = `<div class="wp-wait">Shuffling…</div>`;
    G.baseXp = Math.max(G.stats.xp || 0, (G.baseXp || 0) + G.xp); G.done = false;
    G.i = 0; G.answered = false; G.combo = 0; G.xp = 0; G.right = 0; G.graded = {}; G.missed = [];
    const rnd = Math.random;
    const sess = pickSession(G.words, G.progress, G.day, 10, rnd);
    const others = shuffle(G.words.filter((w) => sess.indexOf(w) < 0), rnd).slice(0, 8);
    const look = async (w, filler) => cardFrom(G.saved[w] || { word: w }, await lookup(w), filler);
    const cards = await Promise.all(sess.map((w) => look(w)));
    let pool = cards.concat(await Promise.all(others.map((w) => look(w))));
    if (pool.filter((c) => c.meaning).length < 5) pool = pool.concat(await fillers(pool));
    if (me !== G.seq) return;
    G.rounds = buildRounds(cards, pool, { n: 10, rnd, online: online(), pics: showPics() });
    if (!G.rounds.length) {
      stage().innerHTML = `<div class="wp-intro"><p>These words have no definitions to play with yet — is the dictionary installed? (<code>python3 -m khordegir dictionary --install</code>)</p></div>`;
      return;
    }
    render();
  }
  // similar dictionary words (same beginning as a saved word) + common words, as distractors only (never graded)
  async function fillers(pool) {
    const have = new Set(pool.map((c) => c.word)), out = [];
    const seeds = pool.slice(0, 3).map((c) => c.word.slice(0, 2)).filter(Boolean);
    let cand = [];
    for (const q of seeds) { const r = await getJSON("/live/dict/suggest?limit=8&q=" + encodeURIComponent(q)); cand = cand.concat((r && r.words) || []); }
    cand = cand.filter((w) => oneWord(w) && w.length > 2).concat(COMMON);
    for (const w of [...new Set(cand)]) {
      if (out.length >= 6) break;
      if (have.has(w)) continue;
      const c = cardFrom({ word: w }, await lookup(w), true);
      if (c.meaning) { out.push(c); have.add(w); }
    }
    return out;
  }

  // ---------------------------------------------------------------- a round
  const opt = (t, i) => `<button type="button" class="wp-opt" data-wp="pick" data-i="${i}"><kbd>${i + 1}</kbd><span>${esc(t)}</span></button>`;
  const ask = { picture: "Which word is this?", def2word: "Which word means…", word2def: "What does it mean?", listen: "Listen and type the word",
    gap: "Fill the gap", synant: "", pairs: "Match each word with its meaning" };
  function render() {
    const r = G.rounds[G.i]; G.answered = false; G.pick = null; G.pairs = null;
    if (!r) return finish();
    const c = r.card;
    let q = "", body = "";
    if (r.mode === "picture") {
      const p = r.clue, src = p.thumb && online() ? (/^https:\/\/(commons|upload)\.wikimedia\.org\//.test(p.thumb) ? "/live/dict/img?u=" + encodeURIComponent(p.thumb) : p.thumb) : p.emoji;
      q = `<div class="wp-pic"><img src="${esc(src)}" alt="a picture of a saved word" referrerpolicy="no-referrer" decoding="async"${p.emoji ? ` data-emoji="${esc(p.emoji)}"` : ""}${src === p.emoji ? ' class="emo"' : ""}><small class="wp-credit">${esc(p.thumb && src !== p.emoji ? p.credit : "")}</small><span class="wp-alt" hidden>${esc(maskWord(c.simple, c).text)}</span></div>`;
    } else if (r.mode === "def2word" || r.mode === "gap") q = `<div class="wp-clue">${r.mode === "gap" ? "“" + esc(r.clue) + "”" : esc(r.clue)}</div>`;
    else if (r.mode === "word2def") q = `<div class="wp-word">${esc(c.word)} ${c.ipa ? `<span class="wp-ipa">${esc(c.ipa)}</span>` : ""}<button type="button" class="wp-say" data-wp="say" title="Hear it">▶</button>${sampleBtn(c.word)}</div>`;
    else if (r.mode === "synant") q = `<div class="wp-clue">Which word is ${r.kind === "synonym" ? "a <b>synonym</b> of (means the same as)" : "an <b>antonym</b> of (means the opposite of)"} <b class="wp-w">${esc(c.word)}</b>?</div>`;
    if (r.mode === "listen") {
      body = `<div class="wp-listen"><button type="button" class="wp-say big" data-wp="say" title="Play the word">▶</button>${sampleBtn(c.word, true)}
        <div class="wp-hintline">${c.ipa ? `<span class="wp-ipa">${esc(c.ipa)}</span> · ` : ""}${c.word.length} letters${c.pos ? " · " + esc(c.pos) : ""}</div>
        <input type="text" id="wpType" class="wp-type" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="type the word" aria-label="Type the word you hear">
        <button type="button" class="primary" data-wp="check">Check ↵</button></div>`;
    } else if (r.mode === "pairs") {
      body = `<div class="wp-pairs"><div class="wp-col">${r.left.map((w, i) => `<button type="button" class="wp-tile" data-wp="pl" data-w="${esc(w)}"><kbd>${i + 1}</kbd>${esc(w)}</button>`).join("")}</div>
        <div class="wp-col">${r.right.map((x, i) => `<button type="button" class="wp-tile def" data-wp="pr" data-w="${esc(x.word)}"><kbd>${i + 5}</kbd>${esc(x.text)}</button>`).join("")}</div></div>`;
      G.pairs = { left: null, right: null, done: 0, miss: 0, targetMiss: false };
    } else body = `<div class="wp-opts${r.mode === "word2def" ? " long" : ""}">${r.options.map(opt).join("")}</div>`;
    stage().innerHTML = `<div class="wp-card" data-mode="${r.mode}"><div class="wp-ask">${esc(ask[r.mode])}</div>${q}${body}
      <div class="wp-fb" id="wpFb" aria-live="polite"></div><div class="wp-row"><button type="button" class="primary wp-next" data-wp="next" hidden>${G.i + 1 < G.rounds.length ? "Next ↵" : "Finish ↵"}</button></div></div>`;
    const img = stage().querySelector(".wp-pic img");
    if (img) img.addEventListener("error", () => { // offline / blocked: the icon, else the meaning as the clue
      if (img.dataset.emoji && img.getAttribute("src") !== img.dataset.emoji) { img.src = img.dataset.emoji; img.classList.add("emo"); const cr = stage().querySelector(".wp-credit"); if (cr) cr.textContent = "Icon: OpenMoji · CC BY-SA 4.0"; }
      else { img.hidden = true; const a = stage().querySelector(".wp-alt"); if (a) a.hidden = false; }
    });
    hud();
    const t = $("wpType");
    if (t) t.focus(); else stage().focus({ preventScroll: true });
    if (r.mode === "listen" && autoSpeak()) speak(c.word);
  }
  function grade(card, correct) { // the first answer for a word in a session moves its box; later rounds only give XP
    if (card.filler || G.graded[card.word] !== undefined) return;
    G.graded[card.word] = correct;
    const st = review(G.progress[card.word], correct, G.day);
    G.progress[card.word] = st; G.pending.reviews[card.word] = Object.assign({ word: card.word }, st);
    if (Object.keys(G.pending.reviews).length >= 4) flush();
  }
  function feedback(r, ok, extra) {
    const c = r.card, fb = $("wpFb");
    G.combo = ok ? G.combo + 1 : 0;
    const gain = r.mode === "pairs" ? extra || 0 : xpFor(r.mode, ok, G.combo);
    G.xp += gain; G.pending.xp += gain; G.pending.rounds += 1;
    if (ok) G.right += 1; else if (G.missed.indexOf(c) < 0) G.missed.push(c);
    fb.className = "wp-fb " + (ok ? "ok" : "bad");
    fb.innerHTML = (ok ? `✓ Right${gain ? ` · +${gain} XP` : ""}${G.combo > 1 ? ` · combo ×${G.combo}` : ""}` : `✗ It was <b>${esc(c.word)}</b>`)
      + (r.mode === "pairs" ? "" : ` — <i>${esc(c.pos)}</i> ${esc(c.meaning)}`) + ` <button type="button" class="wp-say" data-wp="say" title="Hear it">▶</button>${sampleBtn(c.word)}`;
    const card = stage().querySelector(".wp-card"); if (card) card.classList.add(ok ? "won" : "lost");
    if (ok) floatXp(gain);
    G.answered = true; stage().querySelector(".wp-next").hidden = false; hud();
    if (autoSpeak()) speak(c.word); // "read the word aloud when tapped" — inside the tap / key event
  }
  function choose(i) {
    const r = G.rounds[G.i]; if (!r || G.answered || !r.options || i < 0 || i >= r.options.length) return;
    const bs = stage().querySelectorAll(".wp-opt");
    bs.forEach((b, k) => { b.disabled = true; if (k === r.answer) b.classList.add("ok"); else if (k === i) b.classList.add("bad"); });
    const ok = i === r.answer; grade(r.card, ok); feedback(r, ok);
    stage().focus({ preventScroll: true });
  }
  function check() {
    const r = G.rounds[G.i], t = $("wpType"); if (!r || r.mode !== "listen" || G.answered || !t) return;
    const v = checkSpelling(t.value, r.card); if (!t.value.trim()) { t.focus(); return; }
    t.disabled = true; t.classList.add(v === "right" ? "ok" : "bad");
    grade(r.card, v === "right"); feedback(r, v === "right");
    if (v === "close") $("wpFb").insertAdjacentHTML("afterbegin", "So close — one letter off. ");
    stage().focus({ preventScroll: true });
  }
  function pairTap(side, w, el) {
    const r = G.rounds[G.i], P = G.pairs; if (!r || !P || G.answered || el.disabled) return;
    stage().querySelectorAll(`.wp-tile[data-wp="${side}"]`).forEach((x) => x.classList.toggle("sel", x === el));
    P[side === "pl" ? "left" : "right"] = el;
    if (!P.left || !P.right) return;
    const a = P.left, b = P.right; P.left = P.right = null;
    a.classList.remove("sel"); b.classList.remove("sel");
    if (a.dataset.w === b.dataset.w) {
      a.disabled = b.disabled = true; a.classList.add("ok"); b.classList.add("ok"); P.done += 1;
      stage().focus({ preventScroll: true });
      if (P.done === r.left.length) {
        grade(r.card, !P.targetMiss);
        feedback(r, P.miss === 0, P.done * XP.pair + (P.miss ? 0 : XP.perfectPairs));
      }
    } else {
      P.miss += 1; if (a.dataset.w === r.word || b.dataset.w === r.word) P.targetMiss = true;
      [a, b].forEach((x) => { x.classList.remove("shake"); void x.offsetWidth; x.classList.add("shake"); });
    }
  }
  function next() { if (!G.answered) return; G.i += 1; if (G.i >= G.rounds.length) finish(); else render(); }
  function finish() {
    flush();
    const n = G.rounds.length, streak = nextStreak(G.stats, G.day);
    const missed = G.missed.filter((c) => !c.filler).slice(0, 6);
    stage().innerHTML = `<div class="wp-end" data-feature="word_play.summary"><div class="wp-burst" aria-hidden="true">${Array.from("⭐✨🎉⭐✨🌟⭐✨🎉🌟").filter((x) => x.trim() && x !== "\ufe0f").map((e, i) => `<span style="--a:${i * 36}deg">${e}</span>`).join("")}</div>
      <p class="wp-big">${G.right} / ${n} right · +${G.xp} XP</p>
      <p>🔥 ${streak}-day streak · 📅 ${dueCount(G.words, G.progress, G.day)} still due today</p>
      ${missed.length ? `<div class="wp-missed"><div class="hint">To practise:</div>${missed.map((c) => `<div><b>${esc(c.word)}</b> <button type="button" class="wp-say" data-wp="say" data-text="${esc(c.word)}" title="Hear it">▶</button>${sampleBtn(c.word, false, true)} — ${esc(c.meaning)}</div>`).join("")}</div>` : ""}
      <div class="wp-row"><button type="button" class="primary" data-wp="again">▶ Play again ↵</button><button type="button" data-wp="close">Close</button></div></div>`;
    G.rounds = []; G.answered = true; G.done = true; hud();
    const b = stage().querySelector(".wp-burst"); setTimeout(() => b && b.remove(), 1300);
    stage().focus({ preventScroll: true });
  }
  // batched: every 4 reviewed words, at the end, on close, when the page goes away (sendBeacon)
  function flush(beacon) {
    const p = G.pending, reviews = Object.values(p.reviews);
    if (!reviews.length && !p.xp && !p.rounds) return;
    const body = { day: G.day, reviews, xp: p.xp, rounds: p.rounds };
    G.pending = { reviews: {}, xp: 0, rounds: 0 };
    if (beacon && navigator.sendBeacon) { navigator.sendBeacon("/live/words/progress", new Blob([JSON.stringify(body)], { type: "application/json" })); return; }
    postJSON("/live/words/progress", body).then((j) => {
      if (j && j.ok) { G.stats = j.stats || G.stats; if ($("wpXp")) hud(); }
      else { mergeBack(body); }
    }).catch(() => mergeBack(body));
  }
  function mergeBack(body) { // the server did not take it: keep it for the next flush
    body.reviews.forEach((r) => { if (!G.pending.reviews[r.word]) G.pending.reviews[r.word] = r; });
    G.pending.xp += body.xp; G.pending.rounds += body.rounds;
  }

  // ---------------------------------------------------------------- input
  function onClick(ev) {
    const b = ev.target.closest("[data-wp]"); if (!b) return;
    const a = b.dataset.wp, r = G.rounds[G.i];
    if (a === "close") dialog().close();
    else if (a === "pick") choose(+b.dataset.i);
    else if (a === "check") check();
    else if (a === "next") next();
    else if (a === "say") speak(b.dataset.text || (r && r.card.word) || "");
    else if (a === "say-online") speak(b.dataset.text || (r && r.card.word) || "", "online");
    else if (a === "pl" || a === "pr") pairTap(a, b.dataset.w, b);
    else if (a === "again") start();
    else if (a === "start") start();
    else if (a === "addplay") addAndPlay();
  }
  function onKey(ev) {
    const r = G.rounds[G.i], typing = ev.target && ev.target.id === "wpType";
    if (ev.key === "Escape") return; // the dialog closes itself (cancel), progress is flushed on close
    if (ev.key === "Enter") {
      ev.preventDefault(); ev.stopPropagation();
      if (typing && !G.answered) return check();
      if (G.done && !r) return start();
      if (G.answered) return next();
      if (stage().querySelector("[data-wp=addplay]")) return addAndPlay();
      return;
    }
    if (typing) { ev.stopPropagation(); return; }
    if (!/^[1-9]$/.test(ev.key) || ev.ctrlKey || ev.metaKey || ev.altKey) return;
    ev.preventDefault();
    const k = +ev.key;
    if (r && r.options) choose(k - 1);
    else if (r && r.mode === "pairs") {
      const el = k <= 4 ? stage().querySelectorAll(".wp-tile[data-wp=pl]")[k - 1] : stage().querySelectorAll(".wp-tile[data-wp=pr]")[k - 5];
      if (el) pairTap(el.dataset.wp, el.dataset.w, el);
    }
  }

  function init() {
    document.addEventListener("click", (ev) => {
      const b = ev.target.closest && ev.target.closest("#mWordPlay, #wordsPlay"); if (!b) return;
      ev.preventDefault();
      document.querySelectorAll(".menu.open").forEach((m) => m.classList.remove("open"));
      open();
    });
    // Record starts: the game goes away at once (and reads nothing aloud)
    new MutationObserver(() => { const d = $("dlgWordPlay"); if (d && d.open && recording()) { d.close(); status("Word Play closed — recording"); } })
      .observe(document.body, { attributes: true, attributeFilter: ["class"] });
    root.addEventListener("pagehide", () => flush(true));
  }
  Object.assign(root.KhordegirWordPlay, { open, close: () => { const d = $("dlgWordPlay"); if (d && d.open) d.close(); }, flush: () => flush() });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})(typeof window !== "undefined" ? window : globalThis);
