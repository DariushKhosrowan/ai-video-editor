/* vhs_archive — archival footage look (viral-more; documentary "found footage" device). look vhs: chroma-split
   ghost copies, scanlines, a rolling tracking band, tape-noise tear on the cut, the "PLAY ▶" OSD and a camcorder
   date stamp + running timecode. look film: sepia print, gate weave, flicker, seeded scratches and dust, sprocket
   strips running past both edges, the date as a burned-in caption. Everything derives from t (seeded per frame).
   Fields: image*, date, time, look (vhs|film), caption, place. Pure function of t. */
Stage.template({
  name: "vhs_archive",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("vhs_archive needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.caption, s.place], name: "vhs_archive" });
    const film = s.look === "film";
    X.root.style.background = "#000";
    const key = s._seed || "vhs";
    const plate = VK.div(X.root, { position: "absolute", inset: film ? "0 120px" : "0", overflow: "hidden" });
    const src = s.image ? X.res(s.image) : null;
    const main = src ? VK.img(plate, src, { filter: film ? "sepia(.7) contrast(1.15) brightness(.95) saturate(.8)" : "saturate(1.35) contrast(1.08) blur(1.1px)" }) : null;
    let ghR = null, ghC = null;
    if (src && !film) {
      ghR = VK.img(plate, src, { mixBlendMode: "screen", opacity: ".45", filter: "blur(1.5px) sepia(1) saturate(6) hue-rotate(-50deg)" });
      ghC = VK.img(plate, src, { mixBlendMode: "screen", opacity: ".35", filter: "blur(1.5px) sepia(1) saturate(6) hue-rotate(150deg)" });
    }
    const scan = VK.div(plate, { position: "absolute", inset: "0", backgroundImage: film ? "none" : "repeating-linear-gradient(0deg, rgba(0,0,0,.28) 0 2px, transparent 2px 4px)" });
    const band = VK.div(plate, { position: "absolute", left: "0", right: "0", height: "70px", background: "linear-gradient(transparent, rgba(255,255,255,.16) 40%, rgba(255,255,255,.05) 60%, transparent)", mixBlendMode: "screen", display: film ? "none" : "block" });
    const noise = VK.canvas(plate, 480, 270, { width: "100%", height: "100%", mixBlendMode: "screen", opacity: ".22", imageRendering: "pixelated" });
    VK.div(plate, { position: "absolute", inset: "0", background: film ? "radial-gradient(ellipse at 50% 50%, transparent 45%, rgba(40,20,0,.7) 100%)" : "radial-gradient(ellipse at 50% 50%, transparent 55%, rgba(0,0,0,.6) 100%)" });
    const sprockets = [];
    if (film) {
      ["left", "right"].forEach((side) => {
        const strip = VK.div(X.root, { position: "absolute", top: "-200px", bottom: "-200px", [side]: "0", width: "120px", background: "#0A0806" });
        const holes = VK.div(strip, { position: "absolute", left: "34px", width: "52px", top: "0", bottom: "0", backgroundImage: "linear-gradient(#E9DCC0 0 0)", WebkitMaskImage: "repeating-linear-gradient(180deg, #000 0 56px, transparent 56px 100px)", maskImage: "repeating-linear-gradient(180deg, #000 0 56px, transparent 56px 100px)", opacity: ".85", borderRadius: "8px" });
        sprockets.push(holes);
      });
    }
    const scratches = VK.svg(plate);
    const osd = VK.div(X.root, { position: "absolute", inset: film ? "0 120px" : "0", pointerEvents: "none", font: `700 52px/1 "DejaVu Sans Mono", "Courier New", monospace`, color: "#F4F4F4", textShadow: "3px 3px 0 rgba(0,0,0,.7), 0 0 12px rgba(255,255,255,.35)" });
    const play = VK.div(osd, { position: "absolute", left: "90px", top: "70px", direction: "ltr", display: film ? "none" : "block" }); play.textContent = "PLAY ▶";
    const sp = VK.div(osd, { position: "absolute", left: "90px", bottom: "80px", fontSize: "40px", direction: "ltr", display: film ? "none" : "block" }); sp.textContent = "SP";
    const stamp = VK.div(osd, { position: "absolute", right: "90px", bottom: "70px", textAlign: "right", direction: "ltr", color: film ? "#FFE8B0" : "#FFB347", lineHeight: "1.25" });
    const dateLine = VK.div(stamp, { unicodeBidi: "isolate" }); dateLine.textContent = s.date || "JUN 12 1998";
    const timeLine = VK.div(stamp, {});
    const t0s = (() => { const m = String(s.time || "21:47:03").replace(/[۰-۹]/g, (d) => "۰۱۲۳۴۵۶۷۸۹".indexOf(d)).match(/(\d+):(\d+)(?::(\d+))?/); return m ? (+m[1]) * 3600 + (+m[2]) * 60 + (+(m[3] || 0)) : 0; })();
    let cap = null;
    if (s.caption || s.place) {
      cap = VK.div(X.root, { position: "absolute", top: "70px", [X.start]: film ? "200px" : "110px", maxWidth: "1100px", padding: "18px 30px", background: "rgba(0,0,0,.55)", borderInlineStart: `8px solid ${X.accent}`, direction: X.dir });
      if (s.place) { const pl = VK.div(cap, { font: `700 ${X.fa ? 32 : 30}px/1.2 ${X.font}`, color: X.accent }); VK.rich(pl, s.place); }
      if (s.caption) { const c = VK.div(cap, { font: `800 ${X.fa ? 48 : 44}px/1.3 ${X.font}`, color: "#fff" }); VK.rich(c, s.caption); }
      VK.fit(cap, { maxH: 260, min: 28 });
    }
    X.cue(0, film ? "vinyl-stop" : "glitch-zap", "tape starts"); if (cap) X.cue(0.6, "swish", "caption");
    X.hold(Math.max(X.clock.end + 0.4, 4));
    X.seek((t) => {
      const f = Math.floor(t * 24);
      const r = VK.rng(`${key}:${f}`);
      // opening tear (0–0.45 s): horizontal offset slices via clip + jitter
      const tear = 1 - E.smooth(t / 0.45);
      const jx = (r() - 0.5) * 60 * tear, wy = film ? (r() - 0.5) * 4 : 0;
      const k = 1.04 + 0.04 * E.inOutCubic(t / 12);
      if (main) main.style.transform = `translate3d(${jx.toFixed(1)}px,${wy.toFixed(1)}px,0) scale(${k.toFixed(4)})`;
      if (ghR) { ghR.style.transform = `translate3d(${(jx + 7).toFixed(1)}px,0,0) scale(${k.toFixed(4)})`; ghC.style.transform = `translate3d(${(jx - 6).toFixed(1)}px,1px,0) scale(${k.toFixed(4)})`; }
      plate.style.filter = film ? `brightness(${(0.92 + r() * 0.12).toFixed(3)})` : `brightness(${(0.97 + r() * 0.06).toFixed(3)})`;
      plate.style.opacity = E.smooth(t / 0.15).toFixed(3);
      band.style.top = (((t * 260) % 1400) - 200).toFixed(1) + "px";
      // noise (seeded per frame)
      const g = noise.g, n = 480 * 270, id = g.createImageData(480, 270), d = id.data;
      const rn = VK.rng(`${key}:n:${f}`);
      for (let i = 0; i < n; i += 4) { const v = rn() < (0.06 + tear * 0.4) ? 255 * rn() : 0; for (let q = 0; q < 4 && i + q < n; q += 1) { d[(i + q) * 4] = v; d[(i + q) * 4 + 1] = v; d[(i + q) * 4 + 2] = v; d[(i + q) * 4 + 3] = 255; } }
      g.putImageData(id, 0, 0);
      // film scratches + dust
      while (scratches.firstChild) scratches.removeChild(scratches.firstChild);
      if (film) {
        const ns = Math.floor(r() * 3);
        for (let i = 0; i < ns; i += 1) { const x = r() * 1680; VK.svgEl(scratches, "line", { x1: x, y1: 0, x2: x + (r() - 0.5) * 20, y2: 1080, stroke: "rgba(255,245,220,.35)", "stroke-width": 1 + r() * 2 }); }
        for (let i = 0; i < 6; i += 1) VK.svgEl(scratches, "circle", { cx: r() * 1680, cy: r() * 1080, r: 1 + r() * 4, fill: r() < 0.5 ? "rgba(0,0,0,.6)" : "rgba(255,240,210,.5)" });
        sprockets.forEach((h) => { h.style.transform = `translate3d(0,${((t * 240) % 100).toFixed(1)}px,0)`; });
      }
      play.style.opacity = t < 2.2 ? (Math.floor(t * 2) % 2 === 0 ? "1" : "0") : "0";
      const clock = t0s + Math.floor(t);
      const hh = Math.floor(clock / 3600) % 24, mm = Math.floor(clock / 60) % 60, ss = clock % 60;
      timeLine.textContent = film ? "" : `${String(hh).padStart(2, "0")}:${String(mm).padStart(2, "0")}:${String(ss).padStart(2, "0")}`;
      stamp.style.opacity = E.smooth((t - 0.3) / 0.2).toFixed(3);
      if (cap) VK.rise(cap, t, 0.6, { dist: 16 });
    });
  },
});
