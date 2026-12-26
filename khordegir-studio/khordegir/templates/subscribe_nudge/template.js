/* subscribe_nudge — the mid-video "if you're enjoying this, subscribe" moment (viral-v2): the picture blurs back, a
   channel card rises (the brand logo — Mazda Podcast by default — or initials, channel name, optional handle, the spoken line), a cursor glides to the red SUBSCRIBE
   button and clicks it on `at` — it flips to SUBSCRIBED, the bell rings, sparks burst — then the card settles.
   Fields: text (the line on the card), channel, handle, button (default SUBSCRIBE), done (default SUBSCRIBED),
   at (word of say for the click), image (the previous beat's photo), avatar (image). Pure function of t. */
Stage.template({
  name: "subscribe_nudge",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("subscribe_nudge needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.text, s.channel], name: "subscribe_nudge" });
    const plate = VK.backdrop(X, s.image, { dim: (s.dim != null && s.dim !== "" && isFinite(+s.dim)) ? +s.dim : 0.55, blur: 14, zoom: [1.1, 1.14], dur: 10 });
    const card = VK.div(X.root, { position: "absolute", left: "360px", right: "360px", top: "250px", height: "540px", borderRadius: "36px", background: "rgba(10,14,22,.9)", border: "2px solid rgba(255,255,255,.12)", boxShadow: "0 50px 140px rgba(0,0,0,.6)", display: "flex", flexDirection: "column", alignItems: "center", padding: "50px 70px", boxSizing: "border-box" });
    const top = VK.div(card, { display: "flex", alignItems: "center", gap: "30px", alignSelf: "stretch" });
    const av = VK.div(top, { width: "130px", height: "130px", borderRadius: "50%", overflow: "hidden", position: "relative", flex: "0 0 auto", background: `linear-gradient(135deg, ${X.accent}, ${X.danger})`, display: "flex", alignItems: "center", justifyContent: "center", font: `900 56px/1 ${X.display}`, color: "#0b0f17" });
    const brand = S.brand ? S.brand() : { channel: "Mazda Podcast", handle: "@MazdaPodcast", logo: "" };
    const ch = String(s.channel || brand.channel || "Mazda Podcast");
    const handle = s.handle != null && s.handle !== "" ? s.handle : brand.handle;
    // avatar: the slide's own image, else the brand logo (Mazda Podcast crest), else the channel's initials
    if (s.avatar) VK.img(av, X.res(s.avatar));
    else if (brand.logo && (!s.channel || ch === brand.channel)) {
      av.style.background = "radial-gradient(circle at 50% 40%, #1a2130 0%, #0a0e15 75%)"; av.style.boxShadow = `0 0 0 4px ${X.accent}`;
      VK.img(av, brand.logo, { objectFit: "contain", inset: "8px", width: "calc(100% - 16px)", height: "calc(100% - 16px)" });
      av.classList.add("brand-logo");
    } else av.textContent = ch.split(/\s+/).map((w) => w[0]).join("").slice(0, 2).toUpperCase();
    const nm = VK.div(top, { flex: "1", minWidth: "0" });
    const n1 = VK.div(nm, { font: `900 ${X.fa ? 60 : 56}px/1.1 ${X.display}`, color: "#fff" }, "t-h1"); VK.rich(n1, ch);
    if (handle) { const h = VK.div(nm, { font: `600 30px/1.3 ${X.font}`, color: X.muted, direction: "ltr", textAlign: X.fa ? "right" : "left", marginTop: "6px" }); h.textContent = handle; }
    const line = VK.div(card, { marginTop: "40px", font: `700 ${X.fa ? 46 : 44}px/1.35 ${X.font}`, color: "rgba(248,250,252,.92)", textAlign: "center", maxWidth: "1100px" }, "t-body");
    VK.rich(line, s.text || X.label("If you're enjoying this, *subscribe*. It helps a small channel.", "اگر لذت می‌بری، *دنبال کن*."));
    VK.fit(line, { maxW: 1100, maxH: 130, min: 30 });
    const row = VK.div(card, { marginTop: "auto", display: "flex", alignItems: "center", gap: "26px", position: "relative" });
    const btn = VK.div(row, { padding: "26px 64px", borderRadius: "999px", background: "#E62117", color: "#fff", font: `900 44px/1 ${X.display}`, letterSpacing: X.fa ? "0" : ".06em", position: "relative", whiteSpace: "nowrap" });
    const bTxt = VK.div(btn, {}, "", "span"); bTxt.textContent = s.button || X.label("SUBSCRIBE", "دنبال کردن");
    const bell = VK.div(row, { width: "92px", height: "92px", borderRadius: "50%", background: "rgba(255,255,255,.1)", display: "flex", alignItems: "center", justifyContent: "center", transformOrigin: "50% 15%" });
    const svg = VK.svg(bell, 56, 56);
    VK.svgEl(svg, "path", { d: "M28 6c-9 0-15 7-15 16v10l-5 7h40l-5-7V22c0-9-6-16-15-16zm-6 37a6 6 0 0012 0z", fill: "#fff" });
    const sparks = Array.from({ length: 10 }, (_, k) => VK.div(row, { position: "absolute", left: "50%", top: "50%", width: "14px", height: "14px", borderRadius: "50%", background: k % 2 ? X.accent : "#fff", opacity: "0" }));
    const cur = VK.div(X.root, { position: "absolute", left: "0", top: "0", width: "60px", height: "60px", opacity: "0" });
    const cs = VK.svg(cur, 60, 60);
    VK.svgEl(cs, "path", { d: "M8 4l40 22-18 4-8 18z", fill: "#fff", stroke: "#000", "stroke-width": "3", "stroke-linejoin": "round" });
    const tIn = 0.15, tClick = Math.max(1.2, X.at(s.at, 1.6) || 1.6);
    X.cue(tIn, "whoosh-silk", "card"); X.cue(tClick, "click-mech", "subscribe"); X.cue(tClick + 0.25, "bell-notify", "bell");
    X.hold(Math.max(X.clock.end + 0.4, tClick + 2));
    X.seek((t) => {
      plate.update(t);
      const cu = VK.tw(t, tIn, 0.7, "outQuint");
      VK.set(card, { o: E.smooth((t - tIn) / 0.3), y: (1 - cu) * 80, s: 0.94 + 0.06 * cu });
      const tgt = { x: 360 + row.offsetLeft + btn.offsetLeft + btn.offsetWidth * 0.62, y: 250 + row.offsetTop + btn.offsetTop + btn.offsetHeight * 0.55 };
      const mv = E.inOutCubic(VK.clamp((t - (tClick - 0.8)) / 0.75, 0, 1));
      cur.style.opacity = E.smooth((t - (tClick - 0.9)) / 0.2) * (1 - E.smooth((t - tClick - 1.2) / 0.3)) + "";
      const press = VK.pulse(t, tClick, 0.06, 0.25);
      cur.style.transform = `translate3d(${VK.lerp(1500, tgt.x, mv).toFixed(1)}px,${VK.lerp(960, tgt.y, mv).toFixed(1)}px,0) scale(${(1 - 0.15 * press).toFixed(3)})`;
      const done = t >= tClick;
      btn.style.background = done ? "rgba(255,255,255,.16)" : "#E62117";
      btn.style.color = done ? "#e5e7eb" : "#fff";
      bTxt.textContent = done ? (s.done || X.label("SUBSCRIBED ✓", "دنبال شد ✓")) : (s.button || X.label("SUBSCRIBE", "دنبال کردن"));
      btn.style.transform = `scale(${(1 - 0.08 * press).toFixed(3)})`;
      const ring = done ? Math.sin((t - tClick - 0.25) * 22) * 18 * Math.max(0, 1 - (t - tClick - 0.25) / 0.9) : 0;
      bell.style.transform = `rotate(${(t > tClick + 0.25 ? ring : 0).toFixed(2)}deg)`;
      bell.style.background = done ? `${X.accent}55` : "rgba(255,255,255,.1)";
      sparks.forEach((sp, k) => {
        const a = (k / sparks.length) * Math.PI * 2, r = VK.clamp((t - tClick) / 0.6, 0, 1);
        sp.style.opacity = (t >= tClick ? 1 - r : 0).toFixed(3);
        sp.style.transform = `translate3d(${(Math.cos(a) * 220 * E.outExpo(r) - 40).toFixed(1)}px,${(Math.sin(a) * 120 * E.outExpo(r)).toFixed(1)}px,0)`;
      });
    });
  },
});
