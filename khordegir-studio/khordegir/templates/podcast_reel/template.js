/* Ultra-Minimal Podcast Sliding Image Reel (podcast_reel)
   100% Full-Screen 1920x1080 Documentary B-Roll Camera Cuts & Multi-Photo Transitions
   (filmstrip-slide, card-deck, crossfade-kenburns, split-evidence) +
   Selective Per-Photo Short Text Overlays (only on selected photos, letting other shots breathe cleanly).
   100% deterministic on Stage.tl & Stage.onSeek, SCAM-safe, zoom strictly <= 1.05.
   Zero-jump continuous crossfade engine: active photo stays at opacity 1 while the incoming photo
   dissolves cleanly on top (0 -> 1) and advances along a single continuous local age so scale, X, Y,
   and opacity never snap or dip to black across any transition boundary. */
Stage.template({
  name: "podcast_reel",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const isLtr = A.th.dir === "ltr" || s.dir === "ltr";
    const dir = isLtr ? "ltr" : "rtl";
    const style = String(s.reel_style || s.reelStyle || "filmstrip-slide").trim().toLowerCase();
    const rawTextMode = String(s.shot_text_mode || s.text_mode || "selective").trim().toLowerCase();
    const textMode = (rawTextMode === "constant" || rawTextMode === "clean") ? rawTextMode : "selective";

    // Collect 2..6 active photo items (supports structured `shots` array and flat `photo1..6` + `shot_text1..6`)
    const items = Stage.T.collectSlidePhotos(s, A);
    if (items.length === 0) {
      items.push(
        { index: 0, slot: 1, src: "/assets/cafe-friends.jpg", caption: "", text: "", subtext: "", hasExplicitText: false },
        { index: 1, slot: 2, src: "/assets/coworker-office-pause.jpg", caption: "", text: "", subtext: "", hasExplicitText: false },
        { index: 2, slot: 3, src: "/assets/calm-coffee.jpg", caption: "", text: "", subtext: "", hasExplicitText: false },
        { index: 3, slot: 4, src: "/assets/podcast-duo-table.jpg", caption: "", text: "", subtext: "", hasExplicitText: false }
      );
    }

    const sayText = String(s.say || s.subtitle || s.title || "").trim();
    const sayWords = sayText.split(/\s+/).filter(Boolean);
    const estSayDur = sayWords.length > 0 ? Math.max(10, Math.min(48, (sayWords.length / 2.25) + 1.4)) : 14;
    const totalDur = Math.max(
      Number(s.duration) || 0,
      estSayDur,
      Math.max(12, items.length * 3.8)
    );
    const count = Math.max(1, items.length);
    const segDur = totalDur / count;
    const xDur = Math.min(1.15, Math.min(segDur * 0.42, Math.max(0.55, segDur * 0.28)));
    const lifeDur = segDur + xDur;
    const slideDir = isLtr ? 1 : -1;

    const root = A.el("div", "pv-root pr-viral-root is-minimal", A.root, { direction: dir });
    root.setAttribute("data-video-style", style);
    root.setAttribute("data-reel-style", style);
    root.setAttribute("data-shot-count", String(count));
    root.setAttribute("data-text-mode", textMode);
    root.setAttribute("data-font-style", String(s.font_style || s.fontStyle || "editorial-essay").trim().toLowerCase());

    // 1. Full-Bleed 1920x1080 Multi-Shot Camera Canvas
    const canvas = A.el("div", "pv-canvas pr-frame fullbleed", root);
    const kbVectors = [
      { s0: 1.006, s1: 1.044, x0: -0.55, x1: 0.55,  y0: -0.25, y1: 0.25 },
      { s0: 1.044, s1: 1.006, x0: 0.55,  x1: -0.55, y0: 0.25,  y1: -0.25 },
      { s0: 1.008, s1: 1.045, x0: -0.45, x1: 0.50,  y0: 0.25,  y1: -0.25 },
      { s0: 1.043, s1: 1.007, x0: 0.50,  x1: -0.45, y0: -0.25, y1: 0.25 },
    ];

    const shotLayers = [];
    const shotImgs = [];

    items.forEach((it, idx) => {
      const layer = A.el("div", "pv-shot-layer" + (idx === 0 ? " is-initial" : ""), canvas);
      layer.setAttribute("data-shot-index", String(idx));
      layer.style.opacity = idx === 0 ? "1" : "0";
      layer.style.zIndex = idx === 0 ? "2" : "1";
      A.field(`photo${it.slot || (idx + 1)}`, layer);

      let img = null;
      if (it.src) {
        img = document.createElement("img");
        img.className = "pv-shot-img";
        img.src = it.src;
        img.alt = "";
        img.onerror = () => img.remove();
        layer.appendChild(img);
        Stage._imgs.push(img);
      }

      shotLayers.push(layer);
      shotImgs.push(img);
    });

    // Subtle bottom-only cinema scrim (softens on pure breathing photos without text)
    const cinemaScrim = A.el("div", "pv-cinema-scrim fullbleed", root);

    // 2. Ultra-Minimal Typographic Focal Anchor
    const ltLeft = asp.isPortrait ? 48 : (A.scam ? Math.max(648, A.area.left + 12) : 96);
    const ltRight = asp.isPortrait ? 48 : 88;
    const ltWidth = Math.max(440, A.W - ltLeft - ltRight);
    const ltBottom = asp.isPortrait && A.scam && A.camRect
      ? (A.H - A.camRect[1] + 56)
      : 64;

    const lowerThird = A.el("div", "pv-lower-third", root, {
      left: ltLeft + "px",
      width: ltWidth + "px",
      bottom: ltBottom + "px",
    });

    const rawEyebrow = Stage.plain(s.eyebrow || (s._chapter_title_visible ?? (Stage.visibleLabel ? Stage.visibleLabel(s.chapter_title, s) : s.chapter_title)) || "").replace(/\/\/+/g, "·").trim();
    const shortEyebrow = rawEyebrow
      ? rawEyebrow.split("·").slice(0, 2).map((x) => x.trim()).filter(Boolean).join(" · ").slice(0, 34)
      : "";
    const rawStat = String(s.stat_value || s.statValue || s.number || "").trim();
    const rawStatLbl = Stage.plain(s.stat_label || s.statLabel || s.label || "").trim();
    const cleanStatLbl = rawStatLbl ? rawStatLbl.replace(/\s*\([^)]*\)/g, "").trim().slice(0, 46) : "";
    const rawTitle = String(s.title || "").trim();
    const plainTitle = Stage.plain(rawTitle);
    const rawSub = String(s.subtitle || "").trim();
    const plainSub = Stage.plain(rawSub).trim();
    const shortSub = (!rawStat && s.show_subtitle !== false && plainSub && plainSub !== plainTitle)
      ? (() => {
          const firstClause = plainSub.split(/(?<=[.!?؟])\s+|\s+—\s+/)[0].trim();
          return firstClause.length > 72 ? firstClause.slice(0, 69).trim() + "..." : firstClause;
        })()
      : "";

    const statShotIdx = Math.max(0, Math.min(count - 1, (Number(s.stat_shot) || 1) - 1));
    const anyExplicitShotText = items.some((p) => p.hasExplicitText);

    const buildStatRow = (parent) => {
      if (!rawStat) return;
      const statRow = A.el("div", "pv-stat-inline", parent);
      const numMatch = rawStat.match(/^([^0-9۰-۹+\-−]*?)([+\-−]?\d+(?:[.,٫]\d+)?|[۰-۹]+(?:[٫.,][۰-۹]+)?)([^0-9۰-۹]*)$/);
      const numEl = A.el("div", "pv-stat-num tnum", statRow);
      if (numMatch && A.count) {
        numEl.textContent = rawStat;
        A.count(numEl, {
          to: numMatch[2],
          from: 0,
          prefix: numMatch[1] || "",
          suffix: numMatch[3] || "",
          decimals: Stage.decOf(numMatch[2]),
          at: 0.18,
          dur: 1.45,
        });
      } else {
        numEl.innerHTML = Stage.rich(rawStat);
      }
      A.field("stat_value", numEl);
      if (cleanStatLbl) {
        const lbl = A.el("div", "pv-stat-lbl", statRow);
        lbl.textContent = cleanStatLbl;
        A.field("stat_label", lbl);
      }
    };

    const shotOverlayEls = [];
    const shotHasText = [];

    if (textMode === "constant") {
      const headBox = A.el("div", "pv-headline-box", lowerThird);
      buildStatRow(headBox);
      if (rawTitle) {
        const titlePx = asp.isPortrait
          ? (plainTitle.length > 36 ? 42 : 52)
          : (plainTitle.length > 44 ? 46 : (plainTitle.length > 26 ? 56 : 66));
        const titleEl = A.el("h1", "pv-title", headBox, { fontSize: titlePx + "px" });
        titleEl.innerHTML = Stage.rich(rawTitle);
        A.field("title", titleEl);
      }
      for (let i = 0; i < count; i += 1) {
        shotOverlayEls.push(null);
        shotHasText.push(true);
      }
    } else if (textMode === "selective") {
      const overlayStack = A.el("div", "pv-shot-overlay-stack", lowerThird);

      items.forEach((it, idx) => {
        const isStatHere = Boolean(rawStat) && idx === statShotIdx;
        let beatText = "";

        if (anyExplicitShotText) {
          beatText = it.text || "";
        } else {
          if (idx === 0) {
            beatText = rawTitle;
          } else if (idx === 2 && it.caption && it.caption !== plainTitle && it.caption.length <= 44) {
            beatText = it.caption;
          }
        }

        const hasAny = Boolean(beatText || isStatHere);
        shotHasText.push(hasAny);

        if (!hasAny) {
          shotOverlayEls.push(null);
          return;
        }

        const ov = A.el("div", "pv-shot-overlay" + (idx === 0 ? " is-initial" : ""), overlayStack);
        ov.setAttribute("data-overlay-shot", String(idx));
        ov.style.opacity = idx === 0 ? "1" : "0";
        ov.style.visibility = idx === 0 ? "visible" : "hidden";

        if (isStatHere) {
          buildStatRow(ov);
        }
        if (beatText) {
          const plainBeat = Stage.plain(beatText);
          const beatPx = asp.isPortrait
            ? (plainBeat.length > 30 ? 42 : 52)
            : (plainBeat.length > 36 ? 48 : (plainBeat.length > 22 ? 58 : 68));
          const headingTag = idx === 0 ? "h1" : "div";
          const txtEl = A.el(headingTag, "pv-title pv-shot-text", ov, { fontSize: beatPx + "px" });
          txtEl.innerHTML = Stage.rich(beatText);
          A.field(idx === 0 ? "title" : `shot_text${it.slot || (idx + 1)}`, txtEl);
        }

        shotOverlayEls.push(ov);
      });
    } else {
      for (let i = 0; i < count; i += 1) {
        shotOverlayEls.push(null);
        shotHasText.push(false);
      }
    }

    Stage.tl.fromTo(
      lowerThird,
      { opacity: 0, y: 14 },
      { opacity: 1, y: 0, duration: 0.52, ease: Stage.ease("editorial"), force3D: true },
      0
    );

    const isSlideStyle = style === "filmstrip-slide" || style === "card-deck";

    const applyShotTransform = (img, shotCycle, ageSec) => {
      if (!img) return;
      const kb = kbVectors[shotCycle % kbVectors.length];
      const p = Math.min(1, Math.max(0, ageSec / lifeDur));
      const curX = kb.x0 + (kb.x1 - kb.x0) * p;
      const curY = kb.y0 + (kb.y1 - kb.y0) * p;
      const curScale = Stage.capZoom(kb.s0 + (kb.s1 - kb.s0) * p);
      img.style.transform = `translate3d(${curX.toFixed(3)}%, ${curY.toFixed(3)}%, 0) scale(${curScale.toFixed(5)})`;
      img.style.transformOrigin = "50% 50%";
    };

    const updateOverlays = (activeIdx, nextIdx, isCrossfading, fadeAlpha) => {
      if (textMode === "clean") {
        cinemaScrim.style.opacity = "0";
        return;
      }
      if (textMode === "constant") {
        cinemaScrim.style.opacity = "0.86";
        return;
      }

      const activeHas = Boolean(shotHasText[activeIdx]);
      const nextHas = Boolean(shotHasText[nextIdx]);
      const textPresence = isCrossfading
        ? ((activeHas ? (1 - fadeAlpha) : 0) + (nextHas ? fadeAlpha : 0))
        : (activeHas ? 1 : 0);
      cinemaScrim.style.opacity = (0.86 * textPresence).toFixed(3);

      shotOverlayEls.forEach((ov, idx) => {
        if (!ov) return;
        if (idx === activeIdx) {
          const op = isCrossfading ? Math.max(0, 1 - fadeAlpha * 1.15) : 1;
          const dy = isCrossfading ? (-6 * fadeAlpha) : 0;
          ov.style.opacity = op.toFixed(4);
          ov.style.visibility = op > 0.005 ? "visible" : "hidden";
          ov.style.transform = `translate3d(0, ${dy.toFixed(2)}px, 0)`;
        } else if (idx === nextIdx && isCrossfading) {
          const op = Math.max(0, Math.min(1, (fadeAlpha - 0.12) / 0.88));
          const dy = 10 * (1 - op);
          ov.style.opacity = op.toFixed(4);
          ov.style.visibility = op > 0.005 ? "visible" : "hidden";
          ov.style.transform = `translate3d(0, ${dy.toFixed(2)}px, 0)`;
        } else {
          ov.style.opacity = "0";
          ov.style.visibility = "hidden";
          ov.style.transform = "translate3d(0, 10px, 0)";
        }
      });
    };

    const updateAtTime = (t) => {
      const numT = Math.max(0, Number(t) || 0);

      if (count === 1) {
        if (shotLayers[0]) {
          shotLayers[0].style.opacity = "1";
          shotLayers[0].style.zIndex = "2";
          shotLayers[0].style.visibility = "visible";
          shotLayers[0].style.transform = "translate3d(0, 0, 0)";
        }
        if (shotImgs[0]) {
          const kb = kbVectors[0];
          const wave = 0.5 - 0.5 * Math.cos((numT / Math.max(8, totalDur)) * Math.PI);
          const curX = kb.x0 + (kb.x1 - kb.x0) * wave;
          const curY = kb.y0 + (kb.y1 - kb.y0) * wave;
          const curScale = Stage.capZoom(kb.s0 + (kb.s1 - kb.s0) * wave);
          shotImgs[0].style.transform = `translate3d(${curX.toFixed(3)}%, ${curY.toFixed(3)}%, 0) scale(${curScale.toFixed(5)})`;
          shotImgs[0].style.transformOrigin = "50% 50%";
        }
        updateOverlays(0, 0, false, 0);
        return;
      }

      const cycleIndex = Math.floor(numT / segDur);
      const activeShotIdx = cycleIndex % count;
      const nextShotIdx = (cycleIndex + 1) % count;
      const timeInShot = numT - cycleIndex * segDur;
      const crossfadeStart = segDur - xDur;
      const isCrossfading = timeInShot >= crossfadeStart;
      const fadeP = isCrossfading ? Math.min(1, Math.max(0, (timeInShot - crossfadeStart) / xDur)) : 0;
      const fadeAlpha = 0.5 - 0.5 * Math.cos(fadeP * Math.PI);

      const activeAge = cycleIndex === 0 ? timeInShot : (xDur + timeInShot);
      const nextAge = isCrossfading ? (timeInShot - crossfadeStart) : 0;
      const shiftPct = isSlideStyle
        ? (style === "card-deck" ? 2.4 * slideDir : 1.8 * slideDir) * (1 - fadeAlpha)
        : 0;

      shotLayers.forEach((layer, idx) => {
        if (idx === activeShotIdx) {
          layer.style.opacity = "1";
          layer.style.zIndex = "2";
          layer.style.visibility = "visible";
          layer.style.transform = "translate3d(0, 0, 0)";
          applyShotTransform(shotImgs[idx], cycleIndex, activeAge);
        } else if (idx === nextShotIdx && isCrossfading) {
          layer.style.opacity = fadeAlpha.toFixed(4);
          layer.style.zIndex = "3";
          layer.style.visibility = "visible";
          layer.style.transform = isSlideStyle ? `translate3d(${shiftPct.toFixed(3)}%, 0, 0)` : "translate3d(0, 0, 0)";
          applyShotTransform(shotImgs[idx], cycleIndex + 1, nextAge);
        } else {
          layer.style.opacity = "0";
          layer.style.zIndex = "1";
          layer.style.visibility = "hidden";
          layer.style.transform = "translate3d(0, 0, 0)";
        }
      });

      updateOverlays(activeShotIdx, nextShotIdx, isCrossfading, fadeAlpha);
    };

    updateAtTime(0);
    Stage.onSeek(updateAtTime);

    s.duration = Math.round(totalDur * 10) / 10;
  },
});
