/* bad_vs_good — "don't say this / say this" (viral-v1). The wrong idea lands as a card, then on `bad_at` it is
   scribbled over with marker strokes, an ✗ stamp slams on it and it is shoved aside (tilted, greyed); on
   `good_at` the right idea slides in with a green ✓.
   Fields: bad*, good*, bad_label (default WRONG), good_label (default RIGHT), title, eyebrow, image (dim bg),
   bad_at / good_at (narration words), source. Pure function of t. */
Stage.template({
  name: "bad_vs_good",
  build(s, A) {
    const S = Stage;
    const accent = A.color("accent");
    const RED = "#E0242F", GREEN = "#22C55E";
    const clock = S.sayClock ? S.sayClock(s) : { t: (n, f) => f, end: 5 };
    const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
    const smooth = (u) => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };
    const back = (u) => { u = clamp(u, 0, 1); const c1 = 1.6, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); };
    const res = (p) => (p && typeof A.resolveUrl === "function" ? A.resolveUrl(p) : p);
    const root = A.el("div", "bg-root fullbleed", A.root, { position: "absolute", inset: "0", overflow: "hidden", background: "radial-gradient(ellipse at 50% 35%,#172033,#06080e 72%)", direction: "ltr", fontFamily: "Inter,Montserrat,Vazirmatn,sans-serif" });
    root.setAttribute("data-cine-keep", "1");
    if (s.image) { const im = document.createElement("img"); im.src = res(s.image); im.alt = ""; Object.assign(im.style, { position: "absolute", inset: "0", width: "100%", height: "100%", objectFit: "cover", opacity: ".28", filter: "blur(3px)" }); im.onerror = () => im.remove(); root.appendChild(im); if (S._imgs) S._imgs.push(im); }
    if (s.eyebrow) { const e = A.el("div", "t-eyebrow", root, { position: "absolute", left: "120px", top: "84px", font: "800 26px/1 Inter,sans-serif", letterSpacing: ".22em", color: accent }); e.textContent = String(s.eyebrow).toUpperCase(); }
    let title = null;
    if (s.title) { title = A.el("div", "t-hero", root, { position: "absolute", left: "120px", right: "120px", top: "128px", font: "900 66px/1.1 Montserrat,Vazirmatn,sans-serif", color: "#F8FAFC" }); title.innerHTML = S.rich(s.title); }
    const mkCard = (txt, lbl, col, x) => {
      const c = A.el("div", "", root, { position: "absolute", left: x + "px", top: "340px", width: "780px", minHeight: "330px", padding: "46px 52px", boxSizing: "border-box", borderRadius: "26px", background: "#F8FAFC", color: "#0B1220", boxShadow: "0 40px 100px rgba(0,0,0,.6)", transformOrigin: "50% 50%" });
      const l = A.el("div", "", c, { font: "900 28px/1 Inter,sans-serif", letterSpacing: ".18em", color: col, marginBottom: "26px" }); l.textContent = lbl;
      const b = A.el("div", "", c, { font: "800 56px/1.16 Inter,Montserrat,sans-serif" }); b.innerHTML = S.rich(txt);
      return c;
    };
    const bad = mkCard(s.bad || "", `✗ ${String(s.bad_label || "WRONG").toUpperCase()}`, RED, 570);
    const good = mkCard(s.good || "", `✓ ${String(s.good_label || "RIGHT").toUpperCase()}`, GREEN, 1010);
    good.style.border = `6px solid ${GREEN}`;
    // scribble strokes over the bad card
    const NS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(NS, "svg"); svg.setAttribute("viewBox", "0 0 780 330"); svg.setAttribute("preserveAspectRatio", "none");
    Object.assign(svg.style, { position: "absolute", inset: "0", width: "100%", height: "100%", overflow: "visible", pointerEvents: "none" });
    bad.appendChild(svg);
    const strokes = ["M 40 120 C 200 60, 420 200, 740 90", "M 30 210 C 260 150, 480 290, 750 190", "M 60 280 C 300 230, 520 320, 730 260"].map((d) => {
      const p = document.createElementNS(NS, "path"); p.setAttribute("d", d); p.setAttribute("fill", "none"); p.setAttribute("stroke", RED); p.setAttribute("stroke-width", "16"); p.setAttribute("stroke-linecap", "round"); p.setAttribute("opacity", ".85");
      p.setAttribute("stroke-dasharray", "900 900"); svg.appendChild(p); return p;
    });
    const stamp = A.el("div", "", bad, { position: "absolute", right: "-40px", top: "-60px", width: "170px", height: "170px", borderRadius: "50%", background: RED, color: "#fff", font: "900 120px/170px Inter,sans-serif", textAlign: "center", boxShadow: "0 20px 60px rgba(0,0,0,.5)", opacity: 0 });
    stamp.textContent = "✗";
    const tick = A.el("div", "", good, { position: "absolute", right: "-40px", top: "-60px", width: "170px", height: "170px", borderRadius: "50%", background: GREEN, color: "#06210f", font: "900 110px/170px Inter,sans-serif", textAlign: "center", boxShadow: "0 20px 60px rgba(0,0,0,.5)", opacity: 0 });
    tick.textContent = "✓";
    const tBad = s.bad_at ? (clock.t(String(s.bad_at), 1.0) ?? 1.0) : 1.0;
    const tGood = s.good_at ? (clock.t(String(s.good_at), tBad + 1.4) ?? tBad + 1.4) : tBad + 1.4;
    S.onSeek((t) => {
      if (title) title.style.opacity = smooth((t - 0.1) / 0.4).toFixed(3);
      const bi = back((t - 0.15) / 0.5);
      const sc = (k) => strokes.forEach((p, i) => p.setAttribute("stroke-dashoffset", (900 * (1 - smooth((t - tBad - i * 0.12) / 0.3))).toFixed(1)));
      sc();
      const st = back((t - tBad - 0.4) / 0.3);
      stamp.style.opacity = Math.min(1, Math.max(0, st) * 2).toFixed(3); stamp.style.transform = `scale(${(2.2 - 1.2 * Math.max(0, st)).toFixed(3)}) rotate(-12deg)`;
      const shove = smooth((t - tGood + 0.2) / 0.6);
      bad.style.left = (570 - 420 * shove).toFixed(1) + "px";
      bad.style.transform = `translateY(${((1 - Math.max(0, bi)) * 60).toFixed(1)}px) rotate(${(-6 * shove).toFixed(2)}deg) scale(${(0.85 + 0.15 * Math.max(0, bi) - 0.1 * shove).toFixed(3)})`;
      bad.style.opacity = Math.min(1, Math.max(0, bi) * 2).toFixed(3);
      bad.style.filter = `grayscale(${(0.8 * shove).toFixed(2)}) brightness(${(1 - 0.35 * shove).toFixed(2)})`;
      const g = smooth((t - tGood) / 0.55);
      good.style.opacity = g.toFixed(3); good.style.transform = `translateX(${((1 - g) * 260).toFixed(1)}px)`;
      const tk = back((t - tGood - 0.45) / 0.3);
      tick.style.opacity = Math.min(1, Math.max(0, tk) * 2).toFixed(3); tick.style.transform = `scale(${(2 - Math.max(0, tk)).toFixed(3)})`;
    });
    if (S.fx && S.fx.cue) { S.fx.cue(tBad, "swish", "scribble"); S.fx.cue(tBad + 0.42, "vine-boom", "X stamp"); S.fx.cue(tGood, "whoosh", "right idea"); S.fx.cue(tGood + 0.5, "ding", "check"); }
    S.tl.to({}, { duration: Math.max(3, clock.end + 0.5) }, 0);
  },
});
