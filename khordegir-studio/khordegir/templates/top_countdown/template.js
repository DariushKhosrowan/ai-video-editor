/* top_countdown — ranked list / top-N countdown (viral-v2).
   mode reveal (one beat per rank): a giant rank numeral slams in with a shake, the item's photo and title land,
     and the ladder on the side flips that rank from "?" to its name — ranks not revealed yet stay hidden, which
     is the open loop that keeps people watching to #1.
   mode list (one beat for all): rows build from #N up to #1; #1 waits a beat (drum-roll) and lands with a glow.
   Fields: items* [{text, sub, image}] in rank order (#1 first), current (rank revealed now; default = last),
   mode, title, reveal_at. Pure function of t. */
Stage.template({
  name: "top_countdown",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("top_countdown needs stage/viral-kit.js");
    const E = VK.EASE;
    const items = VK.items(s.items).slice(0, 10);
    const X = VK.ctx(s, A, { texts: [s.title, ...items.map((i) => i.text)], name: "top_countdown" });
    const N = Math.max(1, items.length);
    const mode = String(s.mode || "reveal");
    const cur = VK.clamp(Number(s.current) || N, 1, N);
    const hash = X.fa ? "#" : "#";
    const rankTxt = (r) => `${hash}${VK.digits(String(r), X.dir)}`;
    const it = items[cur - 1] || { text: "" };
    VK.backdrop(X, mode === "reveal" ? (it.image || s.image) : s.image, { dim: 0.86, blur: 18, zoom: [1.1, 1.16], dur: 12 });

    let head = null;
    if (s.title) { head = VK.div(X.root, { position: "absolute", top: "100px", [X.start]: "120px", font: `900 ${X.fa ? 52 : 48}px/1.2 ${X.display}`, color: "#fff" }, "t-h1"); VK.rich(head, s.title); }

    if (mode === "list") {
      const rowH = Math.min(118, Math.floor(820 / N));
      const box = VK.div(X.root, { position: "absolute", top: (s.title ? 170 : 120) + Math.max(0, (820 - rowH * N) / 2) + "px", [X.start]: "220px", [X.end]: "220px" });
      const rows = items.map((x, i) => {
        const r = VK.div(box, { height: rowH - 14 + "px", marginBottom: "14px", borderRadius: "22px", display: "flex", alignItems: "center", gap: "30px", padding: "0 34px",
          background: i === 0 ? X.accent : "rgba(255,255,255,.07)", border: "2px solid rgba(255,255,255,.10)", color: i === 0 ? "#0B0F17" : "#fff" });
        const b = VK.div(r, { font: `900 ${Math.round(rowH * 0.5)}px/1 ${X.display}`, width: Math.round(rowH * 1.1) + "px", color: i === 0 ? "#0B0F17" : X.accent });
        b.textContent = rankTxt(i + 1);
        const tt = VK.div(r, { flex: "1", font: `800 ${Math.round(rowH * 0.36)}px/1.2 ${X.font}`, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" });
        VK.rich(tt, x.text);
        return r;
      });
      const order = items.map((_, i) => N - 1 - i); // reveal #N first
      const tRow = [];
      order.forEach((idx, k) => { tRow[idx] = 0.5 + k * 0.42 + (idx === 0 ? 0.7 : 0); });
      tRow.forEach((t, i) => X.cue(t, i === 0 ? "boom" : "pop", "rank " + (i + 1)));
      X.cue(tRow[0] - 0.7, "riser-cinematic", "drum roll");
      X.hold(Math.max(X.clock.end + 0.4, tRow[0] + 1.6));
      X.seek((t) => {
        if (head) VK.rise(head, t, 0.1, { dist: 20 });
        rows.forEach((r, i) => {
          const u = VK.rise(r, t, tRow[i], { dist: 50, dur: 0.55, ease: i === 0 ? "outBack" : "outExpo", blur: 6, scale: i === 0 ? 0.08 : 0 });
          if (i === 0) r.style.boxShadow = `0 0 ${(40 + 60 * VK.pulse(t, tRow[0] + 0.2, 0.05, 1.2)).toFixed(0)}px ${X.accent}88`;
          void u;
        });
      });
      return;
    }

    // ---- reveal mode
    const heroW = 1060;
    const hero = VK.div(X.root, { position: "absolute", top: "175px", [X.start]: "110px", width: heroW + "px", height: "820px" });
    const fr = VK.frame(X, hero, it.image || null, { x: 0, y: 70, w: heroW, h: 470, radius: 30 });
    if (!it.image) fr.style.background = `linear-gradient(135deg, ${X.accent}33, rgba(255,255,255,.04))`;
    const rank = VK.div(hero, { position: "absolute", top: "0", [X.start]: "-30px", font: `900 230px/1 ${X.display}`, color: X.accent, textShadow: "0 20px 60px rgba(0,0,0,.6)", direction: "ltr", WebkitTextStroke: "4px rgba(0,0,0,.25)" });
    rank.textContent = rankTxt(cur);
    const ttl = VK.div(hero, { position: "absolute", top: "580px", left: "0", right: "0", font: `900 ${X.fa ? 82 : 78}px/1.15 ${X.display}`, color: "#fff" }, "t-hero");
    const words = VK.words(X, ttl, it.text);
    VK.fit(ttl, { maxH: 200, min: 48 });
    let sub = null;
    if (it.sub) { sub = VK.div(hero, { position: "absolute", top: "690px", left: "0", right: "0", font: `500 ${X.fa ? 38 : 36}px/1.4 ${X.font}`, color: "rgba(248,250,252,.8)" }, "t-body"); VK.rich(sub, it.sub); }

    // ladder
    const lad = VK.div(X.root, { position: "absolute", top: "215px", [X.end]: "110px", width: "560px" });
    const lh = Math.min(96, Math.floor(720 / N));
    const rungs = items.map((x, i) => {
      const r = i + 1;
      const row = VK.div(lad, { height: lh - 12 + "px", marginBottom: "12px", borderRadius: "18px", display: "flex", alignItems: "center", gap: "20px", padding: "0 24px", perspective: "600px",
        background: r === cur ? X.accent : "rgba(255,255,255,.06)", border: `2px solid ${r === cur ? X.accent : "rgba(255,255,255,.10)"}`, color: r === cur ? "#0B0F17" : "#fff" });
      const b = VK.div(row, { font: `900 ${Math.round(lh * 0.42)}px/1 ${X.display}`, width: "84px", color: r === cur ? "#0B0F17" : X.accent, direction: "ltr", textAlign: X.fa ? "right" : "left" });
      b.textContent = rankTxt(r);
      const t1 = VK.div(row, { flex: "1", font: `800 ${Math.round(lh * 0.32)}px/1.2 ${X.font}`, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" });
      const known = r > cur; // ranks below the current were revealed in earlier beats
      if (known || r === cur) VK.rich(t1, x.text); else { t1.textContent = "؟ ؟ ؟"; t1.style.filter = "blur(1.5px)"; t1.style.opacity = ".45"; if (!X.fa) t1.textContent = "? ? ?"; }
      if (r === cur) { t1.dataset.flip = "1"; }
      return { row, t1, r };
    });

    const tR = 0.25;
    const tw = VK.wordTimes(X, words, 0.75, 0.1).map((t) => Math.min(t, 2.4));
    const tLand = (tw[tw.length - 1] || 0.8) + 0.3;
    X.cue(tR, "vine-boom", "rank slam"); X.cue(tLand, "pop", "ladder flip");
    X.hold(Math.max(X.clock.end + 0.4, tLand + 1.4));

    X.seek((t) => {
      if (head) VK.rise(head, t, 0.05, { dist: 20 });
      fr.update(t);
      VK.rise(fr, t, 0.35, { dist: 60, dur: 0.7, scale: 0.05 });
      const v = VK.clamp((t - tR) / 0.24, 0, 1);
      rank.style.opacity = t >= tR ? "1" : "0";
      rank.style.transform = `scale(${VK.lerp(2.6, 1, E.inExpo(v)).toFixed(3)}) rotate(${((1 - v) * -12).toFixed(1)}deg)`;
      const sh = VK.shake(t, tR + 0.22, 0.35, 16, "rank");
      hero.style.transform = `translate3d(${sh.x.toFixed(1)}px,${sh.y.toFixed(1)}px,0)`;
      words.forEach((w, i) => VK.rise(w.el, t, tw[i], { dist: 40, dur: 0.5, blur: 8 }));
      if (sub) VK.rise(sub, t, tLand, { dist: 20 });
      rungs.forEach((g, i) => {
        VK.rise(g.row, t, 0.15 + (N - 1 - i) * 0.06, { dist: 0, dur: 0.4, blur: 4 });
        g.row.style.transform = `translate3d(${(X.sign * -40 * (1 - VK.tw(t, 0.15 + (N - 1 - i) * 0.06, 0.5))).toFixed(1)}px,0,0)`;
        if (g.r === cur) {
          const f = VK.tw(t, tLand, 0.45, "outBack");
          g.t1.style.transform = `rotateX(${((1 - f) * 90).toFixed(1)}deg)`;
          g.t1.style.opacity = E.smooth((t - tLand) / 0.15).toFixed(3);
          g.row.style.boxShadow = `0 0 ${(30 * VK.pulse(t, tLand + 0.2, 0.05, 1)).toFixed(0)}px ${X.accent}`;
        }
      });
    });
  },
});
