/* chapter_progress — "you are here" progress beat (viral-v2), a 2–4 s pattern interrupt between chapters.
   Finished chapters fill, the playhead travels into the current chapter with a "you are here" chip, the
   percentage counts up, and the next chapter's name glows faintly (the open loop: what is still coming).
   Fields: current*, chapters (default: the deck's chapters), progress (0–100, default: middle of the current
   chapter), title (override of the current chapter title), label, image. Pure function of t. */
Stage.template({
  name: "chapter_progress",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("chapter_progress needs stage/viral-kit.js");
    const E = VK.EASE;
    const cur0 = Math.max(1, Number(s.current) || 1);
    const ch = VK.chapters(s, cur0).slice(0, 8);
    const X = VK.ctx(s, A, { texts: [s.title, ...ch.map((c) => c.title)], name: "chapter_progress" });
    const N = Math.max(1, ch.length), cur = VK.clamp(cur0, 1, N);
    const pct = s.progress != null ? VK.clamp(VK.toNum(s.progress), 0, 100) : Math.round(((cur - 0.5) / N) * 100);
    const plate = VK.backdrop(X, s.image || (ch[cur - 1] && ch[cur - 1].image), { dim: 0.8, blur: 14, zoom: [1.08, 1.14], dur: 8 });
    const lab = VK.eyebrow(X, X.root, s.label || X.label(`Part ${cur} of ${N}`, `بخش ${VK.digits(String(cur), "rtl")} از ${VK.digits(String(N), "rtl")}`), { position: "absolute", top: "250px", left: "0", right: "0", justifyContent: "center", fontSize: X.fa ? "38px" : "32px" });
    const ttl = VK.div(X.root, { position: "absolute", top: "320px", left: "160px", right: "160px", textAlign: "center", font: `900 ${X.fa ? 100 : 96}px/1.15 ${X.display}`, color: "#fff" }, "t-hero");
    VK.rich(ttl, s.title || (ch[cur - 1] && ch[cur - 1].title) || ""); VK.fit(ttl, { maxW: 1600, maxH: 240, min: 56 });

    const BW = 1500, gap = 14, segW = (BW - gap * (N - 1)) / N, BY = 640;
    const bar = VK.div(X.root, { position: "absolute", top: BY + "px", left: (1920 - BW) / 2 + "px", width: BW + "px", height: "26px", direction: X.dir, display: "flex", gap: gap + "px" });
    const segs = ch.map((c, i) => {
      const sg = VK.div(bar, { position: "relative", width: segW + "px", height: "26px", borderRadius: "13px", background: "rgba(255,255,255,.14)" });
      const f = VK.div(sg, { position: "absolute", top: "0", bottom: "0", [X.start]: "0", width: "100%", borderRadius: "13px", background: i < cur - 1 ? "rgba(248,250,252,.85)" : X.accent, transformOrigin: X.fa ? "100% 50%" : "0 50%", transform: "scaleX(0)" });
      const l = VK.div(sg, { position: "absolute", top: "48px", left: "0", right: "0", textAlign: "center", font: `${i === cur - 1 ? 800 : 600} 28px/1.25 ${X.font}`, color: i === cur - 1 ? X.accent : i === cur ? "rgba(248,250,252,.85)" : X.muted, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" });
      VK.rich(l, c.short || c.title);
      return { sg, f, l, i };
    });
    // playhead: position along the bar in px from the start edge
    const inSeg = VK.clamp((pct / 100) * N - (cur - 1), 0.04, 0.98);
    const headPos = (cur - 1) * (segW + gap) + inSeg * segW;
    const head = VK.div(X.root, { position: "absolute", top: BY - 15 + "px", width: "56px", height: "56px", marginInlineStart: "-28px", borderRadius: "50%", background: "#fff", border: `8px solid ${X.accent}`, boxShadow: `0 0 0 12px ${X.accent}33`, [X.start]: (1920 - BW) / 2 + "px" });
    const here = VK.pill(X, X.root, X.label("YOU ARE HERE", "شما اینجایید"), { size: 28, style: { position: "absolute", top: BY - 98 + "px", [X.start]: (1920 - BW) / 2 + "px", translate: X.fa ? "50% 0" : "-50% 0" } });
    const pc = VK.div(X.root, { position: "absolute", top: BY + 120 + "px", left: "0", right: "0", textAlign: "center", font: `900 64px/1 ${X.display}`, color: "#fff", direction: "ltr" });

    const t0 = 0.35, tH = 0.6, hd = 1.2;
    X.cue(t0, "whoosh", "progress"); X.cue(tH + hd, "ding", "you are here");
    X.hold(Math.max(X.clock.end + 0.3, tH + hd + 1.4));
    X.seek((t) => {
      plate.update(t);
      lab.update(t, 0.05);
      VK.rise(ttl, t, 0.12, { dist: 30, dur: 0.6, blur: 10 });
      bar.style.opacity = E.smooth((t - t0 + 0.2) / 0.3).toFixed(3);
      const hu = VK.tw(t, tH, hd, "inOutCubic");
      const hp = hu * headPos;
      segs.forEach((g) => {
        const segStart = g.i * (segW + gap);
        const k = VK.clamp((hp - segStart) / segW, 0, 1);
        g.f.style.transform = `scaleX(${k.toFixed(4)})`;
        g.l.style.opacity = E.smooth((t - t0 - g.i * 0.06) / 0.3).toFixed(3);
        if (g.i === cur) g.l.style.textShadow = `0 0 ${(18 * (0.5 + 0.5 * Math.sin(t * 4))).toFixed(1)}px ${X.accent}`;
      });
      head.style[X.start] = ((1920 - BW) / 2 + hp).toFixed(1) + "px";
      head.style.opacity = E.smooth((t - tH) / 0.2).toFixed(3);
      here.style[X.start] = ((1920 - BW) / 2 + hp).toFixed(1) + "px";
      const hu2 = VK.tw(t, tH + hd - 0.1, 0.5, "outBack");
      here.style.opacity = E.smooth((t - tH - hd + 0.1) / 0.2).toFixed(3);
      here.style.transform = `translate3d(0,${((1 - hu2) * 20).toFixed(1)}px,0) scale(${(0.8 + 0.2 * hu2).toFixed(3)})`;
      pc.style.opacity = E.smooth((t - tH) / 0.3).toFixed(3);
      pc.textContent = VK.num(Math.round(pct * hu), 0, X.dir) + VK.digits("%", X.dir);
    });
  },
});
