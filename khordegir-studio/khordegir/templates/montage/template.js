/* montage — one beat cut as a fast documentary sequence instead of a slide: every panel is a full-bleed
   photograph with a short kinetic caption, and the panels whip in one after another ON the narration word
   that names them (eased whip with motion blur, a small impact settle, a slow push on every photo).
   kind "echo": an invitation card whose imagined reactions multiply behind it as darker copies, then
   collapse back into the one real reply (visual model of over-estimating a refusal's impact).
   Fields: panels[{photo, text, kicker, at, stat, kind, echoes[], reply}], eyebrow, source.
   Pure function of t (reel seek + live stage). */
Stage.template({
  name: "montage",
  build(s, A) {
    const S = Stage;
    const accent = A.color("accent"), danger = A.color("danger");
    const clock = S.sayClock ? S.sayClock(s) : { t: (n, f) => f, end: 5 };
    const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
    const smoother = (u) => { u = clamp(u, 0, 1); return u * u * u * (u * (u * 6 - 15) + 10); };
    const outExpo = (u) => (u >= 1 ? 1 : 1 - Math.pow(2, -10 * clamp(u, 0, 1)));
    const inOut = (u) => { u = clamp(u, 0, 1); return u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2; };
    const res = (p) => (p && typeof A.resolveUrl === "function" ? A.resolveUrl(p) : p);
    const root = A.el("div", "mt-root fullbleed", A.root, { position: "absolute", inset: "0", overflow: "hidden", background: "#05070b", direction: "ltr" });
    root.setAttribute("data-cine-keep", "1");
    const panels = (Array.isArray(s.panels) ? s.panels : []).filter(Boolean);
    const N = Math.max(1, panels.length);
    const W = 0.42; // whip length (s)
    const starts = panels.map((p, i) => {
      if (i === 0) return 0;
      const w = p.at != null ? clock.t(String(p.at), null) : null;
      return w == null ? (clock.end / N) * i : Math.max(0.3, w - 0.28);
    });
    for (let i = 1; i < starts.length; i += 1) starts[i] = Math.max(starts[i], starts[i - 1] + 0.9);
    const hooks = [];
    panels.forEach((p, i) => {
      const L = A.el("div", "mt-panel", root, { position: "absolute", inset: "0", overflow: "hidden", willChange: "transform,filter" });
      let img = null;
      if (p.photo) {
        img = document.createElement("img"); img.src = res(p.photo); img.alt = "";
        Object.assign(img.style, { position: "absolute", inset: "0", width: "100%", height: "100%", objectFit: "cover", transformOrigin: `${p.focus_x ?? 50}% ${p.focus_y ?? 45}%` });
        img.onerror = () => img.remove(); L.appendChild(img); if (S._imgs) S._imgs.push(img);
      }
      // localized grade: dark where the caption sits, the photo stays alive elsewhere
      A.el("div", "", L, { position: "absolute", inset: "0", background: "linear-gradient(90deg,rgba(4,6,10,.86) 0%,rgba(4,6,10,.55) 38%,rgba(4,6,10,.05) 72%),linear-gradient(0deg,rgba(4,6,10,.75) 0%,rgba(4,6,10,0) 45%)" });
      const box = A.el("div", "mt-cap", L, { position: "absolute", left: "128px", right: "600px", bottom: "150px" });
      const idx = A.el("div", "t-label", box, { font: "800 24px/1 Inter,Vazirmatn,sans-serif", letterSpacing: ".22em", color: accent, marginBottom: "18px", textShadow: "0 2px 12px rgba(0,0,0,.8)" });
      idx.textContent = (p.kicker || s.eyebrow || "").toUpperCase() ? `${String(i + 1).padStart(2, "0")} — ${(p.kicker || s.eyebrow || "").toUpperCase()}` : String(i + 1).padStart(2, "0");
      let statEl = null;
      if (p.stat) { statEl = A.el("div", "t-number", box, { font: "900 170px/0.95 Montserrat,Vazirmatn,sans-serif", color: accent, letterSpacing: "-.02em", textShadow: "0 18px 60px rgba(0,0,0,.6)" }); statEl.textContent = p.stat; }
      const head = A.el("div", "t-h1 mt-text", box, { font: "900 76px/1.06 Montserrat,Vazirmatn,sans-serif", color: "#F8FAFC", textShadow: "0 4px 30px rgba(0,0,0,.7)", letterSpacing: "-.01em" });
      head.innerHTML = S.rich(p.text || "");
      // words land one by one
      const words = [];
      const walk = (n) => { [...n.childNodes].forEach((c) => { if (c.nodeType === 3) { const f = document.createDocumentFragment(); c.nodeValue.split(/(\s+)/).forEach((x) => { if (!x) return; if (/^\s+$/.test(x)) { f.appendChild(document.createTextNode(x)); return; } const sp = document.createElement("span"); sp.textContent = x; sp.style.display = "inline-block"; f.appendChild(sp); words.push(sp); }); c.parentNode.replaceChild(f, c); } else walk(c); }); };
      walk(head);
      // echo: imagined reactions multiply behind one invitation, then collapse into the real reply
      let echo = null;
      if (p.kind === "echo") {
        const stack = A.el("div", "", L, { position: "absolute", left: "1080px", top: "200px", width: "700px", height: "640px" });
        const mk = (txt, real) => {
          const c = A.el("div", "", stack, { position: "absolute", left: "0", top: "180px", width: "auto", maxWidth: "640px", whiteSpace: "nowrap", padding: "26px 34px", borderRadius: "28px",
            background: real ? "#F8FAFC" : "rgba(30,36,48,.92)", color: real ? "#0B1220" : "rgba(248,250,252,.92)", font: `800 ${real ? 50 : 42}px/1.2 Inter,Vazirmatn,sans-serif`,
            boxShadow: "0 30px 80px rgba(0,0,0,.55)", transformOrigin: "50% 50%", border: real ? "0" : `2px solid ${danger}55` });
          c.innerHTML = S.rich(txt); return c;
        };
        const copies = (p.echoes || []).map((e) => mk(e, false));
        const real = mk(p.reply || "No worries — next time!", true);
        const tEcho = starts[i] + 0.5, tCollapse = p.collapse_at != null ? (clock.t(String(p.collapse_at), null) ?? (starts[i] + 3.2)) : starts[i] + 3.2;
        echo = (t) => {
          const col = smoother((t - tCollapse) / 0.7);
          copies.forEach((c, k) => {
            const q = outExpo((t - tEcho - k * 0.32) / 0.55) * (1 - col);
            const SP = [[-330, -150, -4], [60, -300, 5], [-60, 150, -3], [160, 250, 6], [120, 40, -5], [-200, -280, 3]];
            const sp = SP[k % SP.length];
            c.style.opacity = (q * (0.95 - k * 0.06)).toFixed(3);
            c.style.transform = `translate3d(${(q * sp[0]).toFixed(1)}px,${(q * sp[1]).toFixed(1)}px,0) rotate(${(q * sp[2]).toFixed(2)}deg) scale(${(0.9 + 0.1 * q).toFixed(3)})`;
            c.style.filter = `brightness(${(1 - 0.12 * k).toFixed(2)})`;
          });
          const rq = outExpo((t - tCollapse) / 0.5);
          real.style.opacity = rq.toFixed(3);
          real.style.transform = `translateY(${((1 - rq) * 40).toFixed(1)}px) scale(${(0.92 + 0.08 * rq).toFixed(3)})`;
        };
        if (S.fx && S.fx.cue) { (p.echoes || []).forEach((_, k) => S.fx.cue(tEcho + k * 0.32, "pop", "imagined reaction")); S.fx.cue(tCollapse, "swoosh-reverse", "reactions collapse"); }
      }
      const t0 = starts[i], t1 = i + 1 < starts.length ? starts[i + 1] : 1e9;
      const wt = words.map((_, k) => t0 + (i === 0 ? 0.35 : W * 0.8) + k * 0.085);
      if (S.fx && S.fx.cue && i > 0) { S.fx.cue(t0, "whoosh-whip", "montage cut"); S.fx.cue(t0 + W, "pop", "panel lands"); }
      if (S.fx && S.fx.cue && p.stat) S.fx.cue(t0 + W + 0.1, "boom", "stat " + p.stat);
      hooks.push((t) => {
        const vis = t >= t0 - 0.001 && t < t1 + W;
        L.style.display = vis ? "" : "none";
        if (!vis) return;
        L.style.zIndex = String(10 + i);
        // incoming whip (eased, motion-blurred), outgoing parallax handled by the next panel covering it
        let x = 0, blur = 0;
        if (i > 0 && t < t0 + W) { const u = inOut((t - t0) / W); x = (1 - u) * 1920; blur = Math.sin(Math.PI * clamp((t - t0) / W, 0, 1)) * 18; }
        if (t >= t1 && t < t1 + W) { const u = inOut((t - t1) / W); x = -u * 700; blur = Math.sin(Math.PI * u) * 14; }
        // impact settle on landing (tiny, decaying)
        const dt = t - (t0 + (i > 0 ? W : 0));
        const sh = i > 0 && dt > 0 && dt < 0.4 ? Math.exp(-dt * 10) * 8 * Math.sin(dt * 60) : 0;
        L.style.transform = `translate3d(${(x + sh).toFixed(1)}px,${(sh * 0.5).toFixed(1)}px,0)`;
        L.style.filter = blur > 0.3 ? `blur(${blur.toFixed(1)}px)` : "none";
        if (img) img.style.transform = `scale(${(1.06 + 0.08 * smoother((t - t0) / Math.max(2.5, t1 - t0 + 1))).toFixed(4)})`;
        words.forEach((w, k) => { const q = outExpo((t - wt[k]) / 0.45); w.style.opacity = q.toFixed(3); w.style.transform = `translate3d(0,${((1 - q) * 34).toFixed(1)}px,0)`; w.style.filter = q < 1 ? `blur(${((1 - q) * 8).toFixed(1)}px)` : "none"; });
        const iq = outExpo((t - t0 - 0.15) / 0.4); idx.style.opacity = iq.toFixed(3); idx.style.transform = `translateX(${((1 - iq) * -30).toFixed(1)}px)`;
        if (statEl) { const q = outExpo((t - t0 - W - 0.05) / 0.5); statEl.style.opacity = q.toFixed(3); statEl.style.transform = `scale(${(1.25 - 0.25 * q).toFixed(3)})`; statEl.style.transformOrigin = "0 100%"; }
        if (echo) echo(t);
      });
    });
    // progress ticks: which part of the sequence we're in (bottom-left, small)
    if (N > 1) {
      const ticks = A.el("div", "", root, { position: "absolute", left: "128px", bottom: "96px", display: "flex", gap: "10px", zIndex: "60" });
      const bars = panels.map(() => A.el("div", "", ticks, { width: "70px", height: "5px", borderRadius: "3px", background: "rgba(248,250,252,.25)", overflow: "hidden" }));
      const fills = bars.map((b) => A.el("div", "", b, { height: "100%", width: "100%", background: accent, transformOrigin: "0 50%" }));
      hooks.push((t) => fills.forEach((f, i) => { const a = starts[i], b = i + 1 < starts.length ? starts[i + 1] : Math.max(a + 1, clock.end); f.style.transform = `scaleX(${clamp((t - a) / (b - a), 0, 1).toFixed(3)})`; }));
    }
    if (s.source) { const src = A.el("div", "source", root, { position: "absolute", right: "70px", bottom: "40px", font: "600 23px Inter,sans-serif", color: "rgba(203,213,225,.88)", zIndex: "60" }); src.textContent = s.source; }
    S.onSeek((t) => hooks.forEach((h) => h(t)));
  },
});
