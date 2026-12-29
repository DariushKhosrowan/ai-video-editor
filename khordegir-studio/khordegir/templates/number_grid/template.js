/* number_grid — the whole numbers 1…N in a grid (viral-v2): the grid rises over a dimmed photo, then on
   `highlight_at` the chosen numbers light up one after another (default: the primes, or your own `numbers`),
   the others fade back, and `strike_at` crosses the unlit numbers out like the sieve of Eratosthenes. A corner
   counter counts the lit cells and lands with the last one (PRINCIPLES #23: it starts at once and never waits on a
   late word). Fields: count (10–100), highlight (primes|list), numbers, highlight_at, strike_at, title, eyebrow,
   caption, caption_at, counter_label, color (accent|danger|good), image. Pure function of t. */
Stage.template({
  name: "number_grid",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("number_grid needs stage/viral-kit.js");
    const E = VK.EASE;
    const n = Math.max(10, Math.min(100, Math.round(VK.toNum(s.count) || 60)));
    const isPrime = (k) => { if (k < 2) return false; for (let d = 2; d * d <= k; d++) if (k % d === 0) return false; return true; };
    const listed = new Set((Array.isArray(s.numbers) ? s.numbers : []).map((v) => Math.round(VK.toNum(v))).filter((v) => v >= 1 && v <= n));
    const lit = (k) => (String(s.highlight || "primes") === "list" && listed.size ? listed.has(k) : isPrime(k));
    const X = VK.ctx(s, A, { texts: [s.title, s.caption, s.eyebrow], name: "number_grid" });
    const col = s.color === "danger" ? X.danger : s.color === "good" ? X.good : X.accent;
    const plate = VK.backdrop(X, s.image, { dim: 0.55, blur: 3, zoom: [1.04, 1.12], pan: [0, -16], dur: 10 });
    const head = VK.div(X.root, { position: "absolute", top: "64px", [X.start]: "120px", maxWidth: "1200px" });
    let eb = null, title = null;
    if (s.eyebrow) eb = VK.eyebrow(X, head, s.eyebrow, { marginBottom: "10px" });
    if (s.title) { title = VK.div(head, { font: `900 ${X.fa ? 64 : 60}px/1.12 ${X.display}`, color: "#fff", textShadow: "0 6px 40px rgba(0,0,0,.85)" }, "t-h1"); VK.rich(title, s.title); VK.fit(title, { maxW: 1200, maxH: 150, min: 36 }); }
    // grid geometry: 10 columns, rows as needed, fitted into the frame under the title
    const cols = 10, rows = Math.ceil(n / cols);
    const gw = 1180, cell = Math.min(Math.floor(gw / cols), Math.floor(640 / rows)), gap = Math.round(cell * 0.12);
    const grid = VK.div(X.root, { position: "absolute", left: `${Math.round((1920 - cols * cell) / 2)}px`, top: `${Math.round(250 + (640 - rows * cell) / 2)}px`, width: `${cols * cell}px`, height: `${rows * cell}px` });
    const tHi = Math.max(0.6, X.at(s.highlight_at, 0.8) || 0.8);
    const litList = [];
    const cells = [];
    for (let k = 1; k <= n; k++) {
      const i = k - 1, cx = (X.fa ? cols - 1 - (i % cols) : i % cols) * cell, cy = Math.floor(i / cols) * cell;
      const box = VK.div(grid, { position: "absolute", left: `${cx + gap / 2}px`, top: `${cy + gap / 2}px`, width: `${cell - gap}px`, height: `${cell - gap}px`, borderRadius: `${Math.round(cell * 0.16)}px`, background: "rgba(10,14,21,.78)", border: "2px solid rgba(255,255,255,.16)", display: "flex", alignItems: "center", justifyContent: "center", font: `800 ${Math.round(cell * 0.42)}px/1 ${X.display}`, color: "#fff", fontVariantNumeric: "tabular-nums", opacity: "0" });
      box.textContent = VK.digits(String(k), X.dir);
      const strike = VK.div(box, { position: "absolute", left: "14%", right: "14%", top: "50%", height: `${Math.max(3, Math.round(cell * 0.06))}px`, background: X.danger, transformOrigin: X.fa ? "100% 50%" : "0 50%", transform: "scaleX(0) rotate(-18deg)", borderRadius: "3px" });
      const on = lit(k);
      if (on) litList.push(k);
      cells.push({ box, strike, on, k, tIn: 0.05 + (i / n) * 0.55 });
    }
    // lit cells cascade over ≤ 1.4 s (never waits on later words), then the counter holds the total
    const step = litList.length > 1 ? Math.min(0.12, 1.4 / (litList.length - 1)) : 0;
    const litT = new Map(litList.map((k, j) => [k, tHi + j * step]));
    const tLast = litList.length ? tHi + (litList.length - 1) * step : tHi;
    litList.forEach((k, j) => { if (j < 6 || j === litList.length - 1) X.cue(tHi + j * step, "pop", String(k)); });
    const tStrike = s.strike_at ? Math.max(tLast + 0.2, X.at(s.strike_at, tLast + 0.6) || tLast + 0.6) : null;
    if (tStrike != null) X.cue(tStrike, "paper-tear", "sieve");
    const ctr = VK.div(X.root, { position: "absolute", top: "64px", [X.end]: "110px", textAlign: "center", padding: "14px 30px", borderRadius: "20px", background: "rgba(8,12,20,.8)", border: `3px solid ${col}` });
    const cn = VK.div(ctr, { font: `900 92px/1 ${X.display}`, color: col, fontVariantNumeric: "tabular-nums" });
    const cl = VK.div(ctr, { font: `700 24px/1.2 ${X.font}`, color: X.muted, marginTop: "6px", letterSpacing: X.fa ? "0" : ".12em", textTransform: X.fa ? "none" : "uppercase" });
    cl.textContent = s.counter_label || X.label("primes", "عدد اول");
    let cap = null;
    const tCap = s.caption ? Math.max(tLast + 0.4, X.at(s.caption_at, tLast + 0.6) || tLast + 0.6) : tLast;
    if (s.caption) { cap = VK.div(X.root, { position: "absolute", left: "200px", right: "200px", bottom: "46px", textAlign: "center", font: `800 ${X.fa ? 44 : 42}px/1.3 ${X.font}`, color: "#fff", textShadow: "0 4px 30px rgba(0,0,0,.9)" }, "t-h1"); VK.rich(cap, s.caption); VK.fit(cap, { maxW: 1500, maxH: 120, min: 28 }); }
    X.hold(Math.max(X.clock.end + 0.4, tCap + 1.4, (tStrike || 0) + 1.2));
    X.seek((t) => {
      plate.update(t);
      if (eb) eb.update(t, 0.05);
      if (title) VK.rise(title, t, 0.1);
      let count = 0;
      cells.forEach((c) => {
        const a = VK.tw(t, c.tIn, 0.35, "outQuint");
        let o = E.smooth((t - c.tIn) / 0.25), sc = 0.86 + 0.14 * a;
        if (t >= tHi) {
          if (c.on) {
            const tl = litT.get(c.k), u = VK.tw(t, tl, 0.4, "outBack");
            if (t >= tl) { count += 1; c.box.style.background = col; c.box.style.color = "#0b0f17"; c.box.style.borderColor = col; c.box.style.boxShadow = `0 0 ${Math.round(18 + 10 * Math.sin((t - tl) * 3) ** 2)}px ${col}`; sc = 1 + 0.12 * (1 - u) * (u > 0 ? 1 : 0) + 0.04 * u; }
            else { c.box.style.background = "rgba(10,14,21,.78)"; c.box.style.color = "#fff"; c.box.style.borderColor = "rgba(255,255,255,.16)"; c.box.style.boxShadow = "none"; }
          } else { o *= 1 - 0.55 * E.smooth((t - tHi) / 0.5); }
        } else { c.box.style.background = "rgba(10,14,21,.78)"; c.box.style.color = "#fff"; c.box.style.borderColor = "rgba(255,255,255,.16)"; c.box.style.boxShadow = "none"; }
        c.box.style.opacity = o.toFixed(3);
        c.box.style.transform = `scale(${sc.toFixed(3)})`;
        const su = tStrike != null && !c.on ? VK.tw(t, tStrike + ((c.k * 7) % 11) * 0.03, 0.3, "outExpo") : 0;
        c.strike.style.transform = `scaleX(${su.toFixed(3)}) rotate(-18deg)`;
      });
      cn.textContent = VK.digits(String(count), X.dir);
      ctr.style.opacity = E.smooth((t - 0.15) / 0.3).toFixed(3);
      if (cap) VK.rise(cap, t, tCap);
    });
  },
});
