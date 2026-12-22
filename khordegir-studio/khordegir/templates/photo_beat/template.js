/* Cinema Photo Beat (photo_beat) — 1 Full-Bleed Animated Photo Per Slide
   Zero presentation-slide clutter (no eyebrows, no progress bars, no chapter rails, no cards).
   Designed for fast-paced ~5-second teleprompter beats where the creator advances each photo
   manually while reading, with continuous smooth zoom-in / zoom-out / pan cinema motion and
   optional ultra-short viral YouTuber display typography on key beats only. */
Stage.template({
  name: "photo_beat",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const isLtr = A.th.dir === "ltr" || s.dir === "ltr";
    const dir = isLtr ? "ltr" : "rtl";

    const rawPhoto = String(s.photo || s.image || s.photo1 || "").trim();
    const photoSrc = rawPhoto ? (A && typeof A.resolveUrl === "function" ? A.resolveUrl(rawPhoto) : rawPhoto) : "/assets/cafe-friends.jpg";

    const motion = String(s.motion || "zoom-in").trim().toLowerCase();
    const fontStyle = String(s.font_style || s.fontStyle || "viral-sans").trim().toLowerCase();
    const textPos = String(s.text_position || s.textPosition || "lower").trim().toLowerCase();

    const sayText = String(s.say || "").trim();
    const sayWords = sayText.split(/\s+/).filter(Boolean).length;
    const estDur = sayWords > 0 ? Math.max(3.5, Math.min(10, sayWords / 2.4)) : 5;
    const baseDur = Math.max(3.5, Number(s.duration) || estDur);
    // Motion cycle period is smooth and unhurried so even if the host pauses longer than 5s it keeps breathing without jumping
    const motionPeriod = Math.max(7.5, baseDur * 1.45);

    const root = A.el("div", "pb-root", A.root, { direction: dir });
    root.setAttribute("data-motion", motion);
    root.setAttribute("data-font-style", fontStyle);
    root.setAttribute("data-text-pos", textPos);

    // 1. 100% Pure Full-Bleed Cinema Photo Canvas
    const canvas = A.el("div", "pb-canvas fullbleed", root);
    // Calm cinema (edit_style: calm, stage/calm.js): eased end-to-end camera moves, focal push-ins, traverses,
    // 2–3 cross-dissolving shots (photos or muted PD/CC clips) per beat. Legacy / fast formats keep the code below.
    const calmRig = Stage.calm && Stage.calm.isOn(s) ? Stage.calm.rig(canvas, s, A, baseDur) : null;
    const img = document.createElement("img");
    img.className = "pb-photo";
    img.src = photoSrc;
    img.alt = "";
    img.onerror = () => img.remove();
    if (!calmRig) {
      canvas.appendChild(img);
      Stage._imgs.push(img);
      A.field("photo", canvas);
    }

    // Cinema camera vectors (strictly zoom <= 1.05 so edges never clip and motion feels filmic)
    const motionVectors = {
      "zoom-in":   { s0: 1.004, s1: 1.048, x0: -0.35, x1: 0.35,  y0: -0.18, y1: 0.18 },
      "zoom-out":  { s0: 1.048, s1: 1.004, x0: 0.35,  x1: -0.35, y0: 0.18,  y1: -0.18 },
      "pan-right": { s0: 1.032, s1: 1.042, x0: -0.95, x1: 0.95,  y0: -0.12, y1: 0.12 },
      "pan-left":  { s0: 1.042, s1: 1.032, x0: 0.95,  x1: -0.95, y0: 0.12,  y1: -0.12 },
      "drift-up":  { s0: 1.012, s1: 1.046, x0: -0.25, x1: 0.25,  y0: 0.58,  y1: -0.58 },
      "static":    { s0: 1.005, s1: 1.005, x0: 0,     x1: 0,     y0: 0,     y1: 0 },
    };
    const vec = motionVectors[motion] || motionVectors["zoom-in"];

    const updatePhotoAt = (t) => {
      const numT = Math.max(0, Number(t) || 0);
      // Smooth continuous cosine oscillation: moves cleanly from start -> end during beat,
      // and gracefully reverses if held longer in live teleprompter mode — ZERO jump!
      const wave = 0.5 - 0.5 * Math.cos((numT / motionPeriod) * Math.PI);
      const curX = vec.x0 + (vec.x1 - vec.x0) * wave;
      const curY = vec.y0 + (vec.y1 - vec.y0) * wave;
      const curScale = Stage.capZoom(vec.s0 + (vec.s1 - vec.s0) * wave);
      img.style.transform = `translate3d(${curX.toFixed(3)}%, ${curY.toFixed(3)}%, 0) scale(${curScale.toFixed(5)})`;
      img.style.transformOrigin = "50% 50%";
    };

    // 2. Ultra-Short Special Viral YouTuber Text (ONLY if this beat has explicit text or research stat!)
    const rawText = String(s.text || "").trim();
    const plainText = Stage.plain(rawText);
    const rawStat = String(s.stat_value || s.statValue || "").trim();
    const statLabel = Stage.plain(s.stat_label || s.statLabel || "").trim().slice(0, 42);
    const hasOverlay = Boolean(rawText || rawStat);

    if (hasOverlay) {
      // Soft focused shadow gradient ONLY behind the typography — never dims the whole frame
      const scrim = A.el("div", `pb-text-scrim fullbleed pos-${textPos}`, root);
      Stage.tl.fromTo(scrim, { opacity: 0 }, { opacity: 1, duration: 0.35, ease: "power2.out" }, 0);

      const leftBound = asp.isPortrait ? 52 : (A.scam ? Math.max(660, A.area.left + 20) : 96);
      const rightBound = asp.isPortrait ? 52 : 96;
      const boxWidth = Math.max(440, A.W - leftBound - rightBound);

      const anchorStyle = textPos === "center"
        ? {
            left: leftBound + "px",
            width: boxWidth + "px",
            top: asp.isPortrait ? "42%" : "50%",
            transform: "translateY(-50%)",
            alignItems: "center",
            textAlign: "center",
          }
        : {
            left: leftBound + "px",
            width: boxWidth + "px",
            bottom: (asp.isPortrait && A.scam && A.camRect ? (A.H - A.camRect[1] + 54) : 78) + "px",
            alignItems: isLtr ? "flex-start" : "flex-end",
            textAlign: isLtr ? "left" : "right",
          };

      const anchor = A.el("div", `pb-text-anchor font-${fontStyle} pos-${textPos}`, root, anchorStyle);

      if (rawStat) {
        const statRow = A.el("div", "pb-stat-row", anchor);
        const numMatch = rawStat.match(/^([^0-9۰-۹+\-−]*?)([+\-−]?\d+(?:[.,٫]\d+)?|[۰-۹]+(?:[٫.,][۰-۹]+)?)([^0-9۰-۹]*)$/);
        const numEl = A.el("div", "pb-stat-num tnum", statRow);
        if (numMatch && A.count) {
          numEl.textContent = rawStat;
          A.count(numEl, {
            to: numMatch[2],
            from: 0,
            prefix: numMatch[1] || "",
            suffix: numMatch[3] || "",
            decimals: Stage.decOf(numMatch[2]),
            at: 0.1,
            dur: 1.15,
          });
        } else {
          numEl.innerHTML = Stage.rich(rawStat);
        }
        A.field("stat_value", numEl);
        if (statLabel) {
          const lbl = A.el("div", "pb-stat-lbl", statRow);
          lbl.textContent = statLabel;
          A.field("stat_label", lbl);
        }
      }

      if (rawText) {
        const len = plainText.length;
        const basePx = fontStyle === "cinema-impact"
          ? (asp.isPortrait ? (len > 24 ? 54 : 68) : (len > 30 ? 64 : (len > 18 ? 78 : 92)))
          : (asp.isPortrait ? (len > 26 ? 44 : 56) : (len > 34 ? 52 : (len > 20 ? 64 : 76)));
        const txtEl = A.el("div", "pb-viral-text", anchor, { fontSize: basePx + "px" });
        txtEl.innerHTML = Stage.rich(rawText);
        A.field("text", txtEl);

        Stage.tl.fromTo(
          txtEl,
          { opacity: 0, y: 22, scale: 0.94, filter: "blur(6px)" },
          { opacity: 1, y: 0, scale: 1, filter: "blur(0px)", duration: 0.44, ease: "power3.out", force3D: true },
          0.08
        );
      }
    }

    if (!calmRig) {
      updatePhotoAt(0);
      Stage.onSeek(updatePhotoAt);
    }
    s.duration = Math.round(baseDur * 10) / 10;
  },
});
