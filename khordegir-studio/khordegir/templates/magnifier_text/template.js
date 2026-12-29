/* magnifier_text — a magnifying glass reads the fine print (viral-more). A paper page holds a paragraph; the lens
   drifts along the lines as if reading, then on `target_at` glides onto the `target` phrase and holds while the
   phrase gets a marker (in the page and, magnified, in the lens). The lens shows a real 2.2× copy of the page, so the
   enlarged text is the same text, Persian letters joined. Fields: text* (paragraph), target* (exact phrase of text),
   target_at, title (page heading), citation, zoom (1.6–3), image (desk backdrop). Pure function of t. */
Stage.template({
  name: "magnifier_text",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("magnifier_text needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.text, s.title], name: "magnifier_text" });
    const pdir = VK.dirOf({ dir: s.dir }, s.text);
    const plate = VK.backdrop(X, s.image, { dim: 0.75, blur: 6, dur: 14 });
    const PW = 1340, PX = 290, PY = 120;
    const page = VK.div(X.root, { position: "absolute", left: PX + "px", top: PY + "px", width: PW + "px", padding: "70px 90px 80px", background: VK.PAPER, color: VK.INK, direction: pdir,
      boxShadow: "0 50px 120px rgba(0,0,0,.6)", font: `500 ${pdir === "rtl" ? 40 : 38}px/1.9 ${pdir === "rtl" ? "Vazirmatn" : "Inter"}, Vazirmatn, sans-serif`, textAlign: "justify" });
    if (s.title) { const h = VK.div(page, { font: `900 ${pdir === "rtl" ? 56 : 52}px/1.3 ${X.display}`, marginBottom: "24px", textAlign: "start" }); VK.rich(h, s.title); }
    const body = VK.div(page, {});
    const text = String(s.text || ""), tg = String(s.target || "");
    const k0 = tg ? text.indexOf(tg) : -1;
    let tspan = null;
    if (k0 >= 0) { body.appendChild(document.createTextNode(text.slice(0, k0))); tspan = VK.div(body, { fontWeight: "800" }, "vk-target", "span"); tspan.textContent = tg; body.appendChild(document.createTextNode(text.slice(k0 + tg.length))); } else body.textContent = text;
    if (tspan) VK.marker({ fa: pdir === "rtl" }, tspan, "rgba(255,206,0,.85)");
    if (s.citation) { const so = VK.div(page, { marginTop: "26px", font: `600 26px/1.3 Inter, Vazirmatn, sans-serif`, color: "rgba(26,22,18,.6)", textAlign: "end", direction: "ltr" }); so.textContent = s.citation; }
    VK.fit(body, { maxH: 680 - (s.title ? 90 : 0), min: 26 });
    const PH = page.offsetHeight;
    // lens: a circular window onto a scaled clone of the page
    const RL = 190, Z = VK.clamp(Number(s.zoom) || 2.2, 1.4, 3.2);
    const lens = VK.div(X.root, { position: "absolute", left: "0", top: "0", width: 2 * RL + "px", height: 2 * RL + "px" });
    const win = VK.div(lens, { position: "absolute", inset: "0", borderRadius: "50%", overflow: "hidden", background: "#EFE6D2", boxShadow: "inset 0 0 40px rgba(0,0,0,.35)" });
    const clone = page.cloneNode(true);
    Object.assign(clone.style, { left: "0", top: "0", boxShadow: "none" });
    win.appendChild(clone);
    const ctspan = clone.querySelector(".vk-target");
    VK.div(lens, { position: "absolute", inset: "-16px", borderRadius: "50%", border: "16px solid #1F2937", boxShadow: "0 30px 60px rgba(0,0,0,.55), inset 0 0 0 3px rgba(255,255,255,.25)" });
    VK.div(lens, { position: "absolute", left: "35%", top: "18%", width: "30%", height: "12%", borderRadius: "50%", background: "rgba(255,255,255,.22)", filter: "blur(6px)", transform: "rotate(-20deg)" });
    const handle = VK.div(lens, { position: "absolute", left: 2 * RL - 30 + "px", top: 2 * RL - 30 + "px", width: "190px", height: "42px", borderRadius: "21px", background: "linear-gradient(#374151,#111827)", transformOrigin: "0 50%", transform: "rotate(45deg)", boxShadow: "0 20px 40px rgba(0,0,0,.5)" });
    // target position (page coords)
    const pr = VK.rect(page);
    let TX = PW / 2, TY = PH / 2;
    if (tspan) { const rs = tspan.getClientRects(); const r0 = rs.length ? rs[0] : tspan.getBoundingClientRect(); const st = document.getElementById("stage").getBoundingClientRect(); const kk = 1920 / (st.width || 1920); TX = (r0.left - st.left) * kk - pr.x + (r0.width * kk) / 2; TY = (r0.top - st.top) * kk - pr.y + (r0.height * kk) / 2; }
    const tT = Math.max(1.6, X.at(s.target_at, 2.4));
    X.cue(0.2, "paper-slide", "page"); X.cue(tT - 0.6, "whoosh-silk", "lens glides"); X.cue(tT + 0.25, "swish", "marker");
    X.hold(Math.max(X.clock.end + 0.4, tT + 2.2));
    // reading drift: a lens path over the first lines (deterministic)
    const startX = pdir === "rtl" ? PW - 260 : 260, endX = pdir === "rtl" ? 300 : PW - 300;
    X.seek((t) => {
      plate.update(t);
      VK.rise(page, t, 0.05, { dist: 50, dur: 0.8 });
      // lens path
      const tr = VK.clamp((t - 0.6) / Math.max(0.5, tT - 1.2), 0, 1);
      const rx = VK.lerp(startX, endX, (tr * 1.6) % 1), ry = 210 + Math.floor(tr * 1.6) * 76;
      const ug = VK.tw(t, tT - 0.6, 0.6, "inOutCubic");
      const lx = VK.lerp(rx, TX, ug), ly = VK.lerp(ry, TY, ug);
      const ein = VK.tw(t, 0.4, 0.7, "outQuint");
      const sx = PX + lx + (1 - ein) * 500, sy = PY + ly + (1 - ein) * 400;
      lens.style.opacity = E.smooth((t - 0.4) / 0.3).toFixed(3);
      lens.style.transform = `translate3d(${(sx - RL).toFixed(1)}px,${(sy - RL).toFixed(1)}px,0) scale(${(1 + 0.08 * VK.pulse(t, tT, 0.05, 0.4)).toFixed(4)})`;
      clone.style.transformOrigin = `${lx.toFixed(1)}px ${ly.toFixed(1)}px`;
      clone.style.transform = `translate3d(${(RL - lx).toFixed(1)}px,${(RL - ly).toFixed(1)}px,0) scale(${Z})`;
      clone.style.opacity = "1"; clone.style.filter = "";
      const um = VK.tw(t, tT + 0.2, 0.6, "smoother");
      if (tspan) tspan.sweep(um);
      if (ctspan) ctspan.style.backgroundSize = `${(um * 100).toFixed(1)}% 62%`;
    });
  },
});
