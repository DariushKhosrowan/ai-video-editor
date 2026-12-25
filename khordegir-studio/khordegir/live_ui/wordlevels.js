/* Khordegir Studio — Word Levels (data-feature="view.word_levels"): learn the dictionary's words world by world, the
   most useful (most frequent) words first, ~10 words per level. Opened from View → 🗺 Word Levels…, the 🗺 Levels
   button of ★ My words and the 🗺 Levels button of Word Play.
   The worlds (Food & Drink, People, Body & Health, Feelings, …) and their levels are built offline from the installed
   dictionary (khordegir/word_levels.py, cached); GET /live/levels gives the map + progress, GET /live/levels/level one
   level's words. A level: "Meet the words" (word, IPA, ▶ / 🌐, simple meaning, the offline icon), then one quiz round per
   word in Word Play's round types (picture, definition, meaning, listen → spell, gap, synonym / antonym, pairs; the pure
   logic of wordplay.js is reused). 80 %+ right passes (1 star; 90 % 2 stars; 100 % 3 stars) and opens the next level.
   "Most valuable next" picks the open level with the most frequent words across all worlds.
   Learned words feed Word Play's Leitner review: the result is sent once at the end of a level (POST
   /live/levels/progress, with each word's new Leitner state); the words of a passed level join ★ My words (unless
   switched off on the map). On close / page hide the XP of the rounds played is sent (sendBeacon) — never per answer.
   Pictures: only the current round's picture, through the cached proxy /live/dict/img (offline: the OpenMoji icon).
   Pronunciation: the dictionary's speak — ▶ the offline voice by default, 🌐 the online sample only when tapped. Never while recording: it does not open, closes when
   Record starts and reads nothing aloud. Keys: 1–4 (pairs 1–8), Enter, Esc. No canvas, no timers except the poll
   while the worlds are built for the first time. */
