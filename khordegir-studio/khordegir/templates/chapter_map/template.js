/* chapter_map — the video's roadmap as ONE board that the edit keeps returning to (viral-v1).
   All chapters sit as photo cards on a winding path. The camera flies over the board:
   mode "overview" : the board builds — path draws, cards pop in on the narration words that name them
                     (`reveal_words`, else evenly) — the "here's the plan" beat of the intro
   mode "enter"    : opens zoomed out on the whole board; finished chapters get a check and dim, the path fills
                     up to the current node, then the camera flies INTO the current card, which becomes the
                     full-frame chapter title card (prefix + number, title, subtitle, CHAPTER n / N scrubber)
   mode "complete" : opens on the last card, pulls back to the whole board, every node ticks done; optional
                     `next` ghost node ("next episode") lights up at the end of the path
   Fields: chapters[{title, short, image, subtitle}] (default: the deck's chapter_title list, injected by the
   loader as _chapters), current (1-based), mode, prefix, title/subtitle (override the entered card),
   image (entered card background), eyebrow, caption, next, fly_at (word or seconds).
   Pure function of t; no randomness. */
Stage.template({
  name: "chapter_map",
  build(s, A) {
    const S = Stage;
    const accent = A.color("accent"), danger = A.color("danger");
    const clock = S.sayClock ? S.sayClock(s) : { t: (n, f) => f, end: 5 };
    const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
    const smooth = (u) => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };
    const smoother = (u) => { u = clamp(u, 0, 1); return u * u * u * (u * (u * 6 - 15) + 10); };
    const back = (u) => { u = clamp(u, 0, 1); const c1 = 1.5, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); };
    const res = (p) => (p && typeof A.resolveUrl === "function" ? A.resolveUrl(p) : p);
    const mode = String(s.mode || (s.current ? "enter" : "overview"));
    // Chapter list, most specific first: the slide's own `chapters`, the deck list the loader injects
    // (`_chapters`, project.py / editor / live), a host-provided `Stage._deckChapters`, else synthesized.
    // Never trust the list to be long enough for `current` (fix 2026-12-08: a host that did not inject
    // `_chapters` — the Node studio preview, OBS stage — crashed with "Cannot read properties of undefined").
    const pick = (a) => (Array.isArray(a) ? a.filter((c) => c != null && c !== "") : []);
    let chapters = pick(s.chapters);
    if (!chapters.length) chapters = pick(s._chapters);
    if (!chapters.length) chapters = pick(S._deckChapters);
    chapters = chapters.map((c) => (typeof c === "object" ? Object.assign({}, c) : { title: String(c) }));
    const want = Math.max(Number(s.current) || 0, mode === "enter" ? 1 : 0);
    while (chapters.length < want) chapters.push({ title: chapters.length + 1 === want && s.title ? String(s.title) : `${String(s.prefix || "Chapter")} ${chapters.length + 1}` });
    if (!chapters.length) chapters.push({ title: String(s.title || s.caption || "Chapter 1") });
    const N = Math.max(1, chapters.length);
    const cur = clamp(Number(s.current) || (mode === "complete" ? N : 1), 1, N);

    // tile pictures: a tile's own `image`, else the matching deck chapter's picture (the loader fills it; this is
    // the fallback for hosts without the loader): same title words → "PART n" → position (deck minus the hook)
    const deck = pick(s._chapters).map((c) => (typeof c === "object" ? c : { title: String(c) }));
    const words = (x) => String(x || "").toLowerCase().replace(/^(part|chapter|force)\s*\d+\s*[·:—-]\s*/i, "").replace(/[^a-z0-9\u0600-\u06ff ]+/g, " ").split(/\s+/).filter((w) => w.length > 2 && !/^(the|and|how|what|who)$/.test(w));
    chapters.forEach((c, i) => {
      if (c.image || !deck.length) return;
      const tw = words(c.title || c.short);
      let hit = deck.find((d) => { const dw = words(d.title).concat(words(d.short)); return tw.length && tw.filter((w) => dw.includes(w)).length / tw.length >= 0.5; });
      if (!hit) hit = deck.find((d) => new RegExp(`^(part|chapter)\\s*${i + 1}\\b`, "i").test(String(d.title || "")));
      if (!hit) hit = deck[i + Math.max(0, deck.length - chapters.length)];
      if (hit && hit.image) c.image = hit.image;
    });

    if (mode === "overview") {
      // the roadmap as a wall of big photo tiles (fix 2026-12-17: seven tiny empty dark tiles read as broken):
      // backdrop photo, title, then one tile per chapter — full-bleed photo, dark gradient, PART n + title —
      // revealed one by one on real time (first tile <= 0.3 s, all landed by ~2 s; no-stall rule, S.settleAt)
      const ov = A.el("div", "cm-root cm-overview fullbleed", A.root, { position: "absolute", inset: "0", overflow: "hidden", background: "#070a12", direction: "ltr", fontFamily: "Inter,Montserrat,Vazirmatn,sans-serif" });
      ov.setAttribute("data-cine-keep", "1");
      let bgIm = null;
      const bgSrc = s.image || (chapters.find((c) => c.image) || {}).image;
      const bgDim = s.dim != null && isFinite(+s.dim) ? clamp(+s.dim, 0, 0.95) : 0.55;
      if (bgSrc) { bgIm = document.createElement("img"); bgIm.src = res(bgSrc); bgIm.alt = ""; Object.assign(bgIm.style, { position: "absolute", inset: "0", width: "100%", height: "100%", objectFit: "cover", filter: `blur(3px) brightness(${(1 - bgDim).toFixed(2)})`, transformOrigin: "50% 45%" }); bgIm.onerror = () => bgIm.remove(); ov.appendChild(bgIm); if (S._imgs) S._imgs.push(bgIm); }
      A.el("div", "", ov, { position: "absolute", inset: "0", background: "linear-gradient(180deg,rgba(5,8,14,.55) 0%,rgba(5,8,14,.2) 40%,rgba(5,8,14,.6) 100%)" });
      const head = A.el("div", "t-hero", ov, { position: "absolute", left: "100px", right: "100px", top: "70px", font: "900 72px/1.05 Montserrat,Vazirmatn,sans-serif", color: "#F8FAFC", textShadow: "0 6px 34px rgba(0,0,0,.75)", opacity: 0 });
      head.innerHTML = S.rich(s.title || s.eyebrow || "The *story*");
      const perRow = N <= 4 ? N : Math.ceil(N / 2), rows = N <= 4 ? 1 : 2, gap = 28;
      const TW = Math.min(520, Math.floor((1920 - 200 - gap * (perRow - 1)) / perRow)), TH = Math.round(TW * 0.62);
      const top0 = rows === 1 ? 330 : 220, tiles = [];
      chapters.forEach((c, i) => {
        const r = i < perRow ? 0 : 1, inRow = r ? N - perRow : Math.min(N, perRow), k = r ? i - perRow : i;
        const rowW = inRow * TW + (inRow - 1) * gap, x = (1920 - rowW) / 2 + k * (TW + gap), y = top0 + r * (TH + gap + 6);
        const n = A.el("div", "cm-tile", ov, { position: "absolute", left: x + "px", top: y + "px", width: TW + "px", height: TH + "px", borderRadius: "20px", overflow: "hidden", background: "#0d1422", boxShadow: "0 26px 70px rgba(0,0,0,.6)", border: "3px solid rgba(248,250,252,.18)", opacity: 0 });
        if (c.image) { const im = document.createElement("img"); im.src = res(c.image); im.alt = ""; Object.assign(im.style, { position: "absolute", inset: "0", width: "100%", height: "100%", objectFit: "cover" }); im.onerror = () => im.remove(); n.appendChild(im); if (S._imgs) S._imgs.push(im); }
        A.el("div", "", n, { position: "absolute", inset: "0", background: "linear-gradient(0deg,rgba(5,8,14,.94) 6%,rgba(5,8,14,.55) 45%,rgba(5,8,14,.05) 80%)" });
        const lab = A.el("div", "t-label", n, { position: "absolute", left: "22px", bottom: Math.round(TH * 0.36) + "px", font: "900 24px/1 Inter,sans-serif", letterSpacing: ".18em", color: "#0B1220", background: accent, padding: "7px 11px", borderRadius: "6px" });
        lab.textContent = `${String(s.prefix || "PART").toUpperCase()} ${i + 1}`;
        const tt = A.el("div", "t-h2", n, { position: "absolute", left: "22px", right: "18px", bottom: "18px", font: `800 ${TW >= 400 ? 38 : 32}px/1.1 Inter,Montserrat,sans-serif`, color: "#F8FAFC", textShadow: "0 3px 16px rgba(0,0,0,.8)" });
        tt.innerHTML = S.rich(String((S.visibleLabel ? S.visibleLabel(c.short && !c.title ? c.short : (c.title || c.short || ""), s) : (c.title || c.short || "")) || `Part ${i + 1}`).replace(/^(FORCE|PART|CHAPTER)\s*\d+\s*[·:—-]\s*/i, ""));
        tiles.push({ n, at: Math.min(0.3, 0.15) + 0.2 * i });
      });
      const capO = s.caption ? A.el("div", "t-h1", ov, { position: "absolute", left: "100px", right: "100px", bottom: "60px", font: "900 50px/1.12 Montserrat,Vazirmatn,sans-serif", color: "#F8FAFC", textShadow: "0 4px 30px rgba(0,0,0,.8)", opacity: 0 }) : null;
      if (capO) capO.innerHTML = S.rich(s.caption);
      const tEnd = (tiles.length ? tiles[tiles.length - 1].at : 0) + 0.5;
      if (S.settleAt) S.settleAt(tEnd + 0.1);
      S.onSeek((t) => {
        if (bgIm) bgIm.style.transform = `scale(${(1.04 + 0.05 * smoother(t / Math.max(4, clock.end + 1))).toFixed(4)})`;
        const hq = smooth((t - 0.05) / 0.4); head.style.opacity = hq.toFixed(3); head.style.transform = `translateY(${((1 - hq) * 24).toFixed(1)}px)`;
        tiles.forEach((o) => { const q = back((t - o.at) / 0.45); o.n.style.opacity = Math.min(1, Math.max(0, q) * 2).toFixed(3); o.n.style.transform = `translateY(${((1 - Math.max(0, Math.min(1, q))) * 40).toFixed(1)}px) scale(${(0.86 + 0.14 * Math.max(0, q)).toFixed(3)})`; });
        if (capO) { const q = smooth((t - tEnd) / 0.5); capO.style.opacity = q.toFixed(3); }
      });
      if (S.fx && S.fx.cue) tiles.forEach((o) => S.fx.cue(o.at + 0.05, "pop", "map tile"));
      S.tl.to({}, { duration: Math.max(3, clock.end + 0.6, tEnd + 0.8) }, 0);
      return;
    }

    const root = A.el("div", "cm-root fullbleed", A.root, { position: "absolute", inset: "0", overflow: "hidden", background: "radial-gradient(ellipse at 50% 40%,#162033 0%,#070a12 70%)", direction: "ltr", fontFamily: "Inter,Montserrat,Vazirmatn,sans-serif" });
    root.setAttribute("data-cine-keep", "1");
    // faint grid = the "board"
    const world = A.el("div", "cm-world", root, { position: "absolute", left: "0", top: "0", width: "1920px", height: "1080px", transformOrigin: "0 0" });
    A.el("div", "", world, { position: "absolute", inset: "-400px", backgroundImage: "linear-gradient(rgba(248,250,252,.05) 2px,transparent 2px),linear-gradient(90deg,rgba(248,250,252,.05) 2px,transparent 2px)", backgroundSize: "80px 80px" });

    // node positions: a gentle zig-zag path across the board (+ a ghost "next" node)
    const hasNext = mode === "complete" && s.next;
    const M = N + (hasNext ? 1 : 0);
    const CW = 340, CH = 220;
    const xs = (i) => 300 + (M === 1 ? 660 : (1320 * i) / (M - 1));
    const ys = (i) => (i % 2 ? 690 : 400);
    const pts = Array.from({ length: M }, (_, i) => ({ x: xs(i), y: ys(i) }));
    const NS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("width", "1920"); svg.setAttribute("height", "1080");
    Object.assign(svg.style, { position: "absolute", left: "0", top: "0", overflow: "visible" });
    let d = `M ${pts[0].x} ${pts[0].y}`;
    for (let i = 1; i < M; i += 1) { const a = pts[i - 1], b = pts[i], mx = (a.x + b.x) / 2; d += ` C ${mx} ${a.y}, ${mx} ${b.y}, ${b.x} ${b.y}`; }
    const mkPath = (stroke, w, dash) => { const p = document.createElementNS(NS, "path"); p.setAttribute("d", d); p.setAttribute("fill", "none"); p.setAttribute("stroke", stroke); p.setAttribute("stroke-width", w); p.setAttribute("stroke-linecap", "round"); if (dash) p.setAttribute("stroke-dasharray", dash); svg.appendChild(p); return p; };
    const base = mkPath("rgba(248,250,252,.22)", 8, "2 22");
    const fill = mkPath(accent, 10);
    world.appendChild(svg);
    let L = 1; try { L = fill.getTotalLength() || 1; } catch (e) { L = 1; }
    fill.setAttribute("stroke-dasharray", `${L} ${L}`);
    const segFrac = (k) => (M <= 1 ? 1 : clamp(k / (M - 1), 0, 1)); // path share up to node k (0-based)

    const nodes = [];
    for (let i = 0; i < M; i += 1) {
      const ghost = i >= N;
      const c = ghost ? { title: String(s.next), short: String(s.next) } : (chapters[i] || {});
      const p = pts[i];
      const n = A.el("div", "cm-node", world, { position: "absolute", left: (p.x - CW / 2) + "px", top: (p.y - CH / 2) + "px", width: CW + "px", height: CH + "px", borderRadius: "18px", overflow: "hidden",
        background: "#0d1422", boxShadow: "0 24px 60px rgba(0,0,0,.6)", border: ghost ? "3px dashed rgba(248,250,252,.45)" : "3px solid rgba(248,250,252,.14)", transformOrigin: "50% 50%" });
      if (c.image && !ghost) {
        const im = document.createElement("img"); im.src = res(c.image); im.alt = "";
        Object.assign(im.style, { position: "absolute", inset: "0", width: "100%", height: "100%", objectFit: "cover" });
        im.onerror = () => im.remove(); n.appendChild(im); if (S._imgs) S._imgs.push(im);
      }
      A.el("div", "", n, { position: "absolute", inset: "0", background: "linear-gradient(0deg,rgba(5,8,14,.92) 8%,rgba(5,8,14,.35) 70%)" });
      const num = A.el("div", "", n, { position: "absolute", left: "16px", top: "12px", font: "900 34px/1 Montserrat,sans-serif", color: accent });
      num.textContent = ghost ? "NEXT" : String(i + 1).padStart(2, "0");
      const tt = A.el("div", "", n, { position: "absolute", left: "16px", right: "14px", bottom: "14px", font: "800 25px/1.12 Inter,Montserrat,sans-serif", color: "#F8FAFC" });
      tt.innerHTML = S.rich(String((S.visibleLabel ? S.visibleLabel(c.short || c.title || "", s) : (c.short || c.title || "")) || (ghost ? "" : `Chapter ${i + 1}`)).replace(/^(FORCE|PART|CHAPTER)\s*\d+\s*[·:—-]\s*/i, ""));
      const chk = A.el("div", "", n, { position: "absolute", right: "12px", top: "10px", width: "46px", height: "46px", borderRadius: "50%", background: "#22C55E", color: "#06210f", font: "900 30px/46px Inter,sans-serif", textAlign: "center", opacity: 0 });
      chk.textContent = "✓";
      nodes.push({ n, chk, ghost, p, i });
    }
    const eb = A.el("div", "t-eyebrow", root, { position: "absolute", left: "120px", top: "84px", font: "800 26px/1 Inter,sans-serif", letterSpacing: ".24em", color: accent, opacity: 0 });
    eb.textContent = String(s.eyebrow || (mode === "complete" ? "THE FULL PICTURE" : "THE ROADMAP")).toUpperCase();
    const cap = s.caption ? A.el("div", "t-h1", root, { position: "absolute", left: "120px", right: "120px", bottom: "92px", font: "900 58px/1.12 Montserrat,Vazirmatn,sans-serif", color: "#F8FAFC", textShadow: "0 4px 30px rgba(0,0,0,.8)", opacity: 0 }) : null;
    if (cap) cap.innerHTML = S.rich(s.caption);

    // the entered chapter's title card (full frame, built once, revealed through the fly-in)
    let card = null;
    if (mode === "enter") {
      const ch = chapters[cur - 1] || {};
      card = A.el("div", "cm-card", root, { position: "absolute", inset: "0", opacity: 0, overflow: "hidden" });
      const img = s.image || ch.image;
      let im = null;
      if (img) { im = document.createElement("img"); im.src = res(img); im.alt = ""; Object.assign(im.style, { position: "absolute", inset: "0", width: "100%", height: "100%", objectFit: "cover", transformOrigin: "60% 45%" }); im.onerror = () => im.remove(); card.appendChild(im); if (S._imgs) S._imgs.push(im); }
      A.el("div", "", card, { position: "absolute", inset: "0", background: "linear-gradient(90deg,rgba(5,8,14,.9) 0%,rgba(5,8,14,.62) 52%,rgba(5,8,14,.25) 100%)" });
      const big = A.el("div", "", card, { position: "absolute", right: "6%", top: "50%", transform: "translateY(-50%)", font: "900 560px/0.8 Anton,'Bebas Neue',Montserrat,sans-serif", color: "transparent", WebkitTextStroke: "2px rgba(245,183,0,.24)" });
      big.textContent = String(s.number || cur).padStart(2, "0"); // = the eyebrow number (was `current`: "FORCE 01" over a giant "02")
      const box = A.el("div", "", card, { position: "absolute", left: "128px", right: "640px", top: "50%", transform: "translateY(-55%)" });
      const pre = A.el("div", "t-eyebrow", box, { font: "800 30px/1 Inter,sans-serif", letterSpacing: ".24em", color: accent, marginBottom: "26px" });
      pre.textContent = `${String(s.prefix || "CHAPTER").toUpperCase()} ${String(s.number || cur).padStart(2, "0")}`;
      const h = A.el("div", "t-hero", box, { font: "900 104px/1.02 Montserrat,Vazirmatn,sans-serif", color: "#F8FAFC", letterSpacing: "-.015em", textShadow: "0 6px 40px rgba(0,0,0,.6)" });
      h.innerHTML = S.rich(s.title || ch.title || "");
      let sub = null;
      if (s.subtitle || ch.subtitle) { sub = A.el("div", "t-body", box, { font: "600 38px/1.3 Inter,sans-serif", color: "rgba(248,250,252,.86)", marginTop: "28px" }); sub.innerHTML = S.rich(s.subtitle || ch.subtitle); }
      const sc = A.el("div", "", card, { position: "absolute", left: "128px", right: "128px", bottom: "120px" });
      const lab = A.el("div", "", sc, { font: "800 26px/1 Inter,sans-serif", letterSpacing: ".2em", color: "#F8FAFC", marginBottom: "16px" });
      lab.innerHTML = `CHAPTER <span style="color:${accent}">${cur}</span> / ${N}`;
      const bar = A.el("div", "", sc, { display: "flex", gap: "8px", height: "8px" });
      let curFill = null;
      for (let i = 1; i <= N; i += 1) { const g = A.el("div", "", bar, { flex: "1", background: "rgba(248,250,252,.28)", borderRadius: "2px", overflow: "hidden" }); const f = A.el("div", "", g, { height: "100%", background: "#E0242F", transformOrigin: "0 50%", transform: `scaleX(${i < cur ? 1 : 0})` }); if (i === cur) curFill = f; }
      card._parts = { im, pre, h, sub, curFill };
    }

    // camera: world transform so that board point (cx,cy) sits at frame centre with zoom z
    const camCss = (cx, cy, z) => `translate(${(960 - cx * z).toFixed(2)}px,${(540 - cy * z).toFixed(2)}px) scale(${z.toFixed(4)})`;
    const lerp = (a, b, u) => a + (b - a) * u;
    const logLerp = (a, b, u) => Math.exp(Math.log(a) + (Math.log(b) - Math.log(a)) * u);
    const full = { x: 960, y: 545, z: M > 5 ? 0.9 : 1 };
    const flyW = s.fly_at;
    const tFly = typeof flyW === "number" ? flyW : (flyW ? (clock.t(String(flyW), 1.6) ?? 1.6) : Math.min(1.9, Math.max(1.2, clock.end * 0.25)));
    const tRev = (s.reveal_words || []).map((w, i) => clock.t(String(w), null));
    const evenly = (i) => 0.4 + (Math.max(1.2, clock.end - 1.2) * i) / Math.max(1, N);
    const zNode = 1920 / (CW * 0.98);
    const total = Math.max(3, clock.end + 0.6);

    S.onSeek((t) => {
      let cam = full;
      if (mode === "overview") {
        const u = smoother(t / total);
        cam = { x: lerp(960, 990, u), y: 545, z: lerp(1.1, 1.02, u) * full.z };
        const pf = smooth((t - 0.2) / Math.max(1.5, clock.end - 0.6));
        fill.setAttribute("stroke-dashoffset", (L * (1 - pf * 0.0)).toFixed(1));
        base.style.opacity = smooth(t / 0.6).toFixed(3);
        nodes.forEach((o) => {
          const at = tRev[o.i] != null ? tRev[o.i] - 0.15 : evenly(o.i);
          const q = back((t - at) / 0.45);
          o.n.style.opacity = Math.min(1, Math.max(0, q) * 2).toFixed(3);
          o.n.style.transform = `scale(${(0.6 + 0.4 * Math.max(0, q)).toFixed(3)})`;
        });
      } else if (mode === "enter") {
        const done = cur - 1;
        // 0 → tFly: hold wide; checks tick on finished nodes; path fills up to the current node
        nodes.forEach((o) => {
          const isDone = o.i < done, isCur = o.i === done;
          o.n.style.opacity = "1";
          const ct = 0.25 + 0.18 * o.i;
          const q = isDone ? back((t - ct) / 0.35) : 0;
          o.chk.style.opacity = Math.min(1, Math.max(0, q) * 2).toFixed(3);
          o.chk.style.transform = `scale(${Math.max(0, q).toFixed(3)})`;
          o.n.style.filter = isDone ? `grayscale(${(0.85 * smooth((t - ct) / 0.4)).toFixed(3)}) brightness(${(1 - 0.35 * smooth((t - ct) / 0.4)).toFixed(3)})` : "none";
          const pulse = isCur ? 1 + 0.06 * Math.sin(clamp((t - 0.6) / 0.5, 0, 1) * Math.PI) : 1;
          o.n.style.transform = `scale(${pulse.toFixed(4)})`;
          o.n.style.borderColor = isCur ? accent : "rgba(248,250,252,.14)";
        });
        const pf = segFrac(Math.max(0, done - 1)) + (segFrac(done) - segFrac(Math.max(0, done - 1))) * smooth((t - 0.5) / 0.7);
        fill.setAttribute("stroke-dashoffset", (L * (1 - (done === 0 ? 0 : pf))).toFixed(1));
        const u = smoother((t - tFly) / 1.0);
        const tgt = pts[Math.min(done, pts.length - 1)] || full;
        cam = { x: lerp(full.x, tgt.x, u), y: lerp(full.y, tgt.y, u), z: logLerp(full.z, zNode, u) };
        // the node's photo becomes the full-frame card while the camera lands
        const k = smooth((t - tFly - 0.65) / 0.4);
        if (!card) return;
        card.style.opacity = k.toFixed(3);
        const P = card._parts || {};
        if (P.im) P.im.style.transform = `scale(${(1.08 + 0.05 * smoother((t - tFly) / Math.max(2, total - tFly))).toFixed(4)})`;
        const tx = (e, d0) => { if (!e) return; const q = smooth((t - tFly - 0.8 - d0) / 0.5); e.style.opacity = q.toFixed(3); e.style.transform = `translateY(${((1 - q) * 28).toFixed(1)}px)`; };
        tx(P.pre, 0); tx(P.h, 0.12); tx(P.sub, 0.3);
        if (P.curFill) P.curFill.style.transform = `scaleX(${smoother((t - tFly - 1.0) / Math.max(1.2, total - tFly - 1.6)).toFixed(4)})`;
        eb.style.opacity = (smooth(t / 0.4) * (1 - smooth((t - tFly) / 0.4))).toFixed(3);
      } else { // complete
        const u = smoother(t / 1.4);
        const last = pts[Math.min(N, pts.length) - 1] || full;
        cam = { x: lerp(last.x, full.x, u), y: lerp(last.y, full.y, u), z: logLerp(2.2, full.z, u) };
        nodes.forEach((o) => {
          if (o.ghost) {
            const q = back((t - (1.4 + 0.22 * N + 0.3)) / 0.5);
            o.n.style.opacity = Math.min(1, Math.max(0, q) * 2).toFixed(3); o.n.style.transform = `scale(${(0.7 + 0.3 * Math.max(0, q)).toFixed(3)})`;
            o.n.style.borderColor = accent; return;
          }
          const ct = 1.0 + 0.22 * o.i;
          const q = back((t - ct) / 0.35);
          o.chk.style.opacity = Math.min(1, Math.max(0, q) * 2).toFixed(3); o.chk.style.transform = `scale(${Math.max(0, q).toFixed(3)})`;
          o.n.style.opacity = "1";
        });
        fill.setAttribute("stroke-dashoffset", (L * (1 - segFrac(N - 1) * smooth((t - 0.9) / (0.22 * N + 0.2)) - (hasNext ? (1 - segFrac(N - 1)) * smooth((t - 1.4 - 0.22 * N) / 0.5) : 0))).toFixed(1));
        eb.style.opacity = smooth((t - 1.0) / 0.5).toFixed(3);
      }
      world.style.transform = camCss(cam.x, cam.y, cam.z);
      if (cap) { const at = s.caption_at ? (clock.t(String(s.caption_at), 1.2) ?? 1.2) : (mode === "overview" ? 0.6 : 1.8); const q = smooth((t - at) / 0.5); cap.style.opacity = q.toFixed(3); cap.style.transform = `translateY(${((1 - q) * 24).toFixed(1)}px)`; }
    });
    if (S.fx && S.fx.cue) {
      if (mode === "overview") nodes.forEach((o) => S.fx.cue(tRev[o.i] != null ? tRev[o.i] - 0.1 : evenly(o.i), "pop", "map node"));
      if (mode === "enter") { for (let i = 0; i < cur - 1; i += 1) S.fx.cue(0.25 + 0.18 * i + 0.1, "ding", "chapter done"); S.fx.cue(tFly - 0.1, "whoosh", "fly into chapter"); S.fx.cue(tFly + 0.85, "boom", "chapter title lands"); }
      if (mode === "complete") { S.fx.cue(0.1, "swoosh-reverse", "pull back to the map"); for (let i = 0; i < N; i += 1) S.fx.cue(1.0 + 0.22 * i + 0.1, "ding", "chapter done"); }
    }
    S.tl.to({}, { duration: total }, 0);
  },
});
