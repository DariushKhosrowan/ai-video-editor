/* book_flip — a book opens, pages riffle, it lands on the passage and the key line gets a marker (viral-more).
   3D pages turn around the spine (Persian books turn left → right, English right → left: `dir` from the text), each
   flip with a paper sound; the passage page settles, then `highlight` (an exact phrase of `text`) is swept with a
   marker on `highlight_at`. The facing page carries the book title / author or a photo.
   Fields: text* (passage), highlight, highlight_at, book, author, page, flips (1–6, default 3), image. Pure function of t. */
Stage.template({
  name: "book_flip",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("book_flip needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.text, s.book], name: "book_flip" });
    const bdir = VK.dirOf({ dir: s.dir }, s.text), rtl = bdir === "rtl";
    VK.backdrop(X, null, { glow: true });
    const PW = 680, PH = 820, BX = 960 - PW, BY = 125;
    const scene = VK.div(X.root, { position: "absolute", left: BX + "px", top: BY + "px", width: 2 * PW + "px", height: PH + "px", perspective: "2600px", perspectiveOrigin: "50% 40%" });
    const paperBg = "linear-gradient(90deg, rgba(0,0,0,.10), transparent 12%, transparent 88%, rgba(0,0,0,.06)), " + VK.PAPER;
    const pageCss = { position: "absolute", top: "0", width: PW + "px", height: PH + "px", background: paperBg, boxSizing: "border-box", padding: "80px 76px", color: VK.INK, direction: bdir, overflow: "hidden" };
    // the book block under everything (cover edge + page stack)
    VK.div(scene, { position: "absolute", left: "-18px", top: "-14px", width: 2 * PW + 36 + "px", height: PH + 34 + "px", borderRadius: "14px", background: "#5B2A1D", boxShadow: "0 60px 120px rgba(0,0,0,.7)" });
    const flipSide = rtl ? "left" : "right"; // pages turn from this side
    const textSide = flipSide, otherSide = rtl ? "right" : "left";
    const textPage = VK.div(scene, Object.assign({}, pageCss, { [textSide]: "0" }));
    const other = VK.div(scene, Object.assign({}, pageCss, { [otherSide]: "0", display: "flex", flexDirection: "column", justifyContent: "center", alignItems: "center", textAlign: "center" }));
    // facing page: photo or title/author
    if (s.image) { const f = VK.div(other, { position: "absolute", left: "60px", right: "60px", top: "80px", bottom: "180px", overflow: "hidden", filter: "sepia(.25) contrast(1.05)" }); VK.img(f, X.res(s.image)); }
    const bt = VK.div(other, { font: `900 ${rtl ? 60 : 56}px/1.25 ${X.display}`, marginTop: s.image ? "auto" : "0" }); VK.rich(bt, s.book || "");
    if (s.author) { const au = VK.div(other, { marginTop: "16px", font: `600 ${rtl ? 36 : 34}px/1.3 ${X.font}`, color: "rgba(26,22,18,.65)" }); VK.rich(au, s.author); }
    if (s.image) { bt.style.fontSize = "44px"; }
    // passage
    const txt = String(s.text || ""), hl = String(s.highlight || "");
    const body = VK.div(textPage, { font: `500 ${rtl ? 40 : 38}px/1.85 ${rtl ? "Vazirmatn" : "Georgia, 'Times New Roman'"}, Vazirmatn, serif`, textAlign: "justify" });
    const k0 = hl ? txt.indexOf(hl) : -1;
    let mk = null;
    if (k0 >= 0) { body.appendChild(document.createTextNode(txt.slice(0, k0))); mk = VK.div(body, { fontWeight: "800" }, "", "span"); mk.textContent = hl; VK.marker({ fa: rtl }, mk, "rgba(255,206,0,.85)"); body.appendChild(document.createTextNode(txt.slice(k0 + hl.length))); } else body.textContent = txt;
    VK.fit(body, { maxH: PH - 220, min: 24 });
    if (s.page) { const pn = VK.div(textPage, { position: "absolute", bottom: "40px", left: "0", right: "0", textAlign: "center", font: `600 28px/1 ${X.font}`, color: "rgba(26,22,18,.55)" }); pn.textContent = VK.digits(String(s.page), bdir); }
    // flipping leaves (fake text lines), hinged on the spine
    const nF = VK.clamp(Number(s.flips) || 3, 1, 6);
    const rs = VK.rng("book:" + (s._seed || ""));
    const leaves = Array.from({ length: nF }, (_, i) => {
      const lf = VK.div(scene, { position: "absolute", top: "0", [flipSide]: "0", width: PW + "px", height: PH + "px", transformOrigin: flipSide === "right" ? "0 50%" : "100% 50%", transformStyle: "preserve-3d", zIndex: String(10 + nF - i) });
      const mkFace = (back) => {
        const f = VK.div(lf, Object.assign({}, pageCss, { left: "0", backfaceVisibility: "hidden", WebkitBackfaceVisibility: "hidden", transform: back ? "rotateY(180deg)" : "" }));
        for (let l = 0; l < 13; l += 1) VK.div(f, { height: "16px", margin: "0 0 34px", borderRadius: "8px", background: "rgba(26,22,18,.13)", width: (l === 12 ? 40 + rs() * 30 : 88 + rs() * 12) + "%", marginInlineStart: "0" });
        const sh = VK.div(f, { position: "absolute", inset: "0", background: "linear-gradient(90deg, rgba(0,0,0,.25), transparent 40%)", opacity: "0" });
        return sh;
      };
      return { lf, shF: mkFace(false), shB: mkFace(true) };
    });
    const tOpen = 0.15, tF0 = 0.55, fDur = 0.55, gap = 0.32;
    const tSettle = tF0 + (nF - 1) * gap + fDur;
    const tH = Math.max(tSettle + 0.3, X.at(s.highlight_at, tSettle + 0.6));
    leaves.forEach((_, i) => X.cue(tF0 + i * gap, "paper-slide", "page flip"));
    if (mk) X.cue(tH, "swish", "marker");
    X.hold(Math.max(X.clock.end + 0.4, tH + 2));
    const sgn = flipSide === "right" ? -1 : 1;
    X.seek((t) => {
      const uo = VK.tw(t, tOpen, 0.7, "outQuint");
      scene.style.opacity = E.smooth((t - tOpen) / 0.3).toFixed(3);
      scene.style.transform = `translate3d(0,${((1 - uo) * 80).toFixed(1)}px,0) rotateX(${((1 - uo) * 18).toFixed(2)}deg) scale(${(0.9 + 0.1 * uo).toFixed(4)})`;
      leaves.forEach((l, i) => {
        const u = VK.tw(t, tF0 + i * gap, fDur, "inOutCubic");
        const a = 180 * u;
        l.lf.style.transform = `rotateY(${(sgn * a).toFixed(2)}deg)`;
        l.lf.style.zIndex = String(u > 0.5 ? 10 + i : 10 + nF - i);
        const sh = Math.sin(Math.PI * u);
        l.shF.style.opacity = (0.8 * sh).toFixed(3); l.shB.style.opacity = (0.8 * sh).toFixed(3);
        l.lf.style.display = u >= 1 && i < nF - 1 ? "none" : "";
      });
      // the last leaf lands on the facing page: hide it then so the title/photo shows
      const last = leaves[nF - 1];
      if (VK.tw(t, tF0 + (nF - 1) * gap, fDur, "inOutCubic") >= 1) last.lf.style.display = "none";
      body.style.opacity = E.smooth((t - tSettle + 0.25) / 0.3).toFixed(3);
      if (mk) mk.sweep(VK.tw(t, tH, 0.8, "smoother"));
      // gentle push-in on the passage after it lands
      const z = VK.tw(t, tSettle, 4, "inOutCubic");
      X.root.style.setProperty("--bf", "1");
      scene.style.transformOrigin = `${textSide === "right" ? 75 : 25}% 45%`;
      if (t > tSettle) scene.style.transform += ` scale(${(1 + 0.05 * z).toFixed(4)})`;
    });
  },
});