(function (root) {
  "use strict";
  // ====================================================================== pure logic (node tests call these)
  const PASS = 0.8;
  const key = (world, n) => world + ":" + n;
  function starsFor(right, total) { if (!total) return 0; const f = right / total; return f >= 1 ? 3 : f >= 0.9 ? 2 : f >= PASS ? 1 : 0; }
  const starsOf = (levels, world, n) => (((levels || {})[key(world, n)] || {}).stars | 0);
  // level 1 of every world is open; level n opens when level n-1 has a star
  function unlocked(levels, world, n) { return n <= 1 || starsOf(levels, world, n - 1) >= 1; }
  // per world: levels passed, stars, the level to play now (the first one not passed)
  function worldInfo(w, levels) {
    let passed = 0, stars = 0, current = 0;
    (w.levels || []).forEach((lv) => { const s = starsOf(levels, w.id, lv.n); stars += s; if (s) passed += 1; else if (!current) current = lv.n; });
    return { passed, stars, current, total: (w.levels || []).length, done: passed === (w.levels || []).length };
  }
  // the most valuable level across the worlds: each world's first level not passed; the most frequent words win
  // (highest mean Zipf), then the world with fewer passed levels, then the world order (same rule as word_levels.py)
  function nextLevel(worlds, levels) {
    let best = null;
    (worlds || []).forEach((w, wi) => {
      const info = worldInfo(w, levels); if (!info.current) return;
      const lv = w.levels.find((x) => x.n === info.current);
      const s = [lv.zipf, -info.passed, -wi];
      if (!best || s[0] > best.s[0] || (s[0] === best.s[0] && (s[1] > best.s[1] || (s[1] === best.s[1] && s[2] > best.s[2])))) best = { s, world: w.id, level: lv.n, name: w.name, icon: w.icon, band: lv.band };
    });
    return best ? { world: best.world, level: best.level, name: best.name, icon: best.icon, band: best.band } : null;
  }
  function totals(worlds, levels) {
    let stars = 0, max = 0, words = 0, done = 0, passed = 0;
    (worlds || []).forEach((w) => (w.levels || []).forEach((lv) => { const s = starsOf(levels, w.id, lv.n); max += 3; stars += s; words += lv.count || 0; if (s) { passed += 1; done += lv.count || 0; } }));
    return { stars, max, words, done, passed };
  }
  const starText = (n) => "★".repeat(n) + "☆".repeat(3 - n);

  const logic = { PASS, key, starsFor, unlocked, worldInfo, nextLevel, totals, starText };
  if (typeof module !== "undefined" && module.exports) module.exports = logic;
  root.KhordegirWordLevels = Object.assign(root.KhordegirWordLevels || {}, logic);
  if (typeof document === "undefined" || !document.createElement) return;

  // ====================================================================== the game in the Studio
  const WP = () => root.KhordegirWordPlay || {};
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
  const lookup = (w) => (D().lookup ? D().lookup(w) : fetch("/live/dict?word=" + encodeURIComponent(w)).then((r) => r.json())).catch(() => ({ ok: false }));
  const getJSON = (u) => fetch(u, { cache: "no-store" }).then((r) => r.json()).catch((e) => ({ ok: false, error: e.message }));
  const postJSON = (u, b) => fetch(u, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(b) }).then((r) => r.json());
  // ▶ = the preferred pronunciation (offline unless Preferences → Pronunciation source says online); 🌐 = the online sample
  function speak(text, source) { if (!text || recording()) return; if (D().speak) D().speak(text, source ? { source } : undefined); }
  // in a round the word is not written into the page (listen → spell): the click reads it from the round
  const sampleBtn = (w, big, list) => { const h = D().onlineButton ? D().onlineButton(w, 'data-wl="say-online"', "wp-say" + (big ? " big" : "")) : ""; return list ? h : h.replace(/ data-text="[^"]*"/, ""); };
  const autoSpeak = () => !!prefs().dictSpeak && !recording();
  const imgSrc = (u) => (/^https:\/\/(commons|upload)\.wikimedia\.org\//.test(u) ? "/live/dict/img?u=" + encodeURIComponent(u) : u);

  const L = { day: "", worlds: [], levels: {}, settings: { feed: true }, stats: {}, wprog: {}, view: "map", world: "", lv: null,
    cards: [], pool: [], rounds: [], i: 0, answered: false, combo: 0, xp: 0, right: 0, graded: {}, missed: [], pairs: null,
    pending: { xp: 0, rounds: 0 }, result: null, seq: 0, poll: 0 };
  root.KhordegirWordLevels._state = L; // tests read the current round from here

  function dialog() {
    let d = $("dlgWordLevels");
    if (d) return d;
    d = document.createElement("dialog"); d.id = "dlgWordLevels"; d.className = "wide wp wl"; d.setAttribute("data-feature", "view.word_levels_dialog");
    d.setAttribute("aria-label", "Word Levels");
    d.innerHTML = `<div class="wp-top"><h2>🗺 Word Levels</h2><div class="wp-hud">
        <span class="wp-chip" title="Days in a row you played (shared with Word Play)">🔥 <b id="wlStreak">0</b></span>
        <span class="wp-chip" title="Experience points (shared with Word Play)">⭐ <b id="wlXp">0</b> XP</span>
        <span class="wp-chip" title="Stars earned across all levels" data-feature="word_levels.stars">🏅 <b id="wlStars">0</b></span>
        <span class="wp-chip wp-prog" id="wlProg"></span></div>
        <button type="button" class="wp-x" data-wl="close" title="Close (Esc)">✕</button></div>
      <div class="wp-bar"><i id="wlBar"></i></div>
      <div class="wp-stage" id="wlStage" tabindex="-1"></div>
      <div class="wp-keys hint" id="wlKeys"></div>`;
    document.body.appendChild(d);
    d.addEventListener("click", onClick);
    d.addEventListener("change", (ev) => { if (ev.target && ev.target.id === "wlFeed") setFeed(ev.target.checked); });
    document.addEventListener("keydown", (ev) => { if (d.open && !(ev.target && ev.target.closest && ev.target.closest("#dictPop"))) onKey(ev); }, true);
    d.addEventListener("close", () => { flush(); L.rounds = []; clearTimeout(L.poll); L.seq += 1; });
    return d;
  }
  const stage = () => $("wlStage");
  function hud() {
    const t = totals(L.worlds, L.levels), n = L.rounds.length, inQuiz = L.view === "round";
    $("wlXp").textContent = String((L.stats.xp || 0) + L.xp);
    $("wlStreak").textContent = String(L.xp ? WP().nextStreak(L.stats, L.day) : (L.stats.streak || 0));
    $("wlStars").textContent = `${t.stars} / ${t.max}`;
    $("wlProg").textContent = inQuiz && n ? `${Math.min(L.i + 1, n)} / ${n}` : t.words ? `${t.done} / ${t.words} words` : "";
    $("wlBar").style.transform = `scaleX(${inQuiz && n ? (L.i + (L.answered ? 1 : 0)) / n : t.max ? t.stars / t.max : 0})`;
    $("wlKeys").textContent = inQuiz ? "1–4 choose · Enter check / next · Esc close" : L.view === "map" ? "Enter: most valuable next · Esc close" : L.view === "end" ? "Enter: the highlighted button · Esc close" : L.view === "world" ? "Esc close" : "Enter: start · Esc close";
  }

  // ---------------------------------------------------------------- open, the map
  async function open(opts) {
    if (recording()) { status("Word Levels waits until the recording stops", true); return; }
    ["dlgWords", "dlgWordPlay"].forEach((id) => { const x = $(id); if (x && x.open) x.close(); });
    const d = dialog(); if (!d.open) d.showModal();
    L.day = WP().localDay ? WP().localDay() : new Date().toISOString().slice(0, 10);
    L.view = "map"; L.rounds = []; L.xp = 0;
    stage().innerHTML = `<div class="wp-wait">Loading the word worlds…</div>`;
    await load();
    if (opts && opts.world && L.worlds.length) showWorld(opts.world);
  }
  async function load() {
    const me = ++L.seq; clearTimeout(L.poll);
    const j = await getJSON("/live/levels?today=" + L.day);
    if (me !== L.seq || !dialog().open) return;
    L.stats = j.stats || L.stats; L.wprog = j.word_progress || {};
    L.levels = ((j.progress || {}).levels) || {}; L.settings = ((j.progress || {}).settings) || { feed: true };
    if (j.building) {
      stage().innerHTML = `<div class="wp-wait" data-feature="word_levels.building">Preparing the word worlds from your offline dictionary…<br><small class="hint">Only the first time — about a minute.</small></div>`;
      L.poll = setTimeout(() => { if (dialog().open) load(); }, 1500);
      return;
    }
    if (!j.ok || !j.worlds) {
      stage().innerHTML = `<div class="wp-intro"><p class="wp-big">The word worlds are not ready</p><p>${esc(j.error || "The offline dictionary is not installed.")}</p>${j.hint ? `<p class="hint">Run once: <code>${esc(j.hint)}</code></p>` : ""}</div>`;
      return;
    }
    L.worlds = j.worlds; showMap();
  }
  function showMap() {
    L.view = "map"; L.rounds = []; L.lv = null;
    const nx = nextLevel(L.worlds, L.levels), t = totals(L.worlds, L.levels);
    stage().innerHTML = `<div class="wl-map" data-feature="word_levels.map">
      ${nx ? `<button type="button" class="primary wl-nextbtn" data-wl="next" data-feature="word_levels.next" title="The open level with the most useful (most frequent) words, across all worlds">
        <span class="wl-nexticon">${esc(nx.icon)}</span><span><b>★ Most valuable next</b><br>${esc(nx.name)} · Level ${nx.level} <small>(${esc(nx.band)} words)</small></span><kbd>↵</kbd></button>` : `<p class="wp-big">🏆 Every level passed!</p>`}
      <div class="wl-overall"><span>${t.done} of ${t.words} words · ${t.passed} level${t.passed === 1 ? "" : "s"} passed · ${t.stars} ★</span><span class="wl-meter"><i style="transform:scaleX(${(t.max ? t.stars / t.max : 0).toFixed(3)})"></i></span></div>
      <div class="wl-worlds">${L.worlds.map((w) => {
        const inf = worldInfo(w, L.levels), p = inf.total ? inf.passed / inf.total : 0;
        return `<button type="button" class="wl-world${inf.done ? " done" : ""}" data-wl="world" data-id="${esc(w.id)}" title="${esc(w.blurb)}">
          <span class="wl-ico">${esc(w.icon)}</span><span class="wl-wname">${esc(w.name)}</span>
          <small>${inf.done ? "all passed" : `Level ${inf.current} of ${inf.total}`} · ${inf.stars} ★</small>
          <span class="wl-meter"><i style="transform:scaleX(${p.toFixed(3)})"></i></span></button>`;
      }).join("")}</div>
      <label class="check wl-feed" title="Words of a passed level are added to ★ My words, so Word Play's spaced review brings them back"><input type="checkbox" id="wlFeed"${L.settings.feed !== false ? " checked" : ""}> Add the words of passed levels to ★ My words (spaced review)</label></div>`;
    hud(); stage().focus({ preventScroll: true });
  }
  function setFeed(on) { L.settings.feed = !!on; postJSON("/live/levels/progress", { day: L.day, settings: { feed: !!on } }).catch(() => {}); }
  function showWorld(id) {
    const w = L.worlds.find((x) => x.id === id); if (!w) return showMap();
    L.view = "world"; L.world = id;
    const inf = worldInfo(w, L.levels), groups = [];
    w.levels.forEach((lv) => { const g = groups[groups.length - 1]; if (g && g.band === lv.band) g.levels.push(lv); else groups.push({ band: lv.band, levels: [lv] }); });
    stage().innerHTML = `<div class="wl-worldview" data-feature="word_levels.world" data-world="${esc(w.id)}">
      <div class="wl-head"><button type="button" class="wl-back" data-wl="map">← All worlds</button><span class="wl-ico">${esc(w.icon)}</span><div><b class="wl-wname">${esc(w.name)}</b><div class="hint">${esc(w.blurb)} · ${w.words} words · ${inf.passed} / ${inf.total} passed</div></div></div>
      ${groups.map((g) => `<div class="wl-band"><div class="wp-ask">${esc(g.band)} words</div><div class="wl-tiles">${g.levels.map((lv) => {
        const s = starsOf(L.levels, w.id, lv.n), open_ = unlocked(L.levels, w.id, lv.n), cur = lv.n === inf.current;
        return `<button type="button" class="wl-tile${s ? " passed" : ""}${cur ? " cur" : ""}" data-wl="level" data-n="${lv.n}"${open_ ? "" : " disabled"} title="${open_ ? `Level ${lv.n}: ${lv.count} words` : `Pass level ${lv.n - 1} to open it`}">
          <b>${lv.n}</b><span class="wl-stars">${open_ ? starText(s) : "🔒"}</span></button>`;
      }).join("")}</div></div>`).join("")}</div>`;
    hud();
    const c = stage().querySelector(".wl-tile.cur"); if (c && c.scrollIntoView) c.scrollIntoView({ block: "nearest" });
    stage().focus({ preventScroll: true });
  }

  // ---------------------------------------------------------------- a level: meet the words, then the quiz
  async function startLevel(world, n) {
    if (!unlocked(L.levels, world, n)) { status(`Pass level ${n - 1} first`, true); return; }
    const me = ++L.seq;
    L.view = "study"; L.rounds = []; hud();
    stage().innerHTML = `<div class="wp-wait">Opening level ${n}…</div>`;
    const lv = await getJSON(`/live/levels/level?world=${encodeURIComponent(world)}&n=${n}`);
    if (me !== L.seq) return;
    if (!lv.ok) { stage().innerHTML = `<div class="wp-intro"><p>${esc(lv.error || "This level could not be opened.")}</p><div class="wp-row"><button type="button" data-wl="map">🗺 Map</button></div></div>`; return; }
    const cf = WP().cardFrom, look = async (w, filler) => cf({ word: w }, await lookup(w), filler);
    const cards = await Promise.all(lv.words.map((w) => look(w)));
    const pool = await Promise.all((lv.pool || []).map((w) => look(w, true)));
    if (me !== L.seq) return;
    L.lv = lv; L.world = world; L.cards = cards; L.pool = pool.filter((c) => c.meaning);
    showStudy();
  }
  function showStudy() {
    const lv = L.lv; L.view = "study"; L.rounds = [];
    const icons = L.cards.some((c) => c.picture && c.picture.emoji);
    stage().innerHTML = `<div class="wl-study" data-feature="word_levels.study"><div class="wl-head"><button type="button" class="wl-back" data-wl="world" data-id="${esc(lv.world)}">← ${esc(lv.name)}</button>
      <span class="wl-ico">${esc(lv.icon)}</span><div><b class="wl-wname">Level ${lv.n}</b><div class="hint">Meet the ${L.cards.length} words (${esc(lv.band)}), then a quiz — get ${Math.ceil(L.cards.length * PASS)} right to open level ${lv.n + 1}</div></div></div>
      <div class="wl-cards">${L.cards.map((c) => `<div class="wl-card">${c.picture && c.picture.emoji ? `<img class="wl-emo" src="${esc(c.picture.emoji)}" alt="" decoding="async">` : icons ? `<span class="wl-emo"></span>` : ""}
        <div><b>${esc(c.word)}</b> ${c.ipa ? `<span class="wp-ipa">${esc(c.ipa)}</span>` : ""} <button type="button" class="wp-say" data-wl="say" data-text="${esc(c.word)}" title="Hear it">▶</button>${sampleBtn(c.word, false, true)}
        <div class="wl-mean">${c.pos ? `<i>${esc(c.pos)}</i> ` : ""}${esc(c.meaning || "—")}</div></div></div>`).join("")}</div>
      <div class="wp-row"><button type="button" class="primary" data-wl="quiz">▶ Start the quiz ↵</button></div></div>`;
    hud(); stage().focus({ preventScroll: true });
  }
  function startQuiz() {
    const W = WP(), rnd = Math.random;
    L.rounds = W.buildRounds(L.cards, L.pool, { n: L.cards.length, rnd, online: online(), pics: showPics() });
    L.i = 0; L.combo = 0; L.right = 0; L.graded = {}; L.missed = []; L.result = null; L.levelXp = 0;
    if (!L.rounds.length) { stage().innerHTML = `<div class="wp-intro"><p>These words have nothing to play with — is the dictionary installed?</p></div>`; return; }
    L.view = "round"; render();
  }
  const opt = (t, i) => `<button type="button" class="wp-opt" data-wl="pick" data-i="${i}"><kbd>${i + 1}</kbd><span>${esc(t)}</span></button>`;
  const ask = { picture: "Which word is this?", def2word: "Which word means…", word2def: "What does it mean?", listen: "Listen and type the word",
    gap: "Fill the gap", synant: "", pairs: "Match each word with its meaning" };
  function render() {
    const r = L.rounds[L.i]; L.answered = false; L.pairs = null;
    if (!r) return finish();
    const c = r.card, mask = WP().maskWord;
    let q = "", body = "";
    if (r.mode === "picture") { // only this round's picture is loaded (through the cached proxy); offline: the icon
      const p = r.clue, src = p.thumb && online() ? imgSrc(p.thumb) : p.emoji;
      q = `<div class="wp-pic"><img src="${esc(src)}" alt="a picture of the word" referrerpolicy="no-referrer" decoding="async"${p.emoji ? ` data-emoji="${esc(p.emoji)}"` : ""}${src === p.emoji ? ' class="emo"' : ""}><small class="wp-credit">${esc(p.thumb && src !== p.emoji ? p.credit : "")}</small><span class="wp-alt" hidden>${esc(mask(c.simple, c).text)}</span></div>`;
    } else if (r.mode === "def2word" || r.mode === "gap") q = `<div class="wp-clue">${r.mode === "gap" ? "“" + esc(r.clue) + "”" : esc(r.clue)}</div>`;
    else if (r.mode === "word2def") q = `<div class="wp-word">${esc(c.word)} ${c.ipa ? `<span class="wp-ipa">${esc(c.ipa)}</span>` : ""}<button type="button" class="wp-say" data-wl="say" title="Hear it">▶</button>${sampleBtn(c.word)}</div>`;
    else if (r.mode === "synant") q = `<div class="wp-clue">Which word is ${r.kind === "synonym" ? "a <b>synonym</b> of (means the same as)" : "an <b>antonym</b> of (means the opposite of)"} <b class="wp-w">${esc(c.word)}</b>?</div>`;
    if (r.mode === "listen") {
      body = `<div class="wp-listen"><button type="button" class="wp-say big" data-wl="say" title="Play the word">▶</button>${sampleBtn(c.word, true)}
        <div class="wp-hintline">${c.ipa ? `<span class="wp-ipa">${esc(c.ipa)}</span> · ` : ""}${c.word.length} letters${c.pos ? " · " + esc(c.pos) : ""}</div>
        <input type="text" id="wlType" class="wp-type" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="type the word" aria-label="Type the word you hear">
        <button type="button" class="primary" data-wl="check">Check ↵</button></div>`;
    } else if (r.mode === "pairs") {
      body = `<div class="wp-pairs"><div class="wp-col">${r.left.map((w, i) => `<button type="button" class="wp-tile" data-wl="pl" data-w="${esc(w)}"><kbd>${i + 1}</kbd>${esc(w)}</button>`).join("")}</div>
        <div class="wp-col">${r.right.map((x, i) => `<button type="button" class="wp-tile def" data-wl="pr" data-w="${esc(x.word)}"><kbd>${i + 5}</kbd>${esc(x.text)}</button>`).join("")}</div></div>`;
      L.pairs = { left: null, right: null, done: 0, miss: 0, targetMiss: false };
    } else body = `<div class="wp-opts${r.mode === "word2def" ? " long" : ""}">${r.options.map(opt).join("")}</div>`;
    stage().innerHTML = `<div class="wp-card" data-mode="${r.mode}"><div class="wp-ask">${esc(ask[r.mode])}</div>${q}${body}
      <div class="wp-fb" id="wlFb" aria-live="polite"></div><div class="wp-row"><button type="button" class="primary wp-next" data-wl="nextround" hidden>${L.i + 1 < L.rounds.length ? "Next ↵" : "Finish ↵"}</button></div></div>`;
    const img = stage().querySelector(".wp-pic img");
    if (img) img.addEventListener("error", () => {
      if (img.dataset.emoji && img.getAttribute("src") !== img.dataset.emoji) { img.src = img.dataset.emoji; img.classList.add("emo"); const cr = stage().querySelector(".wp-credit"); if (cr) cr.textContent = "Icon: OpenMoji · CC BY-SA 4.0"; }
      else { img.hidden = true; const a = stage().querySelector(".wp-alt"); if (a) a.hidden = false; }
    });
    hud();
    const t = $("wlType"); if (t) t.focus(); else stage().focus({ preventScroll: true });
    if (r.mode === "listen" && autoSpeak()) speak(c.word);
  }
  function grade(card, ok) { // one grade per level word (its first round); distractor words are never graded
    if (card.filler || L.graded[card.word] !== undefined) return;
    L.graded[card.word] = ok;
  }
  function feedback(r, ok, extra) {
    const c = r.card, fb = $("wlFb");
    L.combo = ok ? L.combo + 1 : 0;
    const gain = r.mode === "pairs" ? extra || 0 : WP().xpFor(r.mode, ok, L.combo);
    L.xp += gain; L.pending.xp += gain; L.pending.rounds += 1;
    if (ok) L.right += 1; else if (L.missed.indexOf(c) < 0) L.missed.push(c);
    fb.className = "wp-fb " + (ok ? "ok" : "bad");
    fb.innerHTML = (ok ? `✓ Right${gain ? ` · +${gain} XP` : ""}${L.combo > 1 ? ` · combo ×${L.combo}` : ""}` : `✗ It was <b>${esc(c.word)}</b>`)
      + (r.mode === "pairs" ? "" : ` — <i>${esc(c.pos)}</i> ${esc(c.meaning)}`) + ` <button type="button" class="wp-say" data-wl="say" title="Hear it">▶</button>${sampleBtn(c.word)}`;
    const card = stage().querySelector(".wp-card"); if (card) card.classList.add(ok ? "won" : "lost");
    L.answered = true; stage().querySelector(".wp-next").hidden = false; hud();
    if (autoSpeak()) speak(c.word);
  }
  function choose(i) {
    const r = L.rounds[L.i]; if (!r || L.answered || !r.options || i < 0 || i >= r.options.length) return;
    stage().querySelectorAll(".wp-opt").forEach((b, k) => { b.disabled = true; if (k === r.answer) b.classList.add("ok"); else if (k === i) b.classList.add("bad"); });
    const ok = i === r.answer; grade(r.card, ok); feedback(r, ok);
    stage().focus({ preventScroll: true });
  }
  function check() {
    const r = L.rounds[L.i], t = $("wlType"); if (!r || r.mode !== "listen" || L.answered || !t) return;
    if (!t.value.trim()) { t.focus(); return; }
    const v = WP().checkSpelling(t.value, r.card);
    t.disabled = true; t.classList.add(v === "right" ? "ok" : "bad");
    grade(r.card, v === "right"); feedback(r, v === "right");
    if (v === "close") $("wlFb").insertAdjacentHTML("afterbegin", "So close — one letter off. ");
    stage().focus({ preventScroll: true });
  }
  function pairTap(side, el) {
    const r = L.rounds[L.i], P = L.pairs; if (!r || !P || L.answered || el.disabled) return;
    stage().querySelectorAll(`.wp-tile[data-wl="${side}"]`).forEach((x) => x.classList.toggle("sel", x === el));
    P[side === "pl" ? "left" : "right"] = el;
    if (!P.left || !P.right) return;
    const a = P.left, b = P.right; P.left = P.right = null;
    a.classList.remove("sel"); b.classList.remove("sel");
    if (a.dataset.w === b.dataset.w) {
      a.disabled = b.disabled = true; a.classList.add("ok"); b.classList.add("ok"); P.done += 1;
      stage().focus({ preventScroll: true });
      if (P.done === r.left.length) { const X = WP().XP; grade(r.card, !P.targetMiss); feedback(r, !P.targetMiss, P.done * X.pair + (P.miss ? 0 : X.perfectPairs)); }
    } else {
      P.miss += 1; if (a.dataset.w === r.word || b.dataset.w === r.word) P.targetMiss = true;
      [a, b].forEach((x) => { x.classList.remove("shake"); void x.offsetWidth; x.classList.add("shake"); });
    }
  }
  function nextRound() { if (!L.answered) return; L.i += 1; if (L.i >= L.rounds.length) finish(); else render(); }

  // ---------------------------------------------------------------- the end of a level: one POST (stars, unlock, reviews)
  async function finish() {
    const lv = L.lv, W = WP(), words = L.cards.map((c) => c.word);
    const results = words.map((w) => ({ word: w, correct: L.graded[w] === true }));
    const right = results.filter((x) => x.correct).length, stars = starsFor(right, words.length);
    // each word's Leitner state, as Word Play would move it (a new word answered right → box 2)
    const reviews = results.map((x) => Object.assign({ word: x.word }, W.review(L.wprog[x.word], x.correct, L.day)));
    const meanings = {}; L.cards.forEach((c) => { if (c.meaning) meanings[c.word] = c.meaning; });
    const body = { day: L.day, world: lv.world, level: lv.n, results, reviews, meanings, xp: L.pending.xp, rounds: L.pending.rounds };
    L.pending = { xp: 0, rounds: 0 }; L.rounds = []; L.view = "end"; L.answered = true;
    stage().innerHTML = `<div class="wp-wait">Saving…</div>`;
    let j = null;
    try { j = await postJSON("/live/levels/progress", body); } catch (_) { j = null; }
    if (j && j.ok) {
      L.levels = (j.progress || {}).levels || L.levels; L.stats = j.stats || L.stats; L.wprog = j.word_progress || L.wprog; L.xp = 0;
    } else { // offline server / error: keep the result on screen, add the XP back for the next send
      L.pending.xp += body.xp; L.pending.rounds += body.rounds;
      const k = key(lv.world, lv.n), old = L.levels[k] || {}; L.levels[k] = Object.assign({}, old, { stars: Math.max(stars, old.stars | 0) });
    }
    L.result = { right, total: words.length, stars, passed: stars >= 1 };
    showEnd(j && j.ok ? null : (j && j.error) || "not saved");
  }
  function showEnd(err) {
    const lv = L.lv, R = L.result, hasNext = lv.n < (lv.levels || 0), nx = nextLevel(L.worlds, L.levels);
    const missed = L.missed.filter((c) => !c.filler).slice(0, 6);
    stage().innerHTML = `<div class="wp-end wl-end" data-feature="word_levels.end">${R.passed ? `<div class="wp-burst" aria-hidden="true">${Array.from("⭐✨🎉⭐✨🌟⭐✨🎉🌟").filter((x) => x.trim() && x !== "\ufe0f").map((e, i) => `<span style="--a:${i * 36}deg">${e}</span>`).join("")}</div>` : ""}
      <div class="wl-bigstars" aria-label="${R.stars} of 3 stars">${[0, 1, 2].map((i) => `<span class="${i < R.stars ? "on" : ""}" style="--d:${i * 0.15}s">★</span>`).join("")}</div>
      <p class="wp-big">${esc(lv.icon)} Level ${lv.n}: ${R.right} / ${R.total} right</p>
      <p>${R.passed ? (hasNext ? `🔓 <b>Level ${lv.n + 1} is open!</b>` : `🏆 You finished ${esc(lv.name)}!`) : `Get ${Math.ceil(R.total * PASS)} of ${R.total} right to open level ${lv.n + 1} — try again.`}${R.passed && L.settings.feed !== false ? `<br><small class="hint">Its words are in ★ My words now — Word Play brings them back for review.</small>` : ""}</p>
      ${err ? `<p class="hint">Progress was not saved (${esc(err)}).</p>` : ""}
      ${missed.length ? `<div class="wp-missed"><div class="hint">To practise:</div>${missed.map((c) => `<div><b>${esc(c.word)}</b> <button type="button" class="wp-say" data-wl="say" data-text="${esc(c.word)}" title="Hear it">▶</button>${sampleBtn(c.word, false, true)} — ${esc(c.meaning)}</div>`).join("")}</div>` : ""}
      <div class="wp-row">${R.passed && hasNext ? `<button type="button" class="primary" data-wl="level" data-n="${lv.n + 1}" data-world="${esc(lv.world)}">▶ Level ${lv.n + 1} ↵</button>` : `<button type="button" class="primary" data-wl="retry">↻ Try again ↵</button>`}
        ${R.passed ? `<button type="button" data-wl="retry">↻ Replay</button>` : ""}
        ${nx && !(nx.world === lv.world && nx.level === lv.n + 1) ? `<button type="button" data-wl="next" title="${esc(nx.name)} · Level ${nx.level}">★ Most valuable next</button>` : ""}
        <button type="button" data-wl="map">🗺 Map</button></div></div>`;
    hud();
    const b = stage().querySelector(".wp-burst"); if (b) setTimeout(() => b.remove(), 1300);
    stage().focus({ preventScroll: true });
  }
  // closing mid-level / leaving the page: the XP and rounds played so far (no level result, no new words)
  function flush(beacon) {
    const p = L.pending; if (!p.xp && !p.rounds) return;
    const body = { day: L.day, xp: p.xp, rounds: p.rounds, results: [], reviews: [] };
    L.pending = { xp: 0, rounds: 0 };
    if (beacon && navigator.sendBeacon) { navigator.sendBeacon("/live/levels/progress", new Blob([JSON.stringify(body)], { type: "application/json" })); return; }
    postJSON("/live/levels/progress", body).catch(() => { L.pending.xp += body.xp; L.pending.rounds += body.rounds; });
  }

  // ---------------------------------------------------------------- input
  function goNext() { const nx = nextLevel(L.worlds, L.levels); if (nx) startLevel(nx.world, nx.level); }
  function onClick(ev) {
    const b = ev.target.closest("[data-wl]"); if (!b) return;
    const a = b.dataset.wl, r = L.rounds[L.i];
    if (a === "close") dialog().close();
    else if (a === "map") { flush(); showMap(); }
    else if (a === "world") showWorld(b.dataset.id);
    else if (a === "level") startLevel(b.dataset.world || L.world, +b.dataset.n);
    else if (a === "next") goNext();
    else if (a === "quiz") startQuiz();
    else if (a === "retry") startLevel(L.lv.world, L.lv.n);
    else if (a === "pick") choose(+b.dataset.i);
    else if (a === "check") check();
    else if (a === "nextround") nextRound();
    else if (a === "say") speak(b.dataset.text || (r && r.card.word) || "");
    else if (a === "say-online") speak(b.dataset.text || (r && r.card.word) || "", "online");
    else if (a === "pl" || a === "pr") pairTap(a, b);
  }
  function onKey(ev) {
    const r = L.rounds[L.i], typing = ev.target && ev.target.id === "wlType";
    if (ev.key === "Escape") return; // the dialog closes itself; XP is flushed on close
    if (ev.key === "Enter") {
      if (ev.target && ev.target.tagName === "BUTTON" && ev.target.closest("#dlgWordLevels") && L.view !== "round") return; // a focused button
      ev.preventDefault(); ev.stopPropagation();
      if (L.view === "round") { if (typing && !L.answered) return check(); if (L.answered) return nextRound(); return; }
      if (L.view === "map") return goNext();
      if (L.view === "study" && L.cards.length) return startQuiz();
      if (L.view === "end") { const p = stage().querySelector(".wl-end .primary"); if (p) p.click(); }
      return;
    }
    if (typing) { ev.stopPropagation(); return; }
    if (L.view !== "round" || !/^[1-9]$/.test(ev.key) || ev.ctrlKey || ev.metaKey || ev.altKey) return;
    ev.preventDefault();
    const k = +ev.key;
    if (r && r.options) choose(k - 1);
    else if (r && r.mode === "pairs") {
      const el = k <= 4 ? stage().querySelectorAll(".wp-tile[data-wl=pl]")[k - 1] : stage().querySelectorAll(".wp-tile[data-wl=pr]")[k - 5];
      if (el) pairTap(el.dataset.wl, el);
    }
  }

  function init() {
    document.addEventListener("click", (ev) => {
      const b = ev.target.closest && ev.target.closest("#mWordLevels, #wordsLevels, [data-wp=levels]"); if (!b) return;
      ev.preventDefault();
      document.querySelectorAll(".menu.open").forEach((m) => m.classList.remove("open"));
      open();
    });
    new MutationObserver(() => { const d = $("dlgWordLevels"); if (d && d.open && recording()) { d.close(); status("Word Levels closed — recording"); } })
      .observe(document.body, { attributes: true, attributeFilter: ["class"] });
    root.addEventListener("pagehide", () => flush(true));
  }
  Object.assign(root.KhordegirWordLevels, { open, close: () => { const d = $("dlgWordLevels"); if (d && d.open) d.close(); } });
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init); else init();
})(typeof window !== "undefined" ? window : globalThis);
