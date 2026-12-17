/* stamp_sequence — rubber stamps slam onto a document one after another (viral-v2), each on its spoken word; when a
   new stamp lands, the one before it is struck through and dims (VETO → OVERRIDE, DENIED → APPROVED, PROPOSED →
   LAW). Fields: stamps* [{text, at, color: danger|good|accent}], title, eyebrow, caption, caption_at, image, source.
   Pure function of t. */
Stage.template({
  name: "stamp_sequence",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("stamp_sequence needs stage/viral-kit.js");
    const E = VK.EASE;
    const items = (Array.isArray(s.stamps) ? s.stamps : String(s.stamps || "").split(/\s*(?:→|->|\n)\s*/)).filter(Boolean)
      .map((x) => (typeof x === "object" ? x : { text: String(x) })).slice(0, 4);
    const X = VK.ctx(s, A, { texts: [s.title, s.caption, ...items.map((i) => i.text)], name: "stamp_sequence" });
    const plate = VK.backdrop(X, s.image, { dim: 0.55, blur: 0, zoom: [1.06, 1.14], dur: 12 });
    const paper = VK.div(X.root, { position: "absolute", left: "430px", top: "150px", width: "1060px", height: "700px", borderRadius: "10px", background: "linear-gradient(160deg,#f4ecd8,#e6d9bb)", boxShadow: "0 40px 120px rgba(0,0,0,.6)", transform: "rotate(-1.5deg)" });
    for (let k = 0; k < 9; k += 1) VK.div(paper, { position: "absolute", left: "90px", right: k % 3 === 2 ? "380px" : "90px", top: 210 + k * 46 + "px", height: "10px", borderRadius: "5px", background: "rgba(60,48,30,.16)" });
    let title = null, eb = null;
    if (s.eyebrow) { eb = VK.div(paper, { position: "absolute", left: "90px", right: "90px", top: "64px", font: `800 26px/1 ${X.font}`, letterSpacing: X.fa ? "0" : ".22em", color: "#6b5a3a", textTransform: X.fa ? "none" : "uppercase" }); VK.rich(eb, s.eyebrow); }
    if (s.title) { title = VK.div(paper, { position: "absolute", left: "90px", right: "90px", top: "104px", font: `900 ${X.fa ? 56 : 54}px/1.15 Georgia, ${X.display}`, color: "#2a2116" }); VK.rich(title, s.title); VK.fit(title, { maxH: 130, min: 32 }); }
    const cols = { danger: X.danger, good: X.good, accent: X.accent };
    const poses = [{ x: 720, y: 430, r: -11 }, { x: 1010, y: 560, r: 6 }, { x: 640, y: 640, r: -4 }, { x: 1100, y: 380, r: 9 }];
    let last = 0.35;
    const st = items.map((it, i) => {
      const c = cols[it.color] || (i === items.length - 1 ? X.good : X.danger);
      const p = poses[i % poses.length];
      const el = VK.stamp(X, X.root, it.text, c, { left: p.x + "px", top: p.y + "px", transform: "translate(-50%,-50%)", fontSize: "110px", padding: "16px 46px", background: "rgba(255,255,255,.04)" });
      el.style.transformOrigin = "50% 50%";
      const strike = VK.div(el, { position: "absolute", left: "-6%", right: "-6%", top: "50%", height: "14px", marginTop: "-7px", background: X.text, borderRadius: "7px", transformOrigin: "0 50%", transform: "scaleX(0)", boxShadow: "0 0 0 3px rgba(0,0,0,.35)" });
      const t = Math.max(last + 0.6, X.at(it.at, last + (i ? 1.3 : 0)) || last + (i ? 1.3 : 0));
      last = t;
      X.cue(t, "stamp-thud", it.text);
      return { el, strike, t, p };
    });
    let cap = null;
    const tCap = s.caption ? Math.max(last + 0.6, X.at(s.caption_at, last + 0.8) || last + 0.8) : last;
    if (s.caption) { cap = VK.div(X.root, { position: "absolute", left: "200px", right: "200px", bottom: "70px", textAlign: "center", font: `800 ${X.fa ? 46 : 44}px/1.3 ${X.font}`, color: "#fff", textShadow: "0 4px 30px rgba(0,0,0,.8)" }, "t-h1"); VK.rich(cap, s.caption); VK.fit(cap, { maxW: 1500, maxH: 130, min: 30 }); }
    X.hold(Math.max(X.clock.end + 0.4, tCap + 1.5));
    X.seek((t) => {
      plate.update(t);
      const pu = VK.tw(t, 0.05, 0.7, "outQuint");
      paper.style.opacity = E.smooth((t - 0.05) / 0.3).toFixed(3);
      paper.style.transform = `translate3d(0,${((1 - pu) * 60).toFixed(1)}px,0) rotate(-1.5deg)`;
      let sx = 0, sy = 0;
      st.forEach((o, i) => {
        const u = VK.clamp((t - o.t) / 0.22, 0, 1);
        o.el.style.opacity = t >= o.t ? "1" : "0";
        const next = st[i + 1];
        const dim = next ? E.smooth((t - next.t - 0.15) / 0.3) : 0;
        o.el.style.filter = `saturate(${(1 - 0.6 * dim).toFixed(2)})`;
        o.el.style.opacity = t >= o.t ? (1 - 0.35 * dim).toFixed(3) : "0";
        o.el.style.transform = `translate(-50%,-50%) rotate(${o.p.r}deg) scale(${VK.lerp(2.4, 1, E.inExpo(u)).toFixed(3)})`;
        o.strike.style.transform = `scaleX(${next ? VK.tw(t, next.t + 0.12, 0.35, "outExpo").toFixed(3) : 0})`;
        const sh = VK.shake(t, o.t + 0.2, 0.4, 16, "ss" + i);
        sx += sh.x; sy += sh.y;
      });
      paper.style.translate = `${sx.toFixed(1)}px ${sy.toFixed(1)}px`;
      if (cap) VK.rise(cap, t, tCap);
    });
  },
});
