/* map_pin — location card (viral-v2). The camera flies from the whole map into the place, a pin drops with a
   bounce and a shadow, ripple rings pulse, a leader line draws to a label card (place, region, coordinates,
   one fact) and an optional round photo pops in.
   Map: `map` (any image) or the bundled dark world map. Pin position: `x`/`y` in % of the map image (exact), or
   `lat`/`lon` (approximate equirectangular fit for the bundled map — use x/y for precision on your own map).
   Fields: place*, region, fact, lat, lon, x, y, zoom (1–4, default 2.4), image, map, pin_at. Pure function of t. */
Stage.template({
  name: "map_pin",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK) throw new Error("map_pin needs stage/viral-kit.js");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.place, s.region, s.fact], name: "map_pin" });
    const W = 1920, H = 1080;
    const mapSrc = s.map || VK.asset("world-map-dark.jpg");
    const lat = s.lat != null ? VK.toNum(s.lat) : null, lon = s.lon != null ? VK.toNum(s.lon) : null;
    // calibration of the bundled map (khordegir/assets/world-map-dark.jpg): lon 0 ≈ 48 %, 30° ≈ 7.65 % ; lat 0 ≈ 59 %, 30° ≈ 15 %
    let px = s.x != null ? VK.toNum(s.x) : lon != null ? 48 + lon * 0.255 : 50;
    let py = s.y != null ? VK.toNum(s.y) : lat != null ? 59 - lat * 0.5 : 45;
    px = VK.clamp(px, 2, 98) / 100 * W; py = VK.clamp(py, 2, 98) / 100 * H;
    const zoom = VK.clamp(Number(s.zoom) || 2.4, 1, 4);
    const cam = VK.div(X.root, { position: "absolute", left: "0", top: "0", width: W + "px", height: H + "px", transformOrigin: "0 0" });
    VK.img(cam, X.res(mapSrc), { filter: "saturate(1.1) contrast(1.05)" });
    VK.div(cam, { position: "absolute", inset: "0", background: "radial-gradient(ellipse at 50% 50%, transparent 40%, rgba(0,0,0,.55) 100%)" });
    // pin + ripples live in screen space (crisp at any zoom)
    const layer = VK.div(X.root, { position: "absolute", inset: "0" });
    const rings = [0, 1, 2].map(() => VK.div(layer, { position: "absolute", width: "40px", height: "40px", marginLeft: "-20px", marginTop: "-20px", borderRadius: "50%", border: `4px solid ${X.accent}`, opacity: "0" }));
    const shadow = VK.div(layer, { position: "absolute", width: "60px", height: "18px", marginLeft: "-30px", marginTop: "-9px", borderRadius: "50%", background: "rgba(0,0,0,.6)", filter: "blur(4px)", opacity: "0" });
    const pin = VK.div(layer, { position: "absolute", width: "84px", height: "112px", marginLeft: "-42px", marginTop: "-108px", opacity: "0", transformOrigin: "50% 100%" });
    pin.innerHTML = `<svg width="84" height="112" viewBox="0 0 84 112"><path d="M42 110 C42 110 4 66 4 40 A38 38 0 1 1 80 40 C80 66 42 110 42 110 Z" fill="${X.accent}" stroke="#0B0F17" stroke-width="4"/><circle cx="42" cy="40" r="15" fill="#0B0F17"/></svg>`;
    const svg = VK.svg(layer);
    // label card on the start side, away from the pin
    const cardW = 640;
    const pinScreenX = X.fa ? 640 : 1280; // where the camera parks the pin (end side of the text)
    const pinScreenY = 600;
    const card = VK.div(X.root, { position: "absolute", top: "250px", [X.start]: "110px", width: cardW + "px", padding: "40px 46px", borderRadius: "30px", background: "rgba(8,11,18,.86)", border: "2px solid rgba(255,255,255,.12)", boxShadow: "0 40px 100px rgba(0,0,0,.6)", backdropFilter: "blur(10px)" });
    let photo = null;
    if (s.image) { photo = VK.div(card, { width: "190px", height: "190px", borderRadius: "50%", overflow: "hidden", position: "relative", border: `6px solid ${X.accent}`, marginBottom: "24px" }); VK.img(photo, X.res(s.image)); }
    const eb = VK.eyebrow(X, card, s.eyebrow || X.label("Location", "موقعیت"));
    const name = VK.div(card, { marginTop: "12px", font: `900 ${X.fa ? 84 : 80}px/1.1 ${X.display}`, color: "#fff" }, "t-hero");
    VK.rich(name, s.place || ""); VK.fit(name, { maxW: cardW - 92, min: 48 });
    let reg = null;
    if (s.region) { reg = VK.div(card, { marginTop: "8px", font: `700 ${X.fa ? 38 : 36}px/1.3 ${X.font}`, color: X.muted }); VK.rich(reg, s.region); }
    let coord = null;
    if (lat != null && lon != null) {
      coord = VK.div(card, { marginTop: "18px", font: `700 28px/1 ${X.font}`, color: X.accent, direction: "ltr", textAlign: X.fa ? "right" : "left", letterSpacing: ".04em" });
      const f = (v, p, n) => `${VK.num(Math.abs(v), 2, X.dir, false)}° ${v >= 0 ? p : n}`;
      coord.textContent = `${f(lat, "N", "S")}  ·  ${f(lon, "E", "W")}`;
    }
    let fact = null;
    if (s.fact) { fact = VK.div(card, { marginTop: "22px", paddingTop: "22px", borderTop: "2px solid rgba(255,255,255,.1)", font: `500 ${X.fa ? 36 : 34}px/1.5 ${X.font}`, color: "rgba(248,250,252,.9)" }, "t-body"); VK.rich(fact, s.fact); VK.fit(fact, { maxH: 220, min: 26 }); }

    const tFly = 0.2, flyD = 1.6;
    const tPin = Math.max(tFly + flyD - 0.25, X.clock.t(s.pin_at, 0) || 0);
    const tCard = tPin + 0.45;
    X.cue(tFly, "whoosh-silk", "map flight"); X.cue(tPin + 0.25, "pop", "pin lands"); X.cue(tCard, "swish", "label");
    X.hold(Math.max(X.clock.end + 0.4, tCard + 2));
    // camera target: pin at (pinScreenX, pinScreenY), clamped so the map always covers the frame
    const camAt = (k) => {
      let tx = pinScreenX - px * k, ty = pinScreenY - py * k;
      tx = VK.clamp(tx, W - W * k, 0); ty = VK.clamp(ty, H - H * k, 0);
      return { tx, ty };
    };
    let anchor = null;
    X.seek((t) => {
      const u = VK.tw(t, tFly, flyD, "inOutCubic");
      const k = VK.lerp(1.0, zoom, u) * (1 + 0.02 * E.inOutCubic((t - tFly - flyD) / 10));
      const { tx, ty } = camAt(k);
      const k0 = camAt(1);
      const cx = VK.lerp(k0.tx, tx, u), cy = VK.lerp(k0.ty, ty, u);
      cam.style.transform = `translate3d(${cx.toFixed(1)}px,${cy.toFixed(1)}px,0) scale(${k.toFixed(4)})`;
      const sx = cx + px * k, sy = cy + py * k;
      // pin drop
      const d = VK.tw(t, tPin, 0.55, "spring");
      [pin, shadow].forEach((e) => { e.style.left = sx.toFixed(1) + "px"; e.style.top = sy.toFixed(1) + "px"; });
      pin.style.opacity = t >= tPin ? "1" : "0";
      pin.style.transform = `translate3d(0,${((1 - d) * -320).toFixed(1)}px,0) scale(${(1 + 0.12 * VK.pulse(t, tPin + 0.25, 0.04, 0.3)).toFixed(3)},${(1 - 0.12 * VK.pulse(t, tPin + 0.25, 0.04, 0.3)).toFixed(3)})`;
      shadow.style.opacity = (0.8 * E.smooth((t - tPin) / 0.4)).toFixed(3);
      shadow.style.transform = `scale(${(0.4 + 0.6 * d).toFixed(3)})`;
      rings.forEach((r, i) => {
        const ph = t - tPin - 0.3 - i * 0.55;
        const c = ph >= 0 ? (ph % 1.65) / 1.65 : -1;
        r.style.left = sx.toFixed(1) + "px"; r.style.top = sy.toFixed(1) + "px";
        r.style.opacity = c < 0 ? "0" : (0.9 * (1 - c)).toFixed(3);
        r.style.transform = `scale(${(1 + c * 5).toFixed(3)})`;
      });
      // card + leader line
      const cu = VK.tw(t, tCard, 0.7, "outQuint");
      VK.set(card, { o: E.smooth((t - tCard) / 0.3), x: (1 - cu) * 60 * X.sign * -1, s: 0.97 + 0.03 * cu });
      eb.update(t, tCard + 0.1);
      VK.rise(name, t, tCard + 0.15, { dist: 26 });
      if (reg) VK.rise(reg, t, tCard + 0.3, { dist: 20 });
      if (coord) VK.rise(coord, t, tCard + 0.4, { dist: 14 });
      if (fact) VK.rise(fact, t, tCard + 0.55, { dist: 20 });
      if (photo) { const pu = VK.tw(t, tCard + 0.25, 0.5, "outBack"); VK.set(photo, { o: E.smooth((t - tCard - 0.25) / 0.2), s: 0.6 + 0.4 * pu }); }
      if (!anchor && t >= tCard) { const r = VK.rect(card); anchor = { x: X.fa ? r.x : r.x + r.w, y: r.y + 120 }; }
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      if (anchor) {
        const lu = VK.tw(t, tCard + 0.2, 0.6, "outQuint");
        const ex = sx, ey = sy - 60;
        const mx = VK.lerp(anchor.x, ex, 0.5);
        const p = VK.path(svg, `M ${anchor.x.toFixed(1)} ${anchor.y.toFixed(1)} C ${mx.toFixed(1)} ${anchor.y.toFixed(1)}, ${mx.toFixed(1)} ${ey.toFixed(1)}, ${ex.toFixed(1)} ${ey.toFixed(1)}`, { stroke: X.accent, "stroke-width": 4, "stroke-dasharray": "2 12" });
        p.setAttribute("stroke-dasharray", `${(p.len * lu).toFixed(1)} ${p.len}`);
        p.removeAttribute("stroke-dashoffset");
        VK.svgEl(svg, "circle", { cx: anchor.x, cy: anchor.y, r: 8 * lu, fill: X.accent });
      }
    });
  },
});
