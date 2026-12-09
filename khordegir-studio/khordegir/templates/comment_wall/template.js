/* comment_wall — the comment section as a crowd (viral-more): YouTube-style comments scroll up under a fixed
   header (count rolls), then on `highlight_at` the scroll settles on ONE comment which lifts forward (scale,
   accent outline, like-count ticks up) while the rest dims and blurs. Each comment's direction follows its text.
   Fields: comments* [{user, text, likes, time, avatar}], highlight (1-based, default last), highlight_at, count,
   title, image (backdrop). Pure function of t. */
Stage.template({
  name: "comment_wall",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("comment_wall needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const list = VK.items(s.comments).slice(0, 9);
    const X = VK.ctx(s, A, { texts: list.map((c) => c.text).concat([s.title]), name: "comment_wall" });
    const plate = VK.backdrop(X, s.image, { dim: 0.86, blur: 14, dur: 14 });
    const W = 1300, L = 310, PADX = 150;
    const hi = VK.clamp((Number(s.highlight) || list.length) - 1, 0, list.length - 1);
    const view = VK.div(X.root, { position: "absolute", left: (L - PADX) + "px", width: (W + 2 * PADX) + "px", top: "0", bottom: "0", overflow: "hidden",
      maskImage: "linear-gradient(180deg, transparent 0, transparent 170px, #000 290px, #000 870px, transparent 1060px)", WebkitMaskImage: "linear-gradient(180deg, transparent 0, transparent 170px, #000 290px, #000 870px, transparent 1060px)" });
    const col = VK.div(view, { position: "absolute", left: PADX + "px", right: PADX + "px", top: "260px" });
    const ICON_UP = '<svg viewBox="0 0 24 24" width="34" height="34"><path fill="currentColor" d="M18.77 11h-4.23l1.52-4.94C16.38 5.03 15.54 4 14.38 4c-.58 0-1.14.24-1.52.65L7 11H3v10h4h1h9.43c1.06 0 1.98-.67 2.19-1.61l1.34-6C21.23 12.15 20.18 11 18.77 11zM7 20H4v-8h3V20zM19.98 13.17l-1.34 6C18.54 19.65 18.03 20 17.43 20H8v-8.61l5.6-6.06C13.79 5.12 14.08 5 14.38 5c.26 0 .5.11.63.3.07.1.15.26.09.47l-1.52 4.94L13.18 12h1.35h4.23c.41 0 .8.17 1.03.46.13.15.26.4.19.71z"/></svg>';
    const rows = list.map((c, i) => {
      const cdir = VK.dirOf({}, c.text, c.user);
      const r = VK.div(col, { position: "relative", display: "flex", gap: "26px", padding: "26px 34px", marginBottom: "10px", borderRadius: "28px", direction: cdir, transformOrigin: "50% 50%" });
      VK.avatar(X, r, c.user, 78, c.avatar);
      const b = VK.div(r, { flex: "1", minWidth: "0" });
      const top = VK.div(b, { font: `700 28px/1.3 Inter, Vazirmatn, sans-serif`, color: "#F1F1F1", display: "flex", gap: "14px", alignItems: "baseline" });
      const u = VK.div(top, { direction: "ltr", unicodeBidi: "isolate" }, "", "span"); u.textContent = String(c.user || "").startsWith("@") || VK.hasFa(c.user) ? c.user : "@" + c.user;
      if (c.time) { const tm = VK.div(top, { fontWeight: "500", color: "#AAAAAA", fontSize: "25px" }, "", "span"); tm.textContent = VK.hasFa(c.time) ? c.time : VK.digits(c.time, cdir); }
      const tx = VK.div(b, { marginTop: "8px", font: `500 ${cdir === "rtl" ? 38 : 36}px/1.5 ${cdir === "rtl" ? X.font : "Inter, Vazirmatn, sans-serif"}`, color: "#F1F1F1" }); VK.rich(tx, c.text || "");
      VK.fit(tx, { maxH: 175, min: 26 });
      const act = VK.div(b, { marginTop: "12px", display: "flex", alignItems: "center", gap: "18px", font: `600 26px/1 Inter, Vazirmatn, sans-serif`, color: "#AAAAAA" });
      const up = VK.div(act, { width: "34px", height: "34px" }); up.innerHTML = ICON_UP;
      const lk = VK.div(act, { direction: "ltr", minWidth: "80px", textAlign: cdir === "rtl" ? "right" : "left" });
      const down = VK.div(act, { width: "34px", height: "34px", transform: "rotate(180deg)" }); down.innerHTML = ICON_UP;
      VK.div(act, { marginInlineStart: "16px" }, "", "span").textContent = cdir === "rtl" ? "پاسخ" : "Reply";
      const likes = VK.toNum(c.likes || 0), dec = VK.decimalsOf(c.likes);
      const suf = String(c.likes || "").replace(/[\d.,٫٬۰-۹\s]/g, "");
      lk.textContent = c.likes ? VK.digits(String(c.likes), cdir) : "";
      return { r, lk, up, likes, dec, suf, cdir };
    });
    // header
    const head = VK.div(X.root, { position: "absolute", left: L + "px", width: W + "px", top: "70px", display: "flex", alignItems: "center", gap: "28px", direction: X.dir, padding: "0 34px" });
    const cnt = VK.div(head, { font: `900 ${X.fa ? 60 : 56}px/1.1 ${X.display}`, color: "#fff" });
    const total = s.count ? VK.toNum(s.count) : 0;
    const ttl = VK.div(head, { font: `700 ${X.fa ? 40 : 36}px/1.2 ${X.font}`, color: "rgba(248,250,252,.7)" }); VK.rich(ttl, s.title || X.label("Comments", "نظر"));
    // timing: scroll at constant speed, then settle with the highlight centred at y≈540
    const tH = Math.max(1.2, X.at(s.highlight_at, Math.max(2.2, X.clock.end * 0.55)));
    const tops = rows.map((k) => k.r.offsetTop), hs = rows.map((k) => k.r.offsetHeight);
    const target = Math.max(0, tops[hi] + hs[hi] / 2 + 260 - 560);
    const pre = target * 0.82;
    X.cue(0.1, "whoosh-silk", "scroll"); X.cue(tH, "swish", "highlight"); X.cue(tH + 0.5, "ding", "like");
    X.hold(Math.max(X.clock.end + 0.4, tH + 2.2));
    X.seek((t) => {
      plate.update(t);
      const y = t < tH ? pre * (t / tH) : VK.lerp(pre, target, VK.tw(t, tH, 0.8, "outQuint"));
      col.style.transform = `translate3d(0,${(-y).toFixed(1)}px,0)`;
      view.style.opacity = E.smooth(t / 0.3).toFixed(3);
      const uh = VK.tw(t, tH, 0.6, "outBack");
      rows.forEach((k, i) => {
        if (i === hi) {
          k.r.style.transform = `scale(${(1 + 0.12 * uh).toFixed(4)})`;
          k.r.style.background = `rgba(30,32,40,${(0.96 * Math.min(1, uh)).toFixed(3)})`;
          k.r.style.boxShadow = uh > 0 ? `0 0 0 ${(5 * Math.min(1, uh)).toFixed(1)}px ${X.accent}, 0 40px 100px rgba(0,0,0,.6)` : "none";
          k.r.style.zIndex = "2";
          const ul = VK.tw(t, tH + 0.5, 1.2, "outExpo");
          if (k.likes && t >= tH + 0.5) k.lk.textContent = VK.num(k.likes * (1 + 0.08 * ul), k.dec, k.cdir) + k.suf;
          k.up.style.color = t >= tH + 0.5 ? X.accent : "#AAAAAA";
        } else {
          const d = E.smooth((t - tH) / 0.5);
          k.r.style.opacity = (1 - 0.7 * d).toFixed(3);
          k.r.style.filter = d > 0.02 ? `blur(${(d * 5).toFixed(1)}px)` : "";
        }
      });
      if (total) cnt.textContent = VK.num(total * VK.tw(t, 0.1, 1.6, "outExpo"), 0, X.dir);
      head.style.opacity = E.smooth((t - 0.05) / 0.3).toFixed(3);
    });
  },
});
