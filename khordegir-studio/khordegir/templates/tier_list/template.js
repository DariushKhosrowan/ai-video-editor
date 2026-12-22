/* tier_list — S/A/B/C/D tier list (viral-more). Rows build in, then each item flies from below into its tier on the
   word that names it (spring + pop) and earlier items in that row make room. Items are photo tiles (with a caption)
   or text chips. Rows read in the deck's direction (the tier letter sits on the start side).
   Fields: items* [{text, tier, image, at}], tiers (letters, default S A B C D), title. Pure function of t. */
Stage.template({
  name: "tier_list",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("tier_list needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const items = VK.items(s.items).slice(0, 14);
    const X = VK.ctx(s, A, { texts: items.map((i) => i.text).concat([s.title]), name: "tier_list" });
    const plate = VK.backdrop(X, null, { glow: true });
    const tiers = (Array.isArray(s.tiers) ? s.tiers : String(s.tiers || "S A B C D").split(/[\s,]+/)).filter(Boolean).slice(0, 6).map(String);
    const COL = ["#FF7F7F", "#FFBF7F", "#FFDF7F", "#FFFF7F", "#BFFF7F", "#7FBFFF"];
    const top = s.title ? 175 : 90, bottom = 1030;
    const rh = Math.min(170, Math.floor((bottom - top - (tiers.length - 1) * 10) / tiers.length));
    let title = null;
    if (s.title) { title = VK.div(X.root, { position: "absolute", top: "52px", left: "0", right: "0", textAlign: "center", font: `900 ${X.fa ? 76 : 72}px/1.15 ${X.display}`, color: "#fff" }, "t-hero"); VK.rich(title, s.title); VK.fit(title, { maxW: 1600, min: 44 }); }
    const board = VK.div(X.root, { position: "absolute", left: "120px", right: "120px", top: top + "px" });
    const rows = tiers.map((tk, i) => {
      const r = VK.div(board, { position: "absolute", left: "0", right: "0", top: i * (rh + 10) + "px", height: rh + "px", display: "flex", direction: X.dir, borderRadius: "18px", overflow: "hidden", background: "rgba(20,24,34,.92)", border: "2px solid rgba(255,255,255,.08)" });
      const lb = VK.div(r, { width: rh * 1.1 + "px", flex: "0 0 auto", background: COL[i % COL.length], display: "flex", alignItems: "center", justifyContent: "center", font: `900 ${Math.round(rh * 0.55)}px/1 Montserrat, Inter, sans-serif`, color: "#111" });
      lb.textContent = tk;
      const lane = VK.div(r, { position: "relative", flex: "1" });
      return { r, lane, n: 0 };
    });
    const TW = Math.round(rh * 1.25);
    const times = [];
    let last = 0.6;
    items.forEach((it, i) => { const t = X.at(it.at, null); last = Math.max(t != null ? t : last + (i ? 0.7 : 0.3), last + (i ? 0.25 : 0)); times.push(last); });
    const tiles = items.map((it, i) => {
      let ti = tiers.findIndex((k) => k.toLowerCase() === String(it.tier || "").toLowerCase());
      if (ti < 0) ti = Math.min(tiers.length - 1, i % tiers.length);
      const row = rows[ti];
      const slot = row.n; row.n += 1;
      const isImg = Boolean(it.image);
      const tl = VK.div(X.root, { position: "absolute", left: "0", top: "0", height: (rh - 22) + "px", borderRadius: "14px", overflow: "hidden", opacity: "0", boxShadow: "0 16px 40px rgba(0,0,0,.55)",
        background: isImg ? "#111" : "rgba(248,250,252,.96)", color: "#0B0F17", display: "flex", alignItems: "center", justifyContent: "center", padding: isImg ? "0" : "0 26px",
        width: isImg ? TW + "px" : "auto", font: `800 ${X.fa ? 34 : 32}px/1.2 ${X.font}`, whiteSpace: "nowrap" });
      if (isImg) {
        VK.img(tl, X.res(it.image));
        if (it.text) { const c = VK.div(tl, { position: "absolute", left: "0", right: "0", bottom: "0", padding: "18px 8px 6px", background: "linear-gradient(transparent, rgba(0,0,0,.85))", color: "#fff", font: `800 ${X.fa ? 22 : 20}px/1.25 ${X.font}`, textAlign: "center" }); VK.rich(c, it.text); }
      } else VK.rich(tl, it.text || "");
      X.cue(times[i], "whoosh", "tile"); X.cue(times[i] + 0.4, "pop", "tile lands");
      return { tl, row, ti, slot, t: times[i] };
    });
    // final x of every tile in its row (reading order from the tier label)
    const bx = VK.rect(board);
    tiles.forEach((k) => { k.w = k.tl.offsetWidth; });
    rows.forEach((row, ri) => {
      let off = rh * 1.1 + 18;
      tiles.filter((k) => k.row === row).sort((a, b) => a.slot - b.slot).forEach((k) => {
        const w = k.w;
        k.x = X.fa ? 120 + (1680 - off - w) : 120 + off;
        k.y = top + ri * (rh + 10) + 11;
        off += w + 14;
      });
    });
    const tLast = times[times.length - 1] || 1;
    X.hold(Math.max(X.clock.end + 0.4, tLast + 1.8));
    X.seek((t) => {
      if (title) VK.rise(title, t, 0.05, { dist: 30 });
      rows.forEach((r, i) => {
        const u = VK.tw(t, 0.1 + i * 0.07, 0.6, "outQuint");
        r.r.style.opacity = E.smooth((t - 0.1 - i * 0.07) / 0.3).toFixed(3);
        r.r.style.transform = `translate3d(${((1 - u) * 80 * X.sign).toFixed(1)}px,0,0)`;
      });
      tiles.forEach((k) => {
        const u = VK.tw(t, k.t, 0.6, "outCubic");
        const sx = 960 - k.w / 2, sy = 1150;
        const x = VK.lerp(sx, k.x, u), y = VK.lerp(sy, k.y, u) - Math.sin(Math.PI * u) * 120;
        const pop = 1 + 0.18 * VK.pulse(t, k.t + 0.6, 0.03, 0.3);
        k.tl.style.opacity = t >= k.t ? "1" : "0";
        k.tl.style.transform = `translate3d(${x.toFixed(1)}px,${y.toFixed(1)}px,0) rotate(${((1 - u) * 14 * X.sign).toFixed(2)}deg) scale(${(pop * (0.8 + 0.2 * u)).toFixed(4)})`;
      });
    });
  },
});
