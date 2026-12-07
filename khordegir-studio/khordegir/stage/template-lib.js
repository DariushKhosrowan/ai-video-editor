/* Shared helpers for templates (loaded after core.js). */
(function () {
  "use strict";
  const S = window.Stage;
  /* Narration-clock helpers for "edited" templates (cinematic decks): when is a word spoken inside `say`? */
  const _nrm = (w) => String(w || "").toLowerCase().replace(/[“”"'‘’()…\[\]*.,!?:;—–%-]+/g, "");
  S.sayClock = function (slide, lead = 0.35, wps = 2.5) {
    const raw = String((slide && slide.say) || "").replace(/\(pause\)/gi, " __pause__ ").split(/\s+/).filter(Boolean);
    const words = [], at = [];
    let c = 0;
    raw.forEach((w) => { if (w === "__pause__") { c += 1.4; return; } words.push(_nrm(w)); at.push(lead + c); c += 1 / wps; });
    return {
      words, at, end: lead + c,
      /* time the first word containing `needle` (after `from` s) is spoken, else fallback */
      t(needle, fallback = null, from = 0) {
        const n = _nrm(needle);
        for (let i = 0; i < words.length; i += 1) if (at[i] >= from && n && (words[i] === n || words[i].startsWith(n) || (n.length > 3 && words[i].includes(n)))) return at[i];
        return fallback;
      },
    };
  };
  S.T = {
    /* Responsive aspect helper for 16:9, 9:16, and 1:1 multi-format layouts */
    aspect(A) {
      const isPortrait = A.H > A.W + 40;
      const isSquare = !isPortrait && Math.abs(A.W - A.H) <= 40;
      const isWide = A.W > A.H + 40;
      const padX = isPortrait ? 64 : (isSquare ? 68 : A.L.margin);
      const padTop = isPortrait ? 96 : (isSquare ? 64 : A.area.y);
      const padBot = A.scam
        ? (isPortrait && A.area && A.area.camTop ? Math.max(380, A.H - A.area.camTop) : 110)
        : (isPortrait ? 120 : 84);
      return { isPortrait, isSquare, isWide, padX, padTop, padBot };
    },
    /* eyebrow + title + subtitle block anchored at reading start. returns {el, bottom} */
    header(A, s, o = {}) {
      if (!s.title && !s.eyebrow && !s.kicker && !s.subtitle) return { bottom: A.area.y };
      const left = o.left ?? (A.ltr && A.scam ? A.area.left : A.area.x), right = o.right ?? A.area.x;
      const h = A.el("div", "col", A.root, { right, left, top: A.area.y, gap: "8px", justifyContent: "flex-start", height: o.maxH || 260, textAlign: "start" });
      const ey = s.eyebrow || s.kicker;
      const lively = !!(S.fx && S.fx.cur && S.fx.cur.preset && S.fx.cur.preset !== "classic");
      const explicitTextMotion = s.textMotion || s.text_motion || null;
      if (ey) {
        const elEy = A.text(h, ey, "eyebrow");
        if (o.fieldEyebrow) A.field("eyebrow", elEy);
        A.enter(elEy, "eyebrow");
      }
      if (s.title) {
        const elT = A.text(h, s.title, o.titleRole || "h1");
        if (o.fieldTitle) A.field("title", elT);
        if (explicitTextMotion) A.kinetic(elT, { at: A.at("title"), role: "title", mode: explicitTextMotion });
        else if (lively && o.kineticTitle) A.kinetic(elT, { at: A.at("title"), role: "title" });
        else A.enter(elT, "title");
      }
      if (s.subtitle) {
        const elS = A.text(h, s.subtitle, "body", "", { color: S.theme.colors.muted });
        if (o.fieldSubtitle) A.field("subtitle", elS);
        A.enter(elS, "body");
      }
      A.fit(h, 0.6);
      h.style.height = "auto";
      return { el: h, bottom: A.area.y + h.offsetHeight };
    },
    /* parse table-ish data: [{label,value}] | {label:value} | "a: 1, b: 2" */
    data(d) {
      if (!d) return [];
      if (typeof d === "string") {
        return d.split(/[,،\n]/).map((x) => x.trim()).filter(Boolean).map((x) => {
          const m = x.match(/^(.*?)[\s:]+([-+]?[\d۰-۹.,٫٬]+)\s*$/);
          return m ? { label: m[1].trim(), value: m[2] } : { label: x, value: 0 };
        });
      }
      if (!Array.isArray(d)) return Object.entries(d).map(([label, value]) => ({ label, value }));
      return d;
    },
    list(v) {
      if (!v) return [];
      if (typeof v === "string") return v.split("\n").map((x) => x.trim()).filter(Boolean);
      return v;
    },
    tone(t) {
      return { bad: "danger", red: "danger", danger: "danger", good: "accent", accent: "accent", yellow: "accent" }[t] || null;
    },
    /* Collect all unique contextual photos + beat captions for a slide (1..6 photos) */
    collectSlidePhotos(s, A) {
      if (!s || typeof s !== "object") return [];
      const resolve = (u) => {
        if (!u || typeof u !== "string") return "";
        const trimmed = u.trim();
        if (!trimmed) return "";
        return (A && typeof A.resolveUrl === "function") ? A.resolveUrl(trimmed) : trimmed;
      };
      const rawPoints = S.T.list(s.points || s.finding_points || s.items).map((pt) => {
        const str = typeof pt === "string" ? pt : (pt && pt.text ? pt.text : "");
        return String(str || "").replace(/^[0-9۰-۹]+\s*[·.)\-:]\s*/, "").trim();
      }).filter(Boolean);

      const candidates = [];
      if (Array.isArray(s.shots) && s.shots.length > 0) {
        s.shots.slice(0, 6).forEach((sh, i) => {
          const obj = typeof sh === "string" ? { photo: sh } : (sh && typeof sh === "object" ? sh : {});
          const raw = obj.photo || obj.image || obj.src || "";
          if (!raw) return;
          const hasExplicitText = Object.prototype.hasOwnProperty.call(obj, "text")
            || Object.prototype.hasOwnProperty.call(obj, "overlay")
            || Object.prototype.hasOwnProperty.call(s, `shot_text${i + 1}`);
          const textVal = Object.prototype.hasOwnProperty.call(obj, "text")
            ? obj.text
            : (Object.prototype.hasOwnProperty.call(obj, "overlay") ? obj.overlay : s[`shot_text${i + 1}`]);
          const subVal = obj.subtext || obj.subtitle || s[`shot_subtext${i + 1}`] || "";
          candidates.push({
            slot: i + 1,
            raw,
            cap: obj.caption || s[`caption${i + 1}`] || "",
            text: textVal != null ? String(textVal).trim() : "",
            subtext: String(subVal || "").trim(),
            hasExplicitText,
            prompt: String(obj.prompt || obj.image_prompt || s[`prompt${i + 1}`] || "").trim(),
            search: String(obj.search || obj.search_query || s[`search${i + 1}`] || "").trim(),
          });
        });
      }

      const flatSlots = [
        { slot: 1, raw: s.image || s.evidence_photo || s.photo1, cap: s.image_caption || s.photo_caption || s.caption1 },
        { slot: 2, raw: s.photo2 || s.secondary_photo, cap: s.caption2 || s.secondary_caption },
        { slot: 3, raw: s.photo3, cap: s.caption3 },
        { slot: 4, raw: s.photo4, cap: s.caption4 },
        { slot: 5, raw: s.photo5, cap: s.caption5 },
        { slot: 6, raw: s.photo6, cap: s.caption6 },
      ];
      flatSlots.forEach((f) => {
        if (!f.raw) return;
        const hasExplicitText = Object.prototype.hasOwnProperty.call(s, `shot_text${f.slot}`);
        candidates.push({
          slot: f.slot,
          raw: f.raw,
          cap: f.cap,
          text: hasExplicitText ? String(s[`shot_text${f.slot}`] ?? "").trim() : "",
          subtext: String(s[`shot_subtext${f.slot}`] || "").trim(),
          hasExplicitText,
          prompt: String(s[`prompt${f.slot}`] || "").trim(),
          search: String(s[`search${f.slot}`] || "").trim(),
        });
      });

      if (Array.isArray(s.broll_images)) {
        s.broll_images.forEach((b, i) => {
          const src = typeof b === "string" ? b : (b && b.src ? b.src : "");
          const cap = (b && typeof b === "object" && b.caption) ? b.caption : "";
          const text = (b && typeof b === "object" && b.text != null) ? String(b.text).trim() : "";
          const hasExplicitText = Boolean(b && typeof b === "object" && Object.prototype.hasOwnProperty.call(b, "text"));
          if (src) candidates.push({ slot: i + 1, raw: src, cap, text, subtext: "", hasExplicitText });
        });
      } else if (typeof s.broll_images === "string" && s.broll_images.trim()) {
        s.broll_images.split(/\r?\n|,/).map((x) => x.trim()).filter(Boolean).forEach((src, i) => {
          candidates.push({ slot: i + 1, raw: src, cap: "", text: "", subtext: "", hasExplicitText: false });
        });
      }

      const seen = new Set();
      const out = [];
      for (const item of candidates) {
        const resolved = resolve(item.raw);
        if (!resolved || seen.has(resolved)) continue;
        seen.add(resolved);
        const idx = out.length;
        const fallbackCap = rawPoints[idx]
          || (idx === 0 ? (s.image_caption || s.photo_caption || s.subtitle || s.title || "") : (rawPoints[idx % Math.max(1, rawPoints.length)] || s.image_caption || s.photo_caption || ""));
        out.push({
          index: idx,
          slot: item.slot || (idx + 1),
          rawSrc: String(item.raw).trim(),
          src: resolved,
          caption: String(item.cap || fallbackCap || "").trim(),
          text: String(item.text || "").trim(),
          subtext: String(item.subtext || "").trim(),
          hasExplicitText: Boolean(item.hasExplicitText),
          prompt: String(item.prompt || "").trim(),
          search: String(item.search || "").trim(),
        });
        if (out.length >= 6) break;
      }
      return out;
    },
    /* Mount a deterministic multi-photo cycling story frame with segmented progress hairlines,
       live thumbnail strip, slow Ken Burns trajectories (<= 1.045), and beat-synchronized captions. */
    mountStoryPhotoSequence(parent, s, A, opts = {}) {
      const photos = (Array.isArray(opts.photos) && opts.photos.length > 0)
        ? opts.photos
        : S.T.collectSlidePhotos(s, A);
      const asp = S.T.aspect(A);
      const col = (A.th && A.th.colors) || {};
      const isLight = col.isDark === false;
      const isLtr = Boolean(A.ltr || s.dir === "ltr" || (A.th && A.th.dir === "ltr"));
      const accent = A.color("accent");
      const totalDur = Math.max(6, Number(s.duration) || 14);
      const heightPx = opts.heightPx || 0;

      const frame = A.el("div", "story-photo-seq", parent, {
        position: "relative",
        width: "100%",
        height: heightPx ? (heightPx + "px") : "100%",
        flex: heightPx ? "0 0 auto" : "1 1 0",
        minHeight: opts.minHeight || (asp.isPortrait ? "260px" : "310px"),
        borderRadius: opts.radius || "14px",
        overflow: "hidden",
        border: `1px solid ${isLight ? "rgba(15,23,42,0.14)" : "rgba(255,255,255,0.15)"}`,
        background: isLight ? "#e2e8f0" : "#0b101b",
        boxShadow: isLight ? "0 18px 46px rgba(15,23,42,0.14)" : "0 26px 68px rgba(0,0,0,0.52)",
      });

      if (!photos.length) {
        A.field(opts.fieldKey || "image", frame);
        return { frame, count: 0 };
      }

      const n = photos.length;
      const beatDur = totalDur / n;
      const slideLayers = [];
      const capLayers = [];
      const segFills = [];
      const thumbBoxes = [];

      // 1) Full-bleed stacked photo layers with gentle Ken Burns (<= 1.045)
      const stageLayerWrap = A.el("div", "", frame, {
        position: "absolute",
        inset: "0",
        overflow: "hidden",
      });

      photos.forEach((ph, idx) => {
        const layer = A.el("div", "story-photo-layer", stageLayerWrap, {
          position: "absolute",
          inset: "0",
          opacity: idx === 0 ? 1 : 0,
          willChange: "opacity, transform",
        });
        const im = document.createElement("img");
        im.src = ph.src;
        im.alt = String(ph.caption || s.title || `Scene ${idx + 1}`);
        im.referrerPolicy = "no-referrer";
        Object.assign(im.style, {
          position: "absolute",
          inset: "0",
          width: "100%",
          height: "100%",
          objectFit: "cover",
          display: "block",
          willChange: "transform",
        });
        im.onerror = () => {
          im.style.display = "none";
          layer.style.background = `linear-gradient(155deg, ${accent}22, rgba(12,17,29,0.95))`;
        };
        layer.appendChild(im);
        S._imgs.push(im);

        const dirSign = idx % 2 === 0 ? 1 : -1;
        const startAt = idx === 0 ? 0 : Math.max(0, idx * beatDur - 0.55);
        const spanDur = Math.min(totalDur - startAt, beatDur + 1.2);
        S.tl.fromTo(
          im,
          { scale: 1.0, xPercent: -0.65 * dirSign, yPercent: -0.35 * dirSign },
          { scale: 1.044, xPercent: 0.65 * dirSign, yPercent: 0.35 * dirSign, duration: Math.max(3, spanDur), ease: "none", force3D: true },
          startAt
        );

        if (idx > 0) {
          const tSwitch = +(idx * beatDur).toFixed(3);
          const fadeDur = Math.min(1.05, Math.max(0.55, beatDur * 0.24));
          S.tl.fromTo(
            layer,
            { opacity: 0 },
            { opacity: 1, duration: fadeDur, ease: S.ease("editorial"), immediateRender: false },
            tSwitch - fadeDur * 0.35
          );
          S.tl.to(
            slideLayers[idx - 1],
            { opacity: 0, duration: fadeDur, ease: S.ease("editorial"), immediateRender: false },
            tSwitch - fadeDur * 0.35
          );
        }
        slideLayers.push(layer);
      });

      // 2) Directional top & bottom scrims for high-contrast typography (>= 4.5:1)
      const scrim = A.el("div", "", frame, {
        position: "absolute",
        inset: "0",
        background: n > 1
          ? "linear-gradient(180deg, rgba(6,9,15,0.68) 0%, rgba(6,9,15,0.06) 26%, rgba(6,9,15,0.12) 56%, rgba(6,9,15,0.90) 100%)"
          : "linear-gradient(180deg, rgba(7,10,16,0.08) 42%, rgba(7,10,16,0.88) 100%)",
        pointerEvents: "none",
      });
      scrim.setAttribute("data-decorative", "1");

      // 3) Multi-photo top visual story rail + scene counter + live mini-thumbnails (when n >= 2)
      let sceneCounterEl = null;
      if (n > 1) {
        const topHud = A.el("div", "", frame, {
          position: "absolute",
          top: "12px",
          left: "16px",
          right: "16px",
          display: "flex",
          flexDirection: "column",
          gap: "8px",
          zIndex: 6,
          pointerEvents: "none",
        });

        const segRail = A.el("div", "", topHud, {
          display: "flex",
          alignItems: "center",
          gap: "6px",
          width: "100%",
        });
        for (let i = 0; i < n; i += 1) {
          const segTrack = A.el("div", "", segRail, {
            flex: "1 1 0",
            height: "3px",
            borderRadius: "1.5px",
            background: "rgba(255,255,255,0.24)",
            overflow: "hidden",
          });
          const segFill = A.el("div", "", segTrack, {
            width: "100%",
            height: "100%",
            background: accent,
            transformOrigin: isLtr ? "0% 50%" : "100% 50%",
            transform: i === 0 ? "scaleX(0.08)" : "scaleX(0)",
          });
          segFills.push(segFill);
        }

        const hudMeta = A.el("div", "", topHud, {
          display: "flex",
          alignItems: "center",
          justifyContent: "space-between",
          gap: "10px",
        });

        sceneCounterEl = A.el("div", "tnum story-seq-counter", hudMeta, {
          fontSize: "13px",
          fontWeight: 700,
          letterSpacing: isLtr ? "0.14em" : "0",
          color: "#F8FAFC",
          textShadow: "0 1px 6px rgba(0,0,0,0.85)",
        });
        sceneCounterEl.textContent = isLtr ? `SCENE 01 / 0${n}` : `صحنه ${S.fa("01")} از ${S.fa("0" + n)}`;

        if (!asp.isPortrait) {
          const thumbStrip = A.el("div", "", hudMeta, {
            display: "flex",
            alignItems: "center",
            gap: "6px",
          });
          photos.forEach((ph, idx) => {
            const tb = A.el("div", "story-seq-thumb", thumbStrip, {
              width: "40px",
              height: "25px",
              borderRadius: "4px",
              overflow: "hidden",
              border: idx === 0 ? `1.5px solid ${accent}` : "1px solid rgba(255,255,255,0.28)",
              opacity: idx === 0 ? 1 : 0.52,
              background: "#090d16",
              boxShadow: "0 4px 12px rgba(0,0,0,0.5)",
            });
            const tim = document.createElement("img");
            tim.src = ph.src;
            tim.alt = "";
            tim.referrerPolicy = "no-referrer";
            Object.assign(tim.style, { width: "100%", height: "100%", objectFit: "cover", display: "block" });
            tim.onerror = () => { tb.style.display = "none"; };
            tb.appendChild(tim);
            S._imgs.push(tim);
            thumbBoxes.push(tb);
          });
        }
      }

      // 4) Bottom beat-synchronized captions
      const capWrap = A.el("div", "", frame, {
        position: "absolute",
        left: "18px",
        right: "18px",
        bottom: "14px",
        minHeight: "28px",
        zIndex: 6,
        pointerEvents: "none",
      });
      photos.forEach((ph, idx) => {
        const capRow = A.el("div", "story-seq-cap-row", capWrap, {
          position: idx === 0 ? "relative" : "absolute",
          left: "0",
          right: "0",
          bottom: "0",
          display: "flex",
          alignItems: "baseline",
          gap: "10px",
          opacity: idx === 0 ? 1 : 0,
        });
        if (n > 1) {
          const badge = A.el("span", "tnum", capRow, {
            fontSize: "15px",
            fontWeight: 800,
            color: accent,
            letterSpacing: isLtr ? "0.10em" : "0",
            flexShrink: 0,
            textShadow: "0 2px 8px rgba(0,0,0,0.85)",
          });
          badge.textContent = isLtr ? `0${idx + 1}` : S.fa(`0${idx + 1}`);
        }
        const capTxt = A.el("div", "story-seq-cap-text", capRow, {
          fontSize: opts.captionSize || "18px",
          fontWeight: 600,
          lineHeight: 1.35,
          color: "#F8FAFC",
          textShadow: "0 2px 10px rgba(0,0,0,0.85)",
          display: "-webkit-box",
          WebkitLineClamp: "2",
          WebkitBoxOrient: "vertical",
          overflow: "hidden",
        });
        capTxt.innerHTML = S.rich(ph.caption || s.image_caption || s.title || "");
        if (idx === 0) A.field(opts.captionFieldKey || "image_caption", capTxt);
        capLayers.push(capRow);
      });

      // 5) Deterministic seek hook updating segmented rail, active thumbnail, active caption, and caller callback
      const updateSequenceAt = (t) => {
        const clampedT = Math.max(0, Math.min(totalDur, Number(t) || 0));
        const activeIdx = Math.min(n - 1, Math.floor(clampedT / Math.max(0.1, beatDur)));
        if (n > 1) {
          for (let i = 0; i < n; i += 1) {
            const localP = i < activeIdx
              ? 1
              : (i > activeIdx ? 0 : Math.max(0.06, Math.min(1, (clampedT - i * beatDur) / Math.max(0.1, beatDur))));
            if (segFills[i]) segFills[i].style.transform = `scaleX(${localP.toFixed(3)})`;
            if (thumbBoxes[i]) {
              thumbBoxes[i].style.opacity = i === activeIdx ? "1" : "0.5";
              thumbBoxes[i].style.border = i === activeIdx ? `1.5px solid ${accent}` : "1px solid rgba(255,255,255,0.26)";
            }
            if (capLayers[i]) {
              capLayers[i].style.opacity = i === activeIdx ? "1" : "0";
              capLayers[i].style.position = i === activeIdx ? "relative" : "absolute";
            }
          }
          if (sceneCounterEl) {
            const numStr = `0${activeIdx + 1}`;
            const totStr = `0${n}`;
            sceneCounterEl.textContent = isLtr
              ? `SCENE ${numStr} / ${totStr}`
              : `صحنه ${S.fa(numStr)} از ${S.fa(totStr)}`;
          }
        }
        if (typeof opts.onBeatChange === "function") {
          opts.onBeatChange(activeIdx, n);
        }
      };
      updateSequenceAt(0);
      if (Array.isArray(S._seekHooks)) S._seekHooks.push(updateSequenceAt);

      S.tl.fromTo(
        frame,
        { opacity: 0, y: 18, scale: 0.985 },
        { opacity: 1, y: 0, scale: 1, duration: 0.95, ease: S.ease("editorial"), immediateRender: true, force3D: true },
        opts.enterAt ?? 0.32
      );
      A.field(opts.fieldKey || "image", frame);
      return { frame, count: n, photos };
    },
  };
})();
(function () {
  "use strict";
  const S = window.Stage;
  /* "label=text, label=text" -> [[x,label]] */
  S.T.pairs = function (v) {
    if (!v) return [];
    if (Array.isArray(v)) return v.map((p) => Array.isArray(p) ? p : [p.x, p.label, p.color]);
    return String(v).split(/[,،\n]/).map((x) => x.trim()).filter(Boolean).map((x) => {
      const i = x.indexOf("=");
      return i < 0 ? [x, x] : [x.slice(0, i).trim(), x.slice(i + 1).trim()];
    });
  };
  /* series text: "name: 1, 2, 3" per line OR list of {name, values|points, color, dashed} */
  S.T.series = function (v) {
    if (!v) return [];
    if (Array.isArray(v)) return v;
    const cols = ["accent", "danger", "muted", "#4FC3F7", "#81C784"];
    return String(v).split("\n").map((l) => l.trim()).filter(Boolean).map((l, i) => {
      const k = l.lastIndexOf(":");
      const name = k > 0 ? l.slice(0, k).trim() : "";
      const toks = (k > 0 ? l.slice(k + 1) : l).split(/[,،\s]+/).filter(Boolean);
      const hasPairs = toks.some((tok) => tok.includes(";"));
      if (hasPairs) {
        const points = toks.map((tok, j) => {
          const [px, py] = tok.split(";");
          return [py != null ? S.toNum(px) : j + 1, py != null ? S.toNum(py) : S.toNum(px)];
        });
        return { name, points, color: cols[i % cols.length] };
      }
      return { name, values: toks.map(S.toNum), color: cols[i % cols.length] };
    });
  };
  S.T.lineSpec = function (s) {
    const cc = s.chartCurve || {};
    const spec = {
      type: "line",
      series: S.T.series(s.series),
      suffix: s.suffix,
      smooth: s.smooth !== false,
      curveMode: s.curveMode || cc.mode || (s.smooth === false ? "linear" : "monotone"),
      tension: s.tension ?? cc.tension ?? 0.5,
      markers: !!(s.markers || cc.markers),
      marks: s.marks,
      grid: s.grid,
    };
    spec.x = Object.assign({}, s.x || {});
    if (s.x_labels) spec.x.ticks = S.T.pairs(s.x_labels).map((p) => [S.toNum(p[0]), p[1]]);
    if (s.x_title) spec.x.title = s.x_title;
    spec.y = Object.assign({}, s.y || {});
    if (s.ymax != null && s.ymax !== "") spec.y.max = S.toNum(s.ymax);
    if (s.ymin != null && s.ymin !== "") spec.y.min = S.toNum(s.ymin);
    if (s.y_labels) spec.y.ticks = S.T.pairs(s.y_labels).map((p) => [S.toNum(p[0]), p[1]]);
    if (s.suffix) spec.y.suffix = s.suffix;
    spec.vlines = Array.isArray(s.vlines) ? s.vlines : S.T.pairs(s.vlines).map((p, i) => ({ x: S.toNum(p[0]), label: p[1], color: i === 0 ? "accent" : "muted" }));
    spec.series.forEach((x) => { if (x.end_value == null) x.end_value = !!s.end_values; });
    return spec;
  };
})();
