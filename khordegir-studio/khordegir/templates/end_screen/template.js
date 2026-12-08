/* end_screen — YouTube end-screen layout (viral-v1): the closing question big on the left, two video slots on
   the right (the next episode + one more, where YouTube's end-screen elements go) and a round subscribe slot.
   The slots are real thumbnails with titles so the frame works even before YouTube overlays its elements.
   Fields: question*, eyebrow (default COMMENT BELOW), videos [{title, image, label}] (max 2), subscribe
   (label, default SUBSCRIBE), channel, image (bg). Pure function of t. */
Stage.template({
  name: "end_screen",
  build(s, A) {
    const S = Stage;
    const accent = A.color("accent");
    const clock = S.sayClock ? S.sayClock(s) : { t: (n, f) => f, end: 5 };
    const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
    const smooth = (u) => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };
    const back = (u) => { u = clamp(u, 0, 1); const c1 = 1.6, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); };
    const res = (p) => (p && typeof A.resolveUrl === "function" ? A.resolveUrl(p) : p);
    const root = A.el("div", "es-root fullbleed", A.root, { position: "absolute", inset: "0", overflow: "hidden", background: "#06080e", direction: "ltr", fontFamily: "Inter,Montserrat,Vazirmatn,sans-serif" });
    root.setAttribute("data-cine-keep", "1");
    const img = (src, parent, st) => { const im = document.createElement("img"); im.src = res(src); im.alt = ""; Object.assign(im.style, { position: "absolute", inset: "0", width: "100%", height: "100%", objectFit: "cover" }, st || {}); im.onerror = () => im.remove(); parent.appendChild(im); if (S._imgs) S._imgs.push(im); return im; };
    if (s.image) { img(s.image, root, { filter: "blur(6px) brightness(.4)", transform: "scale(1.08)" }); }
    const left = A.el("div", "", root, { position: "absolute", left: "120px", width: "800px", top: "50%", transform: "translateY(-50%)" });
    const eb = A.el("div", "t-eyebrow", left, { font: "800 28px/1 Inter,sans-serif", letterSpacing: ".22em", color: accent, marginBottom: "26px" }); eb.textContent = String(s.eyebrow || "COMMENT BELOW").toUpperCase();
    const q = A.el("div", "t-hero", left, { font: "900 74px/1.1 Montserrat,Vazirmatn,sans-serif", color: "#F8FAFC", textShadow: "0 6px 40px rgba(0,0,0,.7)" }); q.innerHTML = S.rich(s.question || s.text || "");
    const vids = (Array.isArray(s.videos) ? s.videos : []).slice(0, 2);
    const slots = vids.map((v, i) => {
      const c = A.el("div", "", root, { position: "absolute", left: "1080px", top: (vids.length === 1 ? 394 : 150 + i * 330) + "px", width: "520px", height: "292px", borderRadius: "14px", overflow: "hidden", boxShadow: "0 30px 80px rgba(0,0,0,.6)", border: "3px solid rgba(248,250,252,.25)" });
      if (v.image) img(v.image, c);
      A.el("div", "", c, { position: "absolute", inset: "0", background: "linear-gradient(0deg,rgba(5,8,14,.9) 10%,rgba(5,8,14,0) 70%)" });
      const lb = A.el("div", "", c, { position: "absolute", left: "18px", top: "16px", font: "900 22px/1 Inter,sans-serif", letterSpacing: ".16em", color: "#0B1220", background: accent, padding: "8px 12px", borderRadius: "6px" }); lb.textContent = String(v.label || (i ? "WATCH NEXT" : "NEXT EPISODE")).toUpperCase();
      const tt = A.el("div", "", c, { position: "absolute", left: "18px", right: "18px", bottom: "16px", font: "800 32px/1.15 Inter,sans-serif", color: "#F8FAFC" }); tt.innerHTML = S.rich(v.title || "");
      return c;
    });
    const sub = A.el("div", "", root, { position: "absolute", left: "1640px", top: "300px", width: "200px", height: "200px", borderRadius: "50%", background: "#E0242F", color: "#fff", display: "flex", alignItems: "center", justifyContent: "center", textAlign: "center", font: "900 26px/1.1 Inter,sans-serif", boxShadow: "0 24px 70px rgba(224,36,47,.45)" });
    sub.innerHTML = `<span style="display:block;width:0;height:0;margin:0 auto 14px;border-left:34px solid #fff;border-top:22px solid transparent;border-bottom:22px solid transparent"></span>${S.rich(String(s.subscribe || "SUBSCRIBE"))}`; sub.style.flexDirection = "column";
    S.onSeek((t) => {
      const a = smooth((t - 0.1) / 0.5); left.style.opacity = a.toFixed(3); left.style.transform = `translateY(calc(-50% + ${((1 - a) * 30).toFixed(1)}px))`;
      slots.forEach((c, i) => { const k = back((t - 0.5 - 0.25 * i) / 0.5); c.style.opacity = Math.min(1, Math.max(0, k) * 2).toFixed(3); c.style.transform = `translateX(${((1 - Math.max(0, k)) * 120).toFixed(1)}px)`; });
      const k = back((t - 1.1) / 0.5); sub.style.opacity = Math.min(1, Math.max(0, k) * 2).toFixed(3); sub.style.transform = `scale(${(Math.max(0, k) * (1 + 0.04 * Math.sin(Math.max(0, t - 1.6) * 4))).toFixed(3)})`;
    });
    if (S.fx && S.fx.cue) { S.fx.cue(0.5, "whoosh", "end slots"); S.fx.cue(1.15, "pop", "subscribe"); }
    S.tl.to({}, { duration: Math.max(3, clock.end + 0.5) }, 0);
  },
});
