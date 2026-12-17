/* zoom_to_detail — documentary callout on a photo or document (viral-v1): the full image, then on the narration
   word the camera pushes into a detail, a hand-drawn circle (or box) draws around it, an arrow + label points at
   it, the rest of the frame darkens. Optional caption lands lower-left.
   Fields: image*, focus {x,y} in % of the image (default 50/50), zoom (1–2.5, default 1.8), radius (px at 1×,
   default 150), ring_aspect (ring width/height, ~3–4 for a line of text), shape (circle|box), label, label_side (left|right), at (word that triggers the zoom), eyebrow,
   caption, caption_at, source. Pure function of t. */
Stage.template({
  name: "zoom_to_detail",
  build(s, A) {
    const S = Stage;
    const accent = A.color("accent");
    const clock = S.sayClock ? S.sayClock(s) : { t: (n, f) => f, end: 5 };
    const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
    const smooth = (u) => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };
    const smoother = (u) => { u = clamp(u, 0, 1); return u * u * u * (u * (u * 6 - 15) + 10); };
    const res = (p) => (p && typeof A.resolveUrl === "function" ? A.resolveUrl(p) : p);
    const root = A.el("div", "zd-root fullbleed", A.root, { position: "absolute", inset: "0", overflow: "hidden", background: "#05070b", direction: "ltr" });
    root.setAttribute("data-cine-keep", "1");
    // `_callout` (project loader, focus.py) = where the ring really goes, already in % of the FRAME (cover crop
    // accounted for) and checked against the picture; ring:false = no clear subject → gentle push-in, no ring/arrow/pop.
    const co = s._callout && typeof s._callout === "object" ? s._callout : null;
    const f = s.focus && typeof s.focus === "object" ? s.focus : {};
    const fx = clamp(Number(co ? co.x : (f.x ?? s.focus_x ?? 50)), 0, 100), fy = clamp(Number(co ? co.y : (f.y ?? s.focus_y ?? 50)), 0, 100);
    // ring: false = a plain push-in (no ring, no arrow): the picture is not real evidence (PRINCIPLES #22)
    const ringOn = s.ring !== false && (!co || co.ring !== false);
    const Z = ringOn ? clamp(Number(s.zoom) || 1.8, 1, 2.5) : Math.min(1.25, clamp(Number(s.zoom) || 1.8, 1, 2.5));
    const R = Number(co && co.r) || Number(s.radius) || 150;
    const world = A.el("div", "", root, { position: "absolute", left: "0", top: "0", width: "1920px", height: "1080px", transformOrigin: "0 0" });
    const img = document.createElement("img"); img.src = res(s.image || s.photo || ""); img.alt = "";
    Object.assign(img.style, { position: "absolute", inset: "0", width: "100%", height: "100%", objectFit: "cover" });
    img.onerror = () => img.remove(); world.appendChild(img); if (S._imgs) S._imgs.push(img);
    const px = (fx / 100) * 1920, py = (fy / 100) * 1080;
    // darken everything but the detail (radial hole that follows the zoom)
    const shade = A.el("div", "", root, { position: "absolute", inset: "0", pointerEvents: "none", opacity: 0 });
    const NS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(NS, "svg"); svg.setAttribute("width", "1920"); svg.setAttribute("height", "1080");
    Object.assign(svg.style, { position: "absolute", left: "0", top: "0", overflow: "visible", pointerEvents: "none" });
    root.appendChild(svg);
    const ring = document.createElementNS(NS, "path");
    ring.setAttribute("fill", "none"); ring.setAttribute("stroke", accent); ring.setAttribute("stroke-width", "9"); ring.setAttribute("stroke-linecap", "round");
    svg.appendChild(ring);
    const arrow = document.createElementNS(NS, "path");
    arrow.setAttribute("fill", "none"); arrow.setAttribute("stroke", accent); arrow.setAttribute("stroke-width", "8"); arrow.setAttribute("stroke-linecap", "round"); arrow.setAttribute("stroke-linejoin", "round");
    svg.appendChild(arrow);
    const side = s.label_side || (fx > 55 ? "left" : "right");
    const lab = s.label ? A.el("div", "t-h1 zd-label", root, { position: "absolute", font: "900 50px/1.08 Montserrat,Vazirmatn,sans-serif", color: "#F8FAFC", maxWidth: "620px", textShadow: "0 4px 28px rgba(0,0,0,.85)", opacity: 0, textAlign: side === "left" ? "right" : "left" }) : null;
    if (lab) lab.innerHTML = S.rich(s.label);
    if (s.eyebrow) { const e = A.el("div", "t-eyebrow", root, { position: "absolute", left: "120px", top: "84px", font: "800 26px/1 Inter,sans-serif", letterSpacing: ".22em", color: accent, textShadow: "0 2px 12px rgba(0,0,0,.8)" }); e.textContent = String(s.eyebrow).toUpperCase(); }
    const cap = s.caption ? A.el("div", "t-h1", root, { position: "absolute", left: "120px", right: "700px", bottom: "110px", font: "800 44px/1.2 Inter,Montserrat,sans-serif", color: "#F8FAFC", textShadow: "0 4px 26px rgba(0,0,0,.85)", opacity: 0 }) : null;
    if (cap) cap.innerHTML = S.rich(s.caption);
    const tZ = s.at ? (clock.t(String(s.at), 0.8) ?? 0.8) : 0.8;
    const tCap = s.caption_at ? (clock.t(String(s.caption_at), tZ + 1.2) ?? tZ + 1.2) : tZ + 1.2;
    const box = s.shape === "box";
    // ring_aspect = width / height of the ring (a text line on a document is wide: 3–4; default circle 1.18, box 1.5)
    const RA = clamp(Number(s.ring_aspect) || (box ? 1.5 : 1.18), 0.5, 6);
    // hand-drawn ellipse: slightly over-rotated so it reads as a marker stroke
    const ringPath = (cx, cy, r, u) => {
      if (box) { const w = r * RA, h = r; return `M ${cx - w} ${cy - h} L ${cx + w} ${cy - h} L ${cx + w} ${cy + h} L ${cx - w} ${cy + h} Z`; }
      const steps = 64, a0 = -2.2, span = Math.PI * 2 * 1.08 * u;
      let d = "";
      for (let i = 0; i <= steps; i += 1) { const a = a0 + (span * i) / steps; const rr = r * (1 + 0.04 * Math.sin(a * 3)); d += `${i ? "L" : "M"} ${(cx + rr * RA * Math.cos(a)).toFixed(1)} ${(cy + rr * Math.sin(a)).toFixed(1)} `; }
      return d;
    };
    S.onSeek((t) => {
      const u = smoother((t - tZ + 0.1) / 0.9);
      const z = 1 + (Z - 1) * u;
      let ox = 960 - px * z, oy = 540 - py * z;
      ox = clamp(ox * u + 0 * (1 - u), 1920 - 1920 * z, 0); oy = clamp(oy * u, 1080 - 1080 * z, 0);
      world.style.transform = `translate(${ox.toFixed(2)}px,${oy.toFixed(2)}px) scale(${z.toFixed(4)})`;
      // detail centre on screen after the zoom
      const sx = ox + px * z, sy = oy + py * z, r = R * z / Math.max(1, Z) * 1.0;
      const d = smooth((t - tZ - 0.6) / 0.5);
      shade.style.opacity = ((ringOn ? 0.9 : 0.35) * d).toFixed(3);
      shade.style.background = `radial-gradient(ellipse ${(r * RA * 1.27).toFixed(0)}px ${(r * 1.25).toFixed(0)}px at ${sx.toFixed(0)}px ${sy.toFixed(0)}px, rgba(0,0,0,0) 70%, rgba(3,5,9,.72) 100%)`;
      const ru = smooth((t - tZ - 0.7) / 0.55);
      ring.setAttribute("d", ringOn && ru > 0 ? ringPath(sx, sy, r, box ? 1 : ru) : "");
      ring.style.opacity = box ? ru.toFixed(3) : "1";
      if (lab) {
        const lq = smooth((t - tZ - 1.1) / 0.45);
        const lx = side === "left" ? sx - r * RA - 140 : sx + r * RA + 140;
        const ly = clamp(sy - r - 40, 140, 860);
        lab.style.opacity = lq.toFixed(3);
        if (side === "left") { lab.style.right = (1920 - lx + 20).toFixed(0) + "px"; lab.style.left = "auto"; } else { lab.style.left = (lx + 20).toFixed(0) + "px"; }
        lab.style.top = (ly - 60).toFixed(0) + "px";
        const ax = side === "left" ? sx - r * 1.12 : sx + r * 1.12, ay = sy - r * 0.35;
        const aq = smooth((t - tZ - 1.0) / 0.4);
        const ex = lx + (ax - lx) * aq, ey = ly + (ay - ly) * aq;
        const hx = (ex - lx), hy = (ey - ly), hl = Math.hypot(hx, hy) || 1, ux = hx / hl, uy = hy / hl;
        arrow.setAttribute("d", ringOn && aq > 0.02 ? `M ${lx} ${ly} Q ${(lx + ex) / 2} ${Math.min(ly, ey) - 60} ${ex} ${ey} M ${ex} ${ey} L ${(ex - 26 * ux - 16 * uy).toFixed(1)} ${(ey - 26 * uy + 16 * ux).toFixed(1)} M ${ex} ${ey} L ${(ex - 26 * ux + 16 * uy).toFixed(1)} ${(ey - 26 * uy - 16 * ux).toFixed(1)}` : "");
      }
      if (cap) { const q = smooth((t - tCap) / 0.5); cap.style.opacity = q.toFixed(3); cap.style.transform = `translateY(${((1 - q) * 22).toFixed(1)}px)`; }
    });
    if (S.fx && S.fx.cue) { S.fx.cue(tZ - 0.05, "whoosh", "zoom to detail"); if (ringOn) S.fx.cue(tZ + 0.75, "pop", "circle drawn"); }
    S.tl.to({}, { duration: Math.max(3, clock.end + 0.5) }, 0);
  },
});
