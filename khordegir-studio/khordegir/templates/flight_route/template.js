/* flight_route — a journey on a dotted map (viral-more; Johnny Harris / travel-doc device). The camera frames the
   route, then a plane (or car/ship) flies the great-circle arc stop to stop, each leg starting on the word that names
   its destination; a dashed trail draws behind it, every stop drops a pin + label, and a distance odometer counts the
   kilometres travelled. Stops: `place` (known city name) or lat/lon. Fields: stops* [{place, lat, lon, label, at}],
   title, mode (plane|car|ship), unit (km|mi), show_distance. Canvas map, pure function of t. */
Stage.template({
  name: "flight_route",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("flight_route needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const stops = VK.items(s.stops).map((o) => Object.assign({}, o, VK.geo(o) || { lat: 0, lon: 0 })).slice(0, 5);
    const X = VK.ctx(s, A, { texts: stops.map((o) => o.label || o.place).concat([s.title]), name: "flight_route" });
    VK.backdrop(X, null, { glow: false });
    const cv = VK.canvas(X.root), g = cv.g;
    // densified great-circle legs
    const legs = [];
    for (let i = 1; i < stops.length; i += 1) {
      const a = stops[i - 1], b = stops[i], pts = [];
      for (let k = 0; k <= 60; k += 1) pts.push(VK.slerpGeo(a, b, k / 60));
      for (let k = 1; k < pts.length; k += 1) { while (pts[k].lon - pts[k - 1].lon > 180) pts[k].lon -= 360; while (pts[k].lon - pts[k - 1].lon < -180) pts[k].lon += 360; }
      legs.push({ pts, km: VK.geoDist(a, b) });
    }
    const all = legs.flatMap((l) => l.pts).concat(stops);
    const minLon = Math.min(...all.map((p) => p.lon)), maxLon = Math.max(...all.map((p) => p.lon));
    const minLat = Math.min(...all.map((p) => p.lat)), maxLat = Math.max(...all.map((p) => p.lat));
    const cLon = (minLon + maxLon) / 2, cLat = (minLat + maxLat) / 2;
    const top = s.title ? 150 : 60;
    const k1 = VK.clamp(Math.min(1400 / Math.max(1, maxLon - minLon), (1080 - top - 160) / Math.max(1, maxLat - minLat)) * 0.8, 4, 14);
    const proj = (p, k, cx, cy) => [960 + (p.lon - cx) * k, (top + 1000) / 2 + 20 - (p.lat - cy) * k];
    let title = null;
    if (s.title) { title = VK.div(X.root, { position: "absolute", top: "44px", [X.start]: "110px", font: `900 ${X.fa ? 70 : 66}px/1.15 ${X.display}`, color: "#fff", textShadow: "0 6px 30px rgba(0,0,0,.8)" }, "t-hero"); VK.rich(title, s.title); VK.fit(title, { maxW: 1300, min: 40 }); }
    const odo = s.show_distance === false || s.show_distance === "false" ? null : VK.div(X.root, { position: "absolute", bottom: "50px", [X.end]: "90px", padding: "18px 34px", borderRadius: "20px", background: "rgba(8,11,18,.82)", border: "2px solid rgba(255,255,255,.12)", display: "flex", alignItems: "baseline", gap: "16px", direction: X.dir });
    let odoN = null;
    if (odo) { odoN = VK.div(odo, { font: `900 64px/1 ${X.display}`, color: X.accent, direction: "ltr", fontVariantNumeric: "tabular-nums" }); VK.div(odo, { font: `700 32px/1 ${X.font}`, color: X.muted }).textContent = s.unit === "mi" ? X.label("miles", "مایل") : X.label("km", "کیلومتر"); }
    const unitK = s.unit === "mi" ? 0.621371 : 1;
    const labels = stops.map((o, i) => {
      const l = VK.div(X.root, { position: "absolute", left: "0", top: "0", padding: "10px 22px", borderRadius: "14px", background: i === 0 ? "rgba(248,250,252,.95)" : X.accent, color: "#0B0F17", font: `800 ${X.fa ? 34 : 32}px/1.15 ${X.font}`, whiteSpace: "nowrap", opacity: "0", boxShadow: "0 10px 30px rgba(0,0,0,.5)" });
      VK.rich(l, o.label || o.place || ""); return l;
    });
    const glyph = s.mode === "car" ? "🚗" : s.mode === "ship" ? "🚢" : "✈";
    // times: leg i (to stop i+1) starts on that stop's word, else evenly
    const tStart = [];
    let last = 0.5;
    legs.forEach((l, i) => { const t = X.at(stops[i + 1].at, null); last = Math.max(t != null ? t - 0.2 : last + (i ? 2.2 : 0.4), last + (i ? 1.4 : 0)); tStart.push(last); });
    const legDur = legs.map((l) => VK.clamp(0.9 + l.km / 4000, 1.1, 2.6));
    tStart.forEach((t0, i) => { X.cue(t0, "whoosh-silk", "leg"); X.cue(t0 + legDur[i], "pop", "arrive"); });
    const tEnd = tStart.length ? tStart[tStart.length - 1] + legDur[legDur.length - 1] : 1;
    X.hold(Math.max(X.clock.end + 0.4, tEnd + 1.8));
    const land = VK.landPoints();
    const totalKm = legs.reduce((a, l) => a + l.km, 0);
    X.seek((t) => {
      // camera: slow push from 0.82× to 1× of the fitting zoom, drifting toward the plane
      const z = VK.lerp(0.84, 1, VK.tw(t, 0, Math.max(2, tEnd), "inOutCubic"));
      const k = k1 * z;
      let plane = null, ang = 0, km = 0, li = -1;
      legs.forEach((l, i) => {
        const u = VK.tw(t, tStart[i], legDur[i], "inOutCubic");
        if (t >= tStart[i]) { li = i; km += l.km * u; }
        if (t >= tStart[i] && u < 1) { const f = u * (l.pts.length - 1), j = Math.min(l.pts.length - 2, Math.floor(f)), r = f - j; const a = l.pts[j], b = l.pts[j + 1]; plane = { lat: VK.lerp(a.lat, b.lat, r), lon: VK.lerp(a.lon, b.lon, r) }; ang = Math.atan2(-(b.lat - a.lat), b.lon - a.lon); }
      });
      const fol = plane ? 0.18 : 0;
      const cx = VK.lerp(cLon, plane ? plane.lon : cLon, fol), cy = VK.lerp(cLat, plane ? plane.lat : cLat, fol);
      g.clearRect(0, 0, 1920, 1080);
      g.globalAlpha = E.smooth(t / 0.4);
      const step = VK.LAND_STEP * k, dr = VK.clamp(step * 0.34, 1.2, 7);
      const lon0 = cx - 1000 / k - 2, lon1 = cx + 1000 / k + 2, lat0 = cy - 600 / k - 2, lat1 = cy + 600 / k + 2;
      g.fillStyle = "rgba(148,163,184,.55)";
      for (let i = 0; i < land.length; i += 1) {
        const p = land[i];
        if (p.lat < lat0 || p.lat > lat1) continue;
        for (const off of [0, -360, 360]) { const lo = p.lon + off; if (lo < lon0 || lo > lon1) continue; const [x, y] = proj({ lat: p.lat, lon: lo }, k, cx, cy); g.beginPath(); g.arc(x, y, dr, 0, Math.PI * 2); g.fill(); }
      }
      // trails
      legs.forEach((l, i) => {
        if (t < tStart[i]) return;
        const u = VK.tw(t, tStart[i], legDur[i], "inOutCubic");
        const n = Math.max(1, Math.round(u * (l.pts.length - 1)));
        g.save(); g.setLineDash([16, 14]); g.lineWidth = 6; g.strokeStyle = X.accent; g.shadowColor = X.accent; g.shadowBlur = 14;
        g.beginPath(); l.pts.slice(0, n + 1).forEach((p, j) => { const [x, y] = proj(p, k, cx, cy); if (j) g.lineTo(x, y); else g.moveTo(x, y); }); g.stroke(); g.restore();
      });
      // stops
      stops.forEach((o, i) => {
        const tA = i === 0 ? 0.25 : tStart[i - 1] + legDur[i - 1];
        const [x, y] = proj(o, k, cx, cy);
        const u = VK.tw(t, tA, 0.45, "outBack");
        if (t >= tA) {
          g.fillStyle = i === 0 ? "#F8FAFC" : X.accent; g.beginPath(); g.arc(x, y, 14 * Math.min(1.2, u), 0, Math.PI * 2); g.fill();
          g.strokeStyle = "#0B0F17"; g.lineWidth = 5; g.stroke();
          const ph = ((t - tA) * 0.8) % 1; g.strokeStyle = `rgba(255,214,0,${(0.7 * (1 - ph)).toFixed(3)})`; g.lineWidth = 3; g.beginPath(); g.arc(x, y, 16 + ph * 50, 0, Math.PI * 2); g.stroke();
        }
        const lb = labels[i];
        lb.style.opacity = E.smooth((t - tA - 0.1) / 0.25).toFixed(3);
        const w = lb.offsetWidth;
        const above = y > 300;
        lb.style.transform = `translate3d(${VK.clamp(x - w / 2, 30, 1890 - w).toFixed(1)}px,${(above ? y - 86 : y + 30).toFixed(1)}px,0) scale(${(0.8 + 0.2 * Math.min(1, u)).toFixed(3)})`;
      });
      if (plane) {
        const [x, y] = proj(plane, k, cx, cy);
        g.save(); g.translate(x, y);
        if (glyph === "✈") { g.rotate(ang); g.fillStyle = "#fff"; g.shadowColor = "rgba(0,0,0,.6)"; g.shadowBlur = 12; g.font = "64px sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText("✈", 0, 0); }
        else { g.font = "60px 'Noto Color Emoji', sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; if (Math.cos(ang) < 0) g.scale(-1, 1); g.fillText(glyph, 0, 0); }
        g.restore();
      }
      g.globalAlpha = 1;
      if (odoN) { odoN.textContent = VK.num(Math.round(km * unitK), 0, X.dir); odo.style.opacity = E.smooth((t - (tStart[0] || 0.5)) / 0.3).toFixed(3); }
      if (title) VK.rise(title, t, 0.1, { dist: 24 });
    });
  },
});
