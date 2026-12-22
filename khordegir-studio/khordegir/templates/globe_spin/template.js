/* globe_spin — a dotted 3D globe spins to a country (viral-more; Kurzgesagt / Johnny Harris opener). The globe
   (orthographic projection of a 1.5° land mask, every dot shaded by how much it faces the camera) rotates from
   `from_lon` to the target, tilts to its latitude and pushes in; the target's dots light up in the accent, a pin
   ring pulses and a label card (place, region, fact) lands on the start side.
   Target: `place` (a known city/country name, e.g. Tehran / تهران / Paris) or `lat` + `lon`. Fields: place, lat, lon,
   label, region, fact, eyebrow, radius (degrees lit, default 5), from_lon, land_at. Canvas, pure function of t. */
Stage.template({
  name: "globe_spin",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("globe_spin needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.label || s.place, s.region, s.fact], name: "globe_spin" });
    VK.backdrop(X, null, { glow: false });
    const tgt = VK.geo(s) || { lat: 32.4, lon: 53.7 };
    const rad = VK.clamp(Number(s.radius) || 5, 1, 30);
    const cv = VK.canvas(X.root);
    const g = cv.g;
    const GX = X.fa ? 590 : 1330, GY = 540;
    // stars (seeded, static)
    const rs = VK.rng("globe-stars");
    const stars = Array.from({ length: 140 }, () => [rs() * 1920, rs() * 1080, rs() * 1.6 + 0.3, rs() * 0.6 + 0.2]);
    const land = VK.landPoints();
    const lit = land.map((p) => VK.geoDist(p, tgt) < rad * 111);
    const card = VK.div(X.root, { position: "absolute", top: "50%", [X.start]: "120px", width: "660px", transform: "translateY(-50%)", padding: "44px 50px", borderRadius: "30px", background: "rgba(8,11,18,.78)", border: "2px solid rgba(255,255,255,.12)", backdropFilter: "blur(8px)", opacity: "0" });
    const eb = VK.eyebrow(X, card, s.eyebrow || X.label("Where", "کجا"));
    const nm = VK.div(card, { marginTop: "12px", font: `900 ${X.fa ? 96 : 90}px/1.1 ${X.display}`, color: "#fff" }, "t-hero"); VK.rich(nm, s.label || s.place || ""); VK.fit(nm, { maxW: 560, min: 50 });
    let reg = null; if (s.region) { reg = VK.div(card, { marginTop: "8px", font: `700 ${X.fa ? 40 : 38}px/1.3 ${X.font}`, color: X.muted }); VK.rich(reg, s.region); }
    let fact = null; if (s.fact) { fact = VK.div(card, { marginTop: "22px", paddingTop: "22px", borderTop: "2px solid rgba(255,255,255,.1)", font: `500 ${X.fa ? 38 : 36}px/1.5 ${X.font}`, color: "rgba(248,250,252,.9)" }, "t-body"); VK.rich(fact, s.fact); VK.fit(fact, { maxH: 240, min: 26 }); }
    const fromLon = s.from_lon != null ? VK.toNum(s.from_lon) : tgt.lon - 150;
    const tLand = Math.max(2.2, X.at(s.land_at, 2.6));
    const tSpin0 = 0.1;
    X.cue(tSpin0, "whoosh-silk", "globe spins"); X.cue(tLand, "pop", "target lights"); X.cue(tLand + 0.4, "swish", "label");
    X.hold(Math.max(X.clock.end + 0.4, tLand + 2.4));
    X.seek((t) => {
      const u = VK.tw(t, tSpin0, tLand - tSpin0, "inOutCubic");
      const lon0 = VK.lerp(fromLon, tgt.lon, u) + 2.5 * E.smooth((t - tLand) / 6); // slow drift after landing
      const lat0 = VK.lerp(8, VK.clamp(tgt.lat, -45, 45) * 0.85, u);
      const zoomU = VK.tw(t, tLand - 0.6, 1.6, "inOutCubic");
      const R = VK.lerp(350, 430, zoomU) * (0.92 + 0.08 * VK.tw(t, 0, 0.8, "outQuint"));
      g.clearRect(0, 0, 1920, 1080);
      stars.forEach(([x, y, r, a]) => { g.globalAlpha = a; g.fillStyle = "#cbd5e1"; g.fillRect(x, y, r, r); });
      g.globalAlpha = E.smooth(t / 0.35);
      // atmosphere + ocean
      let gr = g.createRadialGradient(GX, GY, R * 0.92, GX, GY, R * 1.28);
      gr.addColorStop(0, "rgba(56,189,248,.35)"); gr.addColorStop(1, "rgba(56,189,248,0)");
      g.fillStyle = gr; g.beginPath(); g.arc(GX, GY, R * 1.28, 0, Math.PI * 2); g.fill();
      gr = g.createRadialGradient(GX - R * 0.35, GY - R * 0.4, R * 0.1, GX, GY, R);
      gr.addColorStop(0, "#16325A"); gr.addColorStop(1, "#060D1C");
      g.fillStyle = gr; g.beginPath(); g.arc(GX, GY, R, 0, Math.PI * 2); g.fill();
      // graticule
      g.strokeStyle = "rgba(148,163,184,.12)"; g.lineWidth = 1.5;
      for (let la = -60; la <= 60; la += 30) { g.beginPath(); let pen = false; for (let lo = -180; lo <= 180; lo += 4) { const p = VK.ortho(la, lo, lat0, lon0); if (p.z > 0) { const x = GX + p.x * R, y = GY + p.y * R; if (pen) g.lineTo(x, y); else g.moveTo(x, y); pen = true; } else pen = false; } g.stroke(); }
      for (let lo = -180; lo < 180; lo += 30) { g.beginPath(); let pen = false; for (let la = -88; la <= 88; la += 4) { const p = VK.ortho(la, lo, lat0, lon0); if (p.z > 0) { const x = GX + p.x * R, y = GY + p.y * R; if (pen) g.lineTo(x, y); else g.moveTo(x, y); pen = true; } else pen = false; } g.stroke(); }
      // land dots
      const on = E.smooth((t - tLand) / 0.4);
      const dr = R * 0.0078;
      for (let i = 0; i < land.length; i += 1) {
        const p = VK.ortho(land[i].lat, land[i].lon, lat0, lon0);
        if (p.z <= 0.02) continue;
        const sh = 0.35 + 0.65 * p.z;
        if (lit[i] && on > 0) { g.fillStyle = `rgba(255,214,0,${(0.4 + 0.6 * on).toFixed(3)})`; g.beginPath(); g.arc(GX + p.x * R, GY + p.y * R, dr * (1 + 0.35 * on), 0, Math.PI * 2); g.fill(); continue; }
        g.fillStyle = `rgba(${Math.round(140 + 80 * sh)},${Math.round(170 + 60 * sh)},${Math.round(190 + 50 * sh)},${(0.25 + 0.7 * sh).toFixed(3)})`;
        g.fillRect(GX + p.x * R - dr, GY + p.y * R - dr, dr * 2, dr * 2);
      }
      // terminator shade
      gr = g.createRadialGradient(GX - R * 0.3, GY - R * 0.35, R * 0.2, GX, GY, R * 1.02);
      gr.addColorStop(0, "rgba(0,0,0,0)"); gr.addColorStop(1, "rgba(0,0,0,.45)");
      g.fillStyle = gr; g.beginPath(); g.arc(GX, GY, R, 0, Math.PI * 2); g.fill();
      // pin rings
      const tp = VK.ortho(tgt.lat, tgt.lon, lat0, lon0);
      if (t >= tLand && tp.z > 0) {
        const px = GX + tp.x * R, py = GY + tp.y * R;
        for (let k = 0; k < 3; k += 1) { const ph = ((t - tLand) * 0.9 + k / 3) % 1; g.strokeStyle = `rgba(255,214,0,${(1 - ph).toFixed(3)})`; g.lineWidth = 4; g.beginPath(); g.arc(px, py, 12 + ph * 70, 0, Math.PI * 2); g.stroke(); }
        g.fillStyle = "#FFD600"; g.beginPath(); g.arc(px, py, 11, 0, Math.PI * 2); g.fill();
        g.strokeStyle = "#0B0F17"; g.lineWidth = 4; g.stroke();
      }
      g.globalAlpha = 1;
      const uc = VK.tw(t, tLand + 0.4, 0.7, "outQuint");
      card.style.opacity = E.smooth((t - tLand - 0.4) / 0.3).toFixed(3);
      card.style.transform = `translate3d(${((1 - uc) * 60 * X.sign).toFixed(1)}px,-50%,0)`;
      eb.update(t, tLand + 0.45);
      if (reg) VK.rise(reg, t, tLand + 0.6, { dist: 16 });
      if (fact) VK.rise(fact, t, tLand + 0.8, { dist: 16 });
    });
  },
});
