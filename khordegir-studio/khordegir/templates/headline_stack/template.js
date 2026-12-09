/* headline_stack — newspaper clippings pile up on the desk, one per narration word (viral-more).
   Each clipping drops in rotated (seeded), slams with a paper hit, the earlier ones dim and sink; the *starred*
   words of the newest headline get a marker sweep. Optional closing banner (`title` on `title_at`).
   Fields: items* [{outlet, date, headline, sub, image, at}], eyebrow, title, title_at, image (desk photo).
   Pure function of t; RTL-first (Persian headlines read right-to-left, dates keep their own digits). */
Stage.template({
  name: "headline_stack",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("headline_stack needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const items = VK.items(s.items).slice(0, 5).map((it) => Object.assign({ headline: it.headline || it.text }, it));
    const X = VK.ctx(s, A, { texts: items.map((i) => i.headline).concat([s.title]), name: "headline_stack" });
    const plate = VK.backdrop(X, s.image, { dim: 0.7, blur: 3, zoom: [1.02, 1.08], dur: 14 });
    const desk = VK.div(X.root, { position: "absolute", inset: "0" });
    let eb = null;
    if (s.eyebrow) eb = VK.eyebrow(X, X.root, s.eyebrow, { position: "absolute", top: "70px", [X.start]: "110px" });
    const n = items.length;
    const rnd = VK.rng(`${s._seed || ""}:headline_stack`);
    const times = [];
    let last = 0.15;
    items.forEach((it, i) => { const t = X.at(it.at, null); last = Math.max(t != null ? t : last + (i ? 1.15 : 0.2), last + (i ? 0.45 : 0)); times.push(last); });
    const cards = items.map((it, i) => {
      const w = 1180, ox = (rnd() - 0.5) * 160 + (i - (n - 1) / 2) * 60 * X.sign, oy = (rnd() - 0.5) * 40 + (i - (n - 1) / 2) * (n > 3 ? 95 : 130), rot = (rnd() - 0.5) * 8;
      const cdir = VK.dirOf({}, it.headline, it.outlet);
      const c = VK.div(desk, { position: "absolute", left: (960 - w / 2 + ox).toFixed(0) + "px", top: (360 + oy).toFixed(0) + "px", width: w + "px", padding: "34px 46px 40px",
        background: VK.PAPER, color: VK.INK, boxShadow: "0 30px 70px rgba(0,0,0,.6), 0 2px 0 rgba(255,255,255,.4) inset", opacity: "0", direction: cdir,
        clipPath: "polygon(0 1%, 4% 0, 11% 1.2%, 19% 0.2%, 31% 1%, 44% 0, 58% 1.1%, 71% 0.3%, 85% 1%, 100% 0, 99.4% 22%, 100% 47%, 99.2% 74%, 100% 100%, 88% 99%, 74% 100%, 60% 98.9%, 45% 100%, 30% 99.1%, 16% 100%, 0 99%, 0.6% 70%, 0 41%, 0.8% 18%)" }, "vk-clip");
      const head = VK.div(c, { display: "flex", alignItems: "baseline", justifyContent: "space-between", gap: "24px", borderBottom: `4px double ${VK.INK}`, paddingBottom: "12px", marginBottom: "20px" });
      const out = VK.div(head, { font: `900 ${X.fa ? 38 : 34}px/1.1 ${X.display}`, letterSpacing: VK.hasFa(it.outlet) ? "0" : ".04em", textTransform: "uppercase" });
      VK.rich(out, it.outlet || X.label("THE DAILY", "روزنامه"));
      if (it.date) { const d = VK.div(head, { font: `600 26px/1 ${X.font}`, opacity: ".72", whiteSpace: "nowrap" }); d.textContent = VK.hasFa(it.date) ? it.date : VK.digits(it.date, cdir); }
      const body = VK.div(c, { display: "flex", gap: "30px", alignItems: "flex-start" });
      let ph = null;
      if (it.image) { ph = VK.div(body, { width: "300px", height: "210px", flex: "0 0 auto", position: "relative", overflow: "hidden", filter: "grayscale(1) contrast(1.15) sepia(.25)", order: "2" }); VK.img(ph, X.res(it.image)); }
      const col = VK.div(body, { flex: "1", minWidth: "0" });
      const hl = VK.div(col, { font: `900 ${X.fa ? 66 : 64}px/1.22 ${X.display}`, color: VK.INK });
      const marks = [];
      String(it.headline || "").split(/(\*[^*]+\*)/).forEach((seg) => {
        if (!seg) return;
        const sp = VK.div(hl, {}, "", "span");
        if (/^\*.*\*$/.test(seg)) { sp.textContent = seg.slice(1, -1); marks.push(VK.marker({ fa: cdir === "rtl" }, sp, "rgba(255,206,0,.9)")); } else sp.textContent = seg;
      });
      VK.fit(hl, { maxH: 250, min: 40 });
      let sub = null;
      if (it.sub) { sub = VK.div(col, { marginTop: "14px", font: `500 ${X.fa ? 32 : 30}px/1.45 ${X.font}`, color: "rgba(26,22,18,.78)" }); VK.rich(sub, it.sub); VK.fit(sub, { maxH: 100, min: 24 }); }
      X.cue(times[i], "paper-slide", "clipping"); X.cue(times[i] + 0.22, "stamp-thud", "clipping lands");
      return { c, rot, marks, t: times[i] };
    });
    let banner = null, tB = null;
    if (s.title) {
      tB = X.at(s.title_at, (times[n - 1] || 0) + 1.3);
      banner = VK.div(X.root, { position: "absolute", left: "0", right: "0", bottom: "70px", display: "flex", justifyContent: "center", opacity: "0" });
      const inner = VK.div(banner, { background: X.danger, color: "#fff", padding: "22px 60px", font: `900 ${X.fa ? 62 : 58}px/1.15 ${X.display}`, boxShadow: "0 20px 60px rgba(0,0,0,.6)", transform: "rotate(-1.5deg)", maxWidth: "1500px", textAlign: "center" });
      VK.rich(inner, s.title); VK.fit(inner, { maxW: 1500, min: 36 });
      X.cue(tB, "vine-boom", "banner");
    }
    X.hold(Math.max(X.clock.end + 0.4, (tB || times[n - 1] || 0) + 2));
    X.seek((t) => {
      plate.update(t);
      if (eb) eb.update(t, 0.1);
      let shk = { x: 0, y: 0, r: 0 };
      cards.forEach((k, i) => {
        const sh = VK.shake(t, k.t + 0.24, 0.32, 10, `hs${i}`);
        if (t >= k.t + 0.24 && t <= k.t + 0.56) shk = sh;
      });
      desk.style.transform = `translate3d(${shk.x.toFixed(1)}px,${shk.y.toFixed(1)}px,0) rotate(${(shk.r * 0.4).toFixed(2)}deg)`;
      cards.forEach((k, i) => {
        const u = E.inExpo((t - k.t) / 0.26);
        const next = cards[i + 1];
        const sink = next ? VK.tw(t, next.t + 0.2, 0.5, "outCubic") : 0;
        const depth = cards.slice(i + 1).filter((q) => t >= q.t + 0.2).length;
        k.c.style.opacity = t < k.t ? "0" : "1";
        k.c.style.transform = `translate3d(0,${((1 - u) * -80).toFixed(1)}px,0) scale(${(VK.lerp(1.5, 1, u) - 0.035 * depth * (sink > 0 ? 1 : 0)).toFixed(4)}) rotate(${(k.rot + (1 - u) * k.rot * 1.6).toFixed(2)}deg)`;
        k.c.style.filter = `brightness(${(1 - Math.min(0.55, 0.22 * depth) * sink).toFixed(3)}) blur(${(Math.min(3, depth * 1.2) * sink).toFixed(2)}px)`;
        k.marks.forEach((m, j) => m.sweep(VK.tw(t, k.t + 0.45 + j * 0.25, 0.5, "smoother")));
      });
      if (banner) {
        const u = E.inExpo((t - tB) / 0.22);
        banner.style.opacity = t < tB ? "0" : "1";
        banner.style.transform = `scale(${VK.lerp(1.8, 1, u).toFixed(3)})`;
      }
    });
  },
});
