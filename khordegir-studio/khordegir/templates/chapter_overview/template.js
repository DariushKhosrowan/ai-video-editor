/* chapter_overview — table of contents with an active-chapter highlight (viral-v2).
   mode overview : rows land one by one on the words that name them (`reveal_words`, else staggered)
   mode active   : the list is up, a highlight bar travels from the top to `current` (on `current_at`);
                   finished chapters get a ✓ and dim, chapters still to come stay dim — "you are here"
   mode complete : every row ticks ✓ in order, the last one glows (the end of the video)
   Side panel: a photo card that cross-fades to the active chapter's image (or `image`), else a giant numeral.
   Fields: chapters [{title, short, image}] (default: the deck's chapter list), current, mode, title, eyebrow,
   image, reveal_words, current_at. Pure function of t. */
Stage.template({
  name: "chapter_overview",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("chapter_overview needs stage/viral-kit.js");
    const E = VK.EASE;
    const mode = String(s.mode || (s.current ? "active" : "overview"));
    const ch = VK.chapters(s, Number(s.current) || 0).slice(0, 8);
    const X = VK.ctx(s, A, { texts: [s.title, ...ch.map((c) => c.title)], name: "chapter_overview" });
    const N = Math.max(1, ch.length);
    const cur = VK.clamp(Number(s.current) || (mode === "complete" ? N : 0), 0, N);
    VK.backdrop(X, null);

    // header
    const head = VK.div(X.root, { position: "absolute", top: "96px", [X.start]: "120px", width: "980px" });
    const eb = VK.eyebrow(X, head, s.eyebrow || X.label("In this video", "در این ویدیو"));
    const title = VK.div(head, { marginTop: "18px", font: `900 ${X.fa ? 78 : 76}px/1.15 ${X.display}`, color: X.text }, "t-hero");
    VK.rich(title, s.title || X.label("The roadmap", "نقشهٔ راه"));
    VK.fit(title, { maxW: 980, min: 54 });

    // rows
    const avail = 660, rowH = Math.min(146, Math.floor(avail / N)), fs = Math.round(VK.clamp(rowH * 0.38, 34, 54)), top = 300 + Math.round((avail - rowH * N) / 2);
    const list = VK.div(X.root, { position: "absolute", top: top + "px", [X.start]: "120px", width: "980px", height: rowH * N + "px" });
    const bar = VK.div(list, { position: "absolute", [X.start]: "-24px", [X.end]: "-24px", height: rowH - 12 + "px", top: "6px", borderRadius: "22px", background: X.accent, opacity: "0", boxShadow: `0 18px 60px ${X.accent}55` });
    const rows = ch.map((c, i) => {
      const r = VK.div(list, { position: "absolute", top: i * rowH + "px", [X.start]: "0", [X.end]: "0", height: rowH + "px", display: "flex", alignItems: "center", gap: "28px" });
      const badge = VK.div(r, { flex: "0 0 auto", width: rowH - 30 + "px", height: rowH - 30 + "px", borderRadius: "18px", display: "flex", alignItems: "center", justifyContent: "center",
        font: `900 ${Math.round(fs * 0.8)}px/1 ${X.display}`, background: "rgba(255,255,255,.07)", color: X.accent, border: "2px solid rgba(255,255,255,.14)" });
      badge.textContent = VK.pad2(i + 1, X.dir);
      const txt = VK.div(r, { flex: "1 1 auto", minWidth: "0" });
      const tt = VK.div(txt, { font: `800 ${fs}px/1.2 ${X.font}`, color: X.text, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }, "vk-row-title");
      VK.rich(tt, c.title);
      let sub = null;
      if (c.short && rowH >= 96 && c.short !== c.title) { sub = VK.div(txt, { font: `500 ${rowH >= 130 ? 30 : 26}px/1.3 ${X.font}`, color: X.muted, marginTop: "4px", whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }); VK.rich(sub, c.short); }
      const tick = VK.div(r, { flex: "0 0 auto", width: "58px", height: "58px", borderRadius: "50%", background: X.good, color: "#06210f", display: "flex", alignItems: "center", justifyContent: "center", font: `900 36px/1 Inter, sans-serif`, opacity: "0" });
      tick.textContent = "✓";
      const line = VK.div(list, { position: "absolute", top: (i + 1) * rowH - 1 + "px", [X.start]: "0", [X.end]: "0", height: "2px", background: "rgba(255,255,255,.08)", transformOrigin: X.fa ? "100% 50%" : "0 50%" });
      return { r, badge, tt, sub, tick, line, c };
    });

    // side panel (photo card or giant numeral)
    const side = VK.div(X.root, { position: "absolute", top: "150px", [X.end]: "110px", width: "620px", height: "780px" });
    const imgs = ch.map((c) => c.image).filter(Boolean);
    const frames = [];
    const sideSrc = (i) => (ch[i] && ch[i].image) || s.image || null;
    const uniq = [...new Set(ch.map((c, i) => sideSrc(i)).filter(Boolean))];
    uniq.forEach((src) => frames.push({ src, f: VK.frame(X, side, src, { x: 0, y: 0, w: 620, h: 780, radius: 34 }) }));
    let numeral = null, numLbl = null;
    if (!frames.length) {
      numeral = VK.div(side, { position: "absolute", inset: "0", display: "flex", alignItems: "center", justifyContent: "center", font: `900 520px/1 ${X.display}`, color: "transparent", WebkitTextStroke: `6px ${X.accent}` });
    } else {
      numLbl = VK.div(side, { position: "absolute", bottom: "34px", [X.start]: "34px", font: `900 120px/1 ${X.display}`, color: "#fff", textShadow: "0 10px 40px rgba(0,0,0,.6)" });
    }
    void imgs;

    // timing
    const rw = Array.isArray(s.reveal_words) ? s.reveal_words : [];
    const tRow = ch.map((c, i) => X.at(rw[i], null) ?? (0.55 + i * (mode === "overview" ? 0.32 : 0.12)));
    for (let i = 1; i < N; i += 1) tRow[i] = Math.max(tRow[i], tRow[i - 1] + 0.08);
    const listDone = tRow[N - 1] + 0.4;
    const tCur = mode === "active" && cur ? (X.at(s.current_at, null) ?? listDone + 0.15) : Infinity;
    const tTicks = mode === "complete" ? ch.map((c, i) => listDone + 0.2 + i * 0.28) : null;
    rows.forEach((r, i) => X.cue(tRow[i], "pop", "row " + (i + 1)));
    if (isFinite(tCur)) X.cue(tCur, "whoosh", "highlight");
    if (tTicks) tTicks.forEach((t, i) => X.cue(t, i === N - 1 ? "success-chord" : "ding", "tick"));
    X.hold(Math.max(X.clock.end + 0.4, (tTicks ? tTicks[N - 1] : isFinite(tCur) ? tCur + 1.2 : listDone) + 0.6));

    X.seek((t) => {
      eb.update(t, 0.1);
      VK.rise(title, t, 0.2, { dist: 30 });
      const hu = isFinite(tCur) ? VK.tw(t, tCur, 0.75, "outExpo") : 0;
      const pos = isFinite(tCur) ? VK.lerp(0, cur - 1, hu) : 0;
      bar.style.top = (6 + pos * rowH).toFixed(1) + "px";
      bar.style.opacity = isFinite(tCur) ? E.smooth((t - tCur) / 0.2).toFixed(3) : "0";
      rows.forEach((r, i) => {
        const u = VK.rise(r.r, t, tRow[i], { dist: 0, dur: 0.55, blur: 6 });
        r.r.style.transform = `translate3d(${((1 - u) * 60 * X.sign).toFixed(1)}px,0,0)`;
        r.line.style.transform = `scaleX(${VK.tw(t, tRow[i] + 0.1, 0.6, "outQuint").toFixed(3)})`;
        let dimTo = 1, done = false, active = false;
        if (isFinite(tCur)) {
          const k = E.smooth((t - tCur) / 0.5);
          done = i < cur - 1; active = i === cur - 1;
          dimTo = 1 - k * (active ? 0 : done ? 0.55 : 0.4);
          r.tick.style.opacity = done ? k.toFixed(3) : "0";
          r.tick.style.transform = `scale(${done ? E.outBack(k).toFixed(3) : 0})`;
          const near = 1 - VK.clamp(Math.abs(pos - i), 0, 1);
          r.tt.style.color = near > 0.5 ? "#0B0F17" : X.text;
          r.badge.style.color = near > 0.5 ? "#0B0F17" : X.accent;
          r.badge.style.background = near > 0.5 ? "rgba(0,0,0,.12)" : "rgba(255,255,255,.07)";
          if (r.sub) r.sub.style.color = near > 0.5 ? "rgba(11,15,23,.72)" : X.muted;
          r.r.style.scale = (1 + 0.03 * near * hu).toFixed(4);
        } else if (tTicks) {
          const k = VK.tw(t, tTicks[i], 0.35, "outBack");
          r.tick.style.opacity = E.smooth((t - tTicks[i]) / 0.12).toFixed(3);
          r.tick.style.transform = `scale(${k.toFixed(3)})`;
          if (i === N - 1) r.badge.style.background = t >= tTicks[i] ? X.accent : "rgba(255,255,255,.07)", r.badge.style.color = t >= tTicks[i] ? "#0B0F17" : X.accent;
        }
        r.r.style.opacity = (Math.min(parseFloat(r.r.style.opacity) || 0, dimTo)).toFixed(3);
      });
      // side
      const showIdx = isFinite(tCur) && t >= tCur ? cur - 1 : (mode === "complete" ? N - 1 : 0);
      const want = sideSrc(showIdx);
      const su = VK.tw(t, 0.35, 0.9, "outQuint");
      side.style.opacity = E.smooth((t - 0.35) / 0.5).toFixed(3);
      side.style.transform = `translate3d(${((1 - su) * -70 * X.sign).toFixed(1)}px,0,0) rotate(${((1 - su) * 2 * X.sign).toFixed(2)}deg)`;
      frames.forEach((fr) => {
        fr.f.update(t);
        const on = fr.src === want ? 1 : 0;
        const k = isFinite(tCur) ? E.smooth((t - tCur) / 0.6) : 1;
        const base = fr.src === sideSrc(0) ? 1 : 0;
        fr.f.style.opacity = (isFinite(tCur) ? VK.lerp(base, on, k) : (fr.src === want ? 1 : 0)).toFixed(3);
      });
      const n = showIdx + 1;
      if (numeral) { numeral.textContent = VK.pad2(n, X.dir); numeral.style.opacity = su.toFixed(3); }
      if (numLbl) numLbl.textContent = VK.pad2(n, X.dir);
    });
  },
});
