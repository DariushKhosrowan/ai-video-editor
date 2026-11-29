/* Viral Full-Screen YouTube Podcast Video (podcast_video)
   100% Full-Bleed 1920x1080 Documentary B-Roll Camera Cuts + Live Word-by-Word Viral Podcast Subtitles +
   4-Cam Live Monitor Strip + Zero-to-N Count-Up Stat Super-Graphic.
   Strictly deterministic via Stage.tl & Stage.onSeek; zoom capped <= 1.055; SCAM-safe. */
Stage.template({
  name: "podcast_video",
  build(s, A) {
    const asp = Stage.T.aspect(A);
    const isLtr = A.th.dir === "ltr" || s.dir === "ltr";
    const dir = isLtr ? "ltr" : "rtl";
    const videoStyle = String(s.video_style || s.videoStyle || "cinema-broll").trim().toLowerCase();

    // Collect 3..6 full-screen documentary camera shots for this scene
    const photos = Stage.T.collectSlidePhotos(s, {
      isLtr,
      defaults: [
        { src: "/assets/cafe-friends.jpg", cap: isLtr ? "Shot 01 · Real-world conversation moment" : "شات ۱ · فضای واقعی گفتگو" },
        { src: "/assets/coworker-office-pause.jpg", cap: isLtr ? "Shot 02 · Holding a calm boundary under pressure" : "شات ۲ · حفظ مرزبندی آرام" },
        { src: "/assets/calm-coffee.jpg", cap: isLtr ? "Shot 03 · The five-second pause before responding" : "شات ۳ · مکث پنج ثانیه‌ای" },
        { src: "/assets/podcast-duo-table.jpg", cap: isLtr ? "Shot 04 · Studio synthesis & behavioral insight" : "شات ۴ · جمع‌بندی استودیویی" },
      ],
    });

    // Also pull beat lines from s.points / s.finding_points / s.say sentences if individual captions weren't all set
    const rawBeats = s.points || s.finding_points || s.items || "";
    const explicitBeats = Array.isArray(rawBeats)
      ? rawBeats.map((x) => String(x || "").trim()).filter(Boolean)
      : String(rawBeats || "").split(/\r?\n/).map((x) => x.trim()).filter(Boolean);
    const saySentences = String(s.say || "")
      .split(/(?<=[.!?؟])\s+/)
      .map((x) => Stage.plain(x).trim())
      .filter((x) => x.length > 12);
    const fallbackBeats = [
      ...explicitBeats,
      Stage.plain(s.subtitle || "").trim(),
      Stage.plain(s.quote || "").trim(),
      ...saySentences,
    ].filter(Boolean);
    photos.forEach((p, idx) => {
      if (!p.cap && fallbackBeats[idx]) {
        const rawCap = fallbackBeats[idx];
        p.cap = rawCap.length > 78 ? rawCap.slice(0, 75).trim() + "..." : rawCap;
      } else if (!p.cap) {
        p.cap = isLtr ? `Documentary Shot 0${idx + 1}` : `نمای مستند ${Stage.fa(String(idx + 1))}`;
      }
    });

    const sayText = String(s.say || s.subtitle || s.title || "").trim();
    const sayWords = sayText.split(/\s+/).filter(Boolean);
    const estSayDur = sayWords.length > 0 ? Math.max(10, Math.min(48, (sayWords.length / 2.25) + 1.5)) : 14;
    const totalDur = Math.max(Number(s.duration) || 0, estSayDur, Math.max(12, photos.length * 3.6));
    const count = photos.length;
    const segDur = totalDur / count;
    const xDur = Math.min(0.95, Math.max(0.45, segDur * 0.22));

    const root = A.el("div", "pv-root", A.root, { direction: dir });
    root.setAttribute("data-video-style", videoStyle);
    root.setAttribute("data-shot-count", String(count));

    // 1. Full-Bleed 1920x1080 Multi-Shot Camera Canvas (fullbleed class exempts from SCAM overlap warning while keeping text SCAM-safe)
    const canvas = A.el("div", "pv-canvas fullbleed", root);
    const shotLayers = [];
    const kenBurnsVectors = [
      { s0: 1.0,  s1: 1.052, x0: -0.8, x1: 0.8,  y0: -0.4, y1: 0.4 },
      { s0: 1.05, s1: 1.0,   x0: 0.9,  x1: -0.7, y0: 0.4,  y1: -0.4 },
      { s0: 1.01, s1: 1.054, x0: -0.5, x1: 0.9,  y0: 0.5,  y1: -0.5 },
      { s0: 1.048,s1: 1.005, x0: 0.7,  x1: -0.8, y0: -0.5, y1: 0.4 },
    ];

    photos.forEach((p, idx) => {
      const layer = A.el("div", "pv-shot-layer" + (idx === 0 ? " is-initial" : ""), canvas);
      layer.setAttribute("data-shot-index", String(idx));

      if (videoStyle === "split-cinema" && count >= 2) {
        layer.classList.add("is-split-pair");
        const secPhoto = photos[(idx + 1) % count];
        const secBox = A.el("div", "pv-shot-secondary", layer);
        const secImg = document.createElement("img");
        secImg.className = "pv-shot-img";
        secImg.src = secPhoto.src;
        secImg.alt = secPhoto.cap || "";
        secImg.onerror = () => secImg.remove();
        secBox.appendChild(secImg);
        Stage._imgs.push(secImg);

        const priBox = A.el("div", "pv-shot-primary", layer);
        const priImg = document.createElement("img");
        priImg.className = "pv-shot-img";
        priImg.src = p.src;
        priImg.alt = p.cap || "";
        priImg.onerror = () => priImg.remove();
        priBox.appendChild(priImg);
        Stage._imgs.push(priImg);

        const kb = kenBurnsVectors[idx % kenBurnsVectors.length];
        Stage.tl.fromTo(
          priImg,
          { scale: Stage.capZoom(kb.s0), xPercent: kb.x0, yPercent: kb.y0 },
          { scale: Stage.capZoom(kb.s1), xPercent: kb.x1, yPercent: kb.y1, duration: segDur + xDur, ease: "none", force3D: true },
          Math.max(0, idx * segDur - (idx > 0 ? xDur * 0.5 : 0))
        );
      } else {
        const img = document.createElement("img");
        img.className = "pv-shot-img";
        img.src = p.src;
        img.alt = p.cap || "";
        img.onerror = () => img.remove();
        layer.appendChild(img);
        Stage._imgs.push(img);

        const kb = kenBurnsVectors[idx % kenBurnsVectors.length];
        Stage.tl.fromTo(
          img,
          { scale: Stage.capZoom(kb.s0), xPercent: kb.x0, yPercent: kb.y0 },
          { scale: Stage.capZoom(kb.s1), xPercent: kb.x1, yPercent: kb.y1, duration: segDur + xDur, ease: "none", force3D: true },
          Math.max(0, idx * segDur - (idx > 0 ? xDur * 0.5 : 0))
        );
      }

      if (idx > 0) {
        const cutAt = idx * segDur;
        Stage.tl.fromTo(
          layer,
          { opacity: 0 },
          { opacity: 1, duration: xDur, ease: "sine.inOut", immediateRender: false },
          Math.max(0.1, cutAt - xDur * 0.5)
        );
      }
      shotLayers.push(layer);
    });

    // Directional cinema scrim so full-bleed photos stay vivid & sharp in the top/center 70%
    A.el("div", "pv-cinema-scrim fullbleed", root);

    // 2. Top Broadcast Matte Bar (REC Bug + Episode / Chapter)
    const topBar = A.el("div", "pv-matte-top fullbleed", root);
    const recBug = A.el("div", "pv-rec-bug", topBar);
    A.el("span", "pv-rec-dot", recBug);
    const showName = (s.podcast && (s.podcast.showTitle || s.podcast.show)) || (isLtr ? "ENGLISH CONVEY PODCAST" : "پادکست استودیو");
    const epTag = s.episode || (s.act ? `ACT 0${s.act}` : "EP 01");
    const recLabel = A.el("span", "", recBug);
    recLabel.textContent = `${showName} · ${epTag}`;
    A.el("span", "pv-rec-sep", recBug).textContent = "//";
    const chapSpan = A.el("span", "pv-rec-chapter", recBug);
    chapSpan.textContent = Stage.plain(s.chapter_title || s.eyebrow || (isLtr ? "DOCUMENTARY ESSAY" : "روایت مستند")).slice(0, 48);

    // 3. Top-Right 4-Camera Live Director Monitor Strip
    const monStrip = A.el("div", "pv-director-strip", root);
    const monCells = [];
    photos.slice(0, 4).forEach((p, idx) => {
      const cell = A.el("div", "pv-mon-cell" + (idx === 0 ? " is-active" : ""), monStrip);
      const ti = document.createElement("img");
      ti.src = p.src;
      ti.alt = "";
      ti.onerror = () => ti.remove();
      cell.appendChild(ti);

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

    // 4. Optional Zero-to-N Count-Up Stat Super-Graphic (floats over upper-right full-bleed footage)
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
      const statSubText = s.stat_sub || s.statSub || "";
      if (statSubText) {
        const sub = A.el("div", "pv-stat-sub", statBox);
        sub.innerHTML = Stage.rich(statSubText);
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
      const kLeft = A.el("span", "", kRow);
      kLeft.textContent = isLtr ? "ON-SCREEN SCENE BEAT" : "سکانس فعال ویدیو";
      scamBeatCounterEl = A.el("span", "tnum", kRow);
      scamBeatCounterEl.textContent = isLtr ? `SHOT 01 / 0${count}` : `شات ۱ از ${Stage.fa(String(count))}`;

      scamBeatTextEl = A.el("div", "pv-scam-beat-text", scamCtx);
      scamBeatTextEl.textContent = photos[0]?.cap || "";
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
    shotDesc.textContent = photos[0]?.cap || "";

    const headBox = A.el("div", "pv-headline-box", lowerThird);
    if (s.eyebrow) {
      const ey = A.el("div", "pv-eyebrow", headBox);
      ey.innerHTML = Stage.rich(s.eyebrow);
      A.field("eyebrow", ey);
    }

    const plainTitle = Stage.plain(s.title || s.quote || "");
    const titlePx = asp.isPortrait
      ? (plainTitle.length > 44 ? 38 : 44)
      : (plainTitle.length > 56 ? 42 : (plainTitle.length > 40 ? 48 : 56));
    const titleEl = A.el("h1", "pv-title", headBox, { fontSize: titlePx + "px" });
    titleEl.innerHTML = Stage.rich(s.title || s.quote || "");
    A.field("title", titleEl);

    const subText = s.subtitle || (s.title && s.quote ? s.quote : "") || (explicitBeats[0] || "");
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

    // Build deterministic word-by-word phrase chunks across totalDur
    const words = sayWords.length > 0
      ? sayWords
      : Stage.plain(s.subtitle || s.title || "").split(/\s+/).filter(Boolean);
    const chunkSize = 8;
    const chunks = [];
    for (let i = 0; i < words.length; i += chunkSize) {
      chunks.push(words.slice(i, i + chunkSize));
    }
    if (chunks.length === 0) chunks.push(["..."]);

    // Deterministic seek hook updates:
    // - Active camera monitor in top-right director strip
    // - Active shot badge & caption in lower-third and upper-left SCAM monitor
    // - Active word-by-word highlighted viral subtitle & audio waveform bars
    let lastRenderedWordIdx = -1;
    const updateAtTime = (t) => {
      const clampedT = Math.max(0, Math.min(totalDur - 0.001, Number(t) || 0));
      const activeShotIdx = Math.max(0, Math.min(count - 1, Math.floor(clampedT / segDur)));
      const activePhoto = photos[activeShotIdx] || photos[0];

      // Update 4-cam monitor strip
      monCells.forEach((cell, ci) => {
        if (ci === activeShotIdx) cell.classList.add("is-active");
        else cell.classList.remove("is-active");
      });

      // Update shot counter and scene caption
      const shotNumStr = String(activeShotIdx + 1).padStart(2, "0");
      const totalNumStr = String(count).padStart(2, "0");
      shotBadge.textContent = isLtr
        ? `SHOT ${shotNumStr} / ${totalNumStr}`
        : `شات ${Stage.fa(shotNumStr)} / ${Stage.fa(totalNumStr)}`;
      shotDesc.textContent = activePhoto?.cap || "";

      if (scamBeatCounterEl) {
        scamBeatCounterEl.textContent = isLtr
          ? `SHOT ${shotNumStr} / ${totalNumStr}`
          : `شات ${Stage.fa(shotNumStr)} از ${Stage.fa(totalNumStr)}`;
      }
      if (scamBeatTextEl) {
        scamBeatTextEl.textContent = activePhoto?.cap || "";
      }

      // Update word-by-word viral podcast subtitle only when active word changes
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

      // Update deterministic speech equalizer bars
      eqBars.forEach((bar, bi) => {
        const wave = Math.abs(Math.sin(clampedT * 6.8 + bi * 0.85) * Math.cos(clampedT * 4.1 - bi * 0.55));
        const hPx = Math.round(6 + wave * 18);
        bar.style.height = hPx + "px";
      });
    };

    updateAtTime(0);
    Stage.onSeek(updateAtTime);

    // Reserve full multi-shot timeline span on Stage.tl
    Stage.tl.to({}, { duration: 0.01 }, Math.max(0.5, totalDur - 0.05));
    if (!s.duration || Number(s.duration) < totalDur) {
      s.duration = Math.round(totalDur * 10) / 10;
    }
  },
});
