/* Podcast Sliding Image Reel (podcast_reel) — Full-Bleed Viral YouTube Podcast Video Edition
   100% Full-Screen 1920x1080 Documentary B-Roll Camera Cuts & Multi-Photo Transitions
   (filmstrip-slide, card-deck, crossfade-kenburns, split-evidence) +
   4-Cam Live Monitor Strip + Cinema Lower-Third Chyron + Live Word-by-Word Viral Podcast Subtitles.
   100% deterministic on Stage.tl & Stage.onSeek, SCAM-safe, zoom strictly <= 1.052. */
Stage.template({
  name: "podcast_reel",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const isLtr = A.th.dir === "ltr" || s.dir === "ltr";
    const dir = isLtr ? "ltr" : "rtl";
    const style = String(s.reel_style || s.reelStyle || "filmstrip-slide").trim().toLowerCase();

    // Collect 2..6 active photo items (supports both photo1..photo6 and image/secondary_photo/photo3/photo4)
    const items = [];
    for (let i = 1; i <= 6; i += 1) {
      const p = i === 1 ? (s.photo1 || s.image) : (i === 2 ? (s.photo2 || s.secondary_photo) : s[`photo${i}`]);
      const cap = i === 1 ? (s.caption1 || s.image_caption) : s[`caption${i}`];
      if ((p && String(p).trim()) || (cap && String(cap).trim())) {
        items.push({
          slot: i,
          src: p ? String(p).trim() : "",
          cap: cap ? String(cap).trim() : "",
        });
      }
    }
    if (items.length === 0) {
      items.push(
        { slot: 1, src: "/assets/cafe-friends.jpg", cap: isLtr ? "Shot 01 — Real-world conversation moment" : "صحنهٔ ۱ — لحظهٔ شروع" },
        { slot: 2, src: "/assets/coworker-office-pause.jpg", cap: isLtr ? "Shot 02 — Holding a calm boundary" : "صحنهٔ ۲ — حفظ مرزبندی آرام" },
        { slot: 3, src: "/assets/calm-coffee.jpg", cap: isLtr ? "Shot 03 — Five quiet seconds at the table" : "صحنهٔ ۳ — مکث پنج ثانیه‌ای" },
        { slot: 4, src: "/assets/podcast-duo-table.jpg", cap: isLtr ? "Shot 04 — Studio behavioral breakdown" : "صحنهٔ ۴ — جمع‌بندی استودیویی" }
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
    const count = items.length;
    const segDur = totalDur / count;
    const xDur = Math.min(1.05, Math.max(0.55, segDur * 0.24));
    const slideDir = isLtr ? 1 : -1;

    const root = A.el("div", "pv-root pr-viral-root", A.root, { direction: dir });
    root.setAttribute("data-video-style", style);
    root.setAttribute("data-reel-style", style);
    root.setAttribute("data-shot-count", String(count));

    // 1. Full-Bleed 1920x1080 Multi-Shot Camera Canvas
    const canvas = A.el("div", "pv-canvas pr-frame fullbleed", root);
    const shotLayers = [];
    const kenBurnsVectors = [
      { s0: 1.0,   s1: 1.050, x0: -0.8, x1: 0.8,  y0: -0.4, y1: 0.4 },
      { s0: 1.048, s1: 1.0,   x0: 0.9,  x1: -0.7, y0: 0.4,  y1: -0.4 },
      { s0: 1.008, s1: 1.052, x0: -0.5, x1: 0.9,  y0: 0.5,  y1: -0.5 },
      { s0: 1.046, s1: 1.004, x0: 0.7,  x1: -0.8, y0: -0.5, y1: 0.4 },
    ];

    items.forEach((it, idx) => {
      const layer = A.el("div", "pv-shot-layer" + (idx === 0 ? " is-initial" : ""), canvas);
      layer.setAttribute("data-shot-index", String(idx));
      A.field(`photo${it.slot}`, layer);

      if (style === "split-evidence" && count >= 2) {
        layer.classList.add("is-split-pair");
        const secItem = items[(idx + 1) % count];
        const secBox = A.el("div", "pv-shot-secondary", layer);
        if (secItem.src) {
          const secImg = document.createElement("img");
          secImg.className = "pv-shot-img";
          secImg.src = secItem.src;
          secImg.alt = secItem.cap || "";
          secImg.onerror = () => secImg.remove();
          secBox.appendChild(secImg);
          Stage._imgs.push(secImg);
        }

        const priBox = A.el("div", "pv-shot-primary", layer);
        if (it.src) {
          const priImg = document.createElement("img");
          priImg.className = "pv-shot-img";
          priImg.src = it.src;
          priImg.alt = it.cap || "";
          priImg.onerror = () => priImg.remove();
          priBox.appendChild(priImg);
          Stage._imgs.push(priImg);

          const kb = kenBurnsVectors[idx % kenBurnsVectors.length];
          Stage.tl.fromTo(
            priImg,
            { scale: Stage.capZoom(kb.s0), xPercent: kb.x0, yPercent: kb.y0 },
            { scale: Stage.capZoom(kb.s1), xPercent: kb.x1, yPercent: kb.y1, duration: segDur + xDur, ease: "none", force3D: true },
            Math.max(0, idx * segDur - (idx > 0 ? xDur * 0.4 : 0))
          );
        }
      } else {
        if (it.src) {
          const img = document.createElement("img");
          img.className = "pv-shot-img";
          img.src = it.src;
          img.alt = it.cap || "";
          img.onerror = () => img.remove();
          layer.appendChild(img);
          Stage._imgs.push(img);

          const kb = kenBurnsVectors[idx % kenBurnsVectors.length];
          Stage.tl.fromTo(
            img,
            { scale: Stage.capZoom(kb.s0), xPercent: kb.x0, yPercent: kb.y0 },
            { scale: Stage.capZoom(kb.s1), xPercent: kb.x1, yPercent: kb.y1, duration: segDur + xDur, ease: "none", force3D: true },
            Math.max(0, idx * segDur - (idx > 0 ? xDur * 0.4 : 0))
          );
        }
      }

      if (idx > 0) {
        const transAt = Math.max(0.2, idx * segDur - xDur * 0.5);
        if (style === "filmstrip-slide" || style === "card-deck") {
          const shiftPct = style === "card-deck" ? 8 * slideDir : 6 * slideDir;
          Stage.tl.fromTo(
            layer,
            { opacity: 0, xPercent: shiftPct },
            { opacity: 1, xPercent: 0, duration: xDur, ease: "power3.inOut", immediateRender: false, force3D: true },
            transAt
          );
        } else {
          Stage.tl.fromTo(
            layer,
            { opacity: 0 },
            { opacity: 1, duration: xDur, ease: "sine.inOut", immediateRender: false },
            transAt
          );
        }
      }
      shotLayers.push(layer);
    });

    // Directional cinema scrim leaving top/center 70% crystal-clear
    A.el("div", "pv-cinema-scrim fullbleed", root);

    // 2. Top Broadcast Matte Bar (REC Bug + Episode / Chapter)
    const topBar = A.el("div", "pv-matte-top fullbleed", root);
    const recBug = A.el("div", "pv-rec-bug", topBar);
    A.el("span", "pv-rec-dot", recBug);
    const showName = (s.podcast && (s.podcast.showTitle || s.podcast.show)) || (isLtr ? "ENGLISH CONVEY PODCAST" : "پادکست استودیو");
    const epTag = s.episode || (s.act ? `ACT 0${s.act}` : "EP 01");
    A.el("span", "", recBug).textContent = `${showName} · ${epTag}`;
    A.el("span", "pv-rec-sep", recBug).textContent = "//";
    const chapSpan = A.el("span", "pv-rec-chapter", recBug);
    chapSpan.textContent = Stage.plain(s.chapter_title || s.eyebrow || (isLtr ? "DOCUMENTARY ESSAY" : "روایت مستند")).slice(0, 48);

    // 3. Top-Right 4-Camera Live Director Monitor Strip
    const monStrip = A.el("div", "pv-director-strip", root);
    const monCells = [];
    items.slice(0, 4).forEach((it, idx) => {
      const cell = A.el("div", "pv-mon-cell" + (idx === 0 ? " is-active" : ""), monStrip);
      if (it.src) {
        const ti = document.createElement("img");
        ti.src = it.src;
        ti.alt = "";
        ti.onerror = () => ti.remove();
        cell.appendChild(ti);
      }

      const tag = A.el("span", "pv-mon-tag", cell);
      tag.textContent = isLtr ? `CAM ${idx + 1}` : `شات ${Stage.fa(String(idx + 1))}`;

      const prog = A.el("div", "pv-mon-prog", cell);
      const fill = A.el("div", "pv-mon-prog-fill", prog);
      Stage.tl.fromTo(
        fill,
        { scaleX: 0 },
        { scaleX: 1, duration: segDur, ease: "none", force3D: true },
        idx * segDur
      );
      monCells.push(cell);
    });

    // 4. Optional Zero-to-N Count-Up Stat Super-Graphic
    const rawStat = s.stat_value || s.statValue || s.number || "";
    if (rawStat && String(rawStat).trim()) {
      const statBox = A.el("div", "pv-stat-super", root);
      const kicker = A.el("div", "pv-stat-kicker", statBox);
      kicker.textContent = isLtr ? "RESEARCH DATA · VERIFIED" : "یافتهٔ پژوهشی";

      const statStr = String(rawStat).trim();
      const numMatch = statStr.match(/^([^0-9۰-۹+\-−]*?)([+\-−]?\d+(?:[.,٫]\d+)?|[۰-۹]+(?:[٫.,][۰-۹]+)?)([^0-9۰-۹]*)$/);
      const numEl = A.el("div", "pv-stat-num tnum", statBox);
      if (numMatch && A.count) {
        numEl.textContent = statStr;
        A.count(numEl, {
          to: numMatch[2],
          from: 0,
          prefix: numMatch[1] || "",
          suffix: numMatch[3] || "",
          decimals: Stage.decOf(numMatch[2]),
          at: 0.2,
          dur: 1.55,
        });
      } else {
        numEl.innerHTML = Stage.rich(statStr);
      }
      A.field("stat_value", numEl);

      const statLblText = s.stat_label || s.statLabel || s.label || "";
      if (statLblText) {
        const lbl = A.el("div", "pv-stat-lbl", statBox);
        lbl.innerHTML = Stage.rich(statLblText);
        A.field("stat_label", lbl);
      }
      Stage.tl.fromTo(
        statBox,
        { opacity: 0, y: 18, scale: 0.96 },
        { opacity: 1, y: 0, scale: 1, duration: 0.85, ease: Stage.ease("editorial"), force3D: true },
        0.22
      );
    }

    // 5. SCAM-Safe Upper-Left Scene Beat Monitor (strictly above camera box y < 700 when SCAM is active)
    let scamBeatTextEl = null;
    let scamBeatCounterEl = null;
    if (A.scam && !asp.isPortrait && A.W >= 1600) {
      const scamCtx = A.el("div", "pv-scam-context", root);
      const kRow = A.el("div", "pv-scam-kicker", scamCtx);
      A.el("span", "", kRow).textContent = isLtr ? "ON-SCREEN SCENE BEAT" : "سکانس فعال ویدیو";
      scamBeatCounterEl = A.el("span", "tnum", kRow);
      scamBeatCounterEl.textContent = isLtr ? `SHOT 01 / 0${count}` : `شات ۱ از ${Stage.fa(String(count))}`;

      scamBeatTextEl = A.el("div", "pv-scam-beat-text", scamCtx);
      scamBeatTextEl.textContent = items[0]?.cap || "";
      Stage.tl.fromTo(
        scamCtx,
        { opacity: 0, x: -16 },
        { opacity: 1, x: 0, duration: 0.78, ease: Stage.ease("editorial"), force3D: true },
        0.18
      );
    }

    // 6. Cinema Lower-Third Chyron (SCAM-safe horizontal placement)
    const ltLeft = asp.isPortrait ? 44 : (A.scam ? Math.max(636, A.area.left) : 72);
    const ltRight = asp.isPortrait ? 44 : 72;
    const ltWidth = Math.max(440, A.W - ltLeft - ltRight);
    const ltBottom = asp.isPortrait && A.scam && A.camRect
      ? (A.H - A.camRect[1] + 132)
      : 128;

    const lowerThird = A.el("div", "pv-lower-third", root, {
      left: ltLeft + "px",
      width: ltWidth + "px",
      bottom: ltBottom + "px",
    });

    const shotBanner = A.el("div", "pv-shot-banner", lowerThird);
    const shotBadge = A.el("span", "pv-shot-badge tnum", shotBanner);
    shotBadge.textContent = isLtr ? `SHOT 01 / 0${count}` : `شات ۰۱ / ۰${Stage.fa(String(count))}`;
    const shotDesc = A.el("span", "pv-shot-desc", shotBanner);
    shotDesc.textContent = items[0]?.cap || "";
    A.field("caption1", shotDesc);

    const headBox = A.el("div", "pv-headline-box", lowerThird);
    if (s.eyebrow) {
      const ey = A.el("div", "pv-eyebrow", headBox);
      ey.innerHTML = Stage.rich(s.eyebrow);
      A.field("eyebrow", ey);
    }

    const plainTitle = Stage.plain(s.title || "");
    const titlePx = asp.isPortrait
      ? (plainTitle.length > 44 ? 38 : 44)
      : (plainTitle.length > 56 ? 42 : (plainTitle.length > 40 ? 48 : 56));
    const titleEl = A.el("h1", "pv-title", headBox, { fontSize: titlePx + "px" });
    titleEl.innerHTML = Stage.rich(s.title || "");
    A.field("title", titleEl);

    const subText = s.subtitle || (items[1] && items[1].cap) || "";
    if (subText) {
      const subEl = A.el("div", "pv-subtitle", headBox);
      subEl.innerHTML = Stage.rich(subText);
      A.field("subtitle", subEl);
    }

    Stage.tl.fromTo(
      lowerThird,
      { opacity: 0, y: 22 },
      { opacity: 1, y: 0, duration: 0.85, ease: Stage.ease("editorial"), force3D: true },
      0.15
    );

    // 7. Live Word-by-Word Viral Podcast Subtitles Bar synced to s.say
    const subBottom = asp.isPortrait && A.scam && A.camRect
      ? (A.H - A.camRect[1] + 34)
      : 32;
    const subBar = A.el("div", "pv-viral-subtitles", root, {
      left: ltLeft + "px",
      width: ltWidth + "px",
      bottom: subBottom + "px",
    });

    const eqWrap = A.el("div", "pv-sub-eq", subBar);
    const eqBars = [];
    for (let b = 0; b < 9; b += 1) {
      const bar = A.el("span", "pv-sub-eq-bar", eqWrap);
      eqBars.push(bar);
    }

    const subTextEl = A.el("div", "pv-sub-text", subBar);
    if (s.source) {
      const srcEl = A.el("div", "pv-sub-source", subBar);
      srcEl.textContent = Stage.plain(s.source).slice(0, 42);
    }

    const words = sayWords.length > 0
      ? sayWords
      : Stage.plain(s.subtitle || s.title || "").split(/\s+/).filter(Boolean);
    const chunkSize = 8;
    const chunks = [];
    for (let i = 0; i < words.length; i += chunkSize) {
      chunks.push(words.slice(i, i + chunkSize));
    }
    if (chunks.length === 0) chunks.push(["..."]);

    let lastRenderedWordIdx = -1;
    const updateAtTime = (t) => {
      const clampedT = Math.max(0, Math.min(totalDur - 0.001, Number(t) || 0));
      const activeShotIdx = Math.max(0, Math.min(count - 1, Math.floor(clampedT / segDur)));
      const activeItem = items[activeShotIdx] || items[0];

      monCells.forEach((cell, ci) => {
        if (ci === activeShotIdx) cell.classList.add("is-active");
        else cell.classList.remove("is-active");
      });

      const shotNumStr = String(activeShotIdx + 1).padStart(2, "0");
      const totalNumStr = String(count).padStart(2, "0");
      shotBadge.textContent = isLtr
        ? `SHOT ${shotNumStr} / ${totalNumStr}`
        : `شات ${Stage.fa(shotNumStr)} / ${Stage.fa(totalNumStr)}`;
      shotDesc.textContent = activeItem?.cap || "";

      if (scamBeatCounterEl) {
        scamBeatCounterEl.textContent = isLtr
          ? `SHOT ${shotNumStr} / ${totalNumStr}`
          : `شات ${Stage.fa(shotNumStr)} از ${Stage.fa(totalNumStr)}`;
      }
      if (scamBeatTextEl) {
        scamBeatTextEl.textContent = activeItem?.cap || "";
      }

      const totalWords = Math.max(1, words.length);
      const wordProgress = Math.max(0, Math.min(0.9999, clampedT / Math.max(1, totalDur * 0.94)));
      const globalWordIdx = Math.floor(wordProgress * totalWords);
      if (globalWordIdx !== lastRenderedWordIdx) {
        lastRenderedWordIdx = globalWordIdx;
        const activeChunkIdx = Math.min(chunks.length - 1, Math.floor(globalWordIdx / chunkSize));
        const activeChunk = chunks[activeChunkIdx] || chunks[0];
        const wordInChunk = globalWordIdx - activeChunkIdx * chunkSize;

        subTextEl.innerHTML = activeChunk
          .map((w, wi) => {
            const cleanW = String(w).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
            const cls = wi === wordInChunk
              ? "pv-sub-word is-active"
              : (wi < wordInChunk ? "pv-sub-word is-past" : "pv-sub-word");
            return `<span class="${cls}">${cleanW}</span>`;
          })
          .join(" ");
      }

      eqBars.forEach((bar, bi) => {
        const wave = Math.abs(Math.sin(clampedT * 6.8 + bi * 0.85) * Math.cos(clampedT * 4.1 - bi * 0.55));
        const hPx = Math.round(6 + wave * 18);
        bar.style.height = hPx + "px";
      });
    };

    updateAtTime(0);
    Stage.onSeek(updateAtTime);

    Stage.tl.to({}, { duration: 0.01 }, Math.max(0.5, totalDur - 0.05));
    if (!s.duration || Number(s.duration) < totalDur) {
      s.duration = Math.round(totalDur * 10) / 10;
    }
  },
});
