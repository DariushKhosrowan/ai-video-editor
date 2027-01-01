/* Host cam (host_cam) — the host on camera from his OWN recorded camera clip (2027-01-01: Asho History is no longer
   faceless; PRINCIPLES.md #26, docs/host-cam.md). Three modes, a few YAML params:
     mode: fullframe  → full-frame talking head
     mode: pip        → picture-in-picture corner (position: bottom-right | bottom-left | top-right | top-left, size: width 0.15–0.5)
     mode: split      → split screen "host vs evidence" (position: left | right = the host's side, size: host share 0.3–0.7)
   clip: the camera file (mp4 / webm / mov) · start / end: seconds into the clip · crop: {x, y, zoom} (focus % + zoom) ·
   mirror · photo + caption: the evidence picture · name_tag: first name only.
   The clip is always muted — the mic narration stays the audio — and is driven by the seek clock like the calm engine's
   B-roll: in capture (render) mode it is seeked to the exact frame and Stage.mediaReady() waits for the decode; on the live
   stage it plays natively and is re-synced when it drifts. Never an AI-generated likeness of the host. */
Stage.template({
  name: "host_cam",
  build(s, A) {
    const S = Stage;
    const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
    const num = (v, d) => (Number.isFinite(Number(v)) && v !== "" && v !== null ? Number(v) : d);
    const MODES = ["fullframe", "pip", "split"];
    const mode = MODES.includes(String(s.mode || "").toLowerCase()) ? String(s.mode).toLowerCase() : "fullframe";
    let pos = String(s.position || "auto").toLowerCase();
    if (mode === "pip" && !["bottom-right", "bottom-left", "top-right", "top-left"].includes(pos)) pos = "bottom-right";
    if (mode === "split" && !["left", "right"].includes(pos)) pos = "left";
    const size = mode === "pip" ? clamp(num(s.size, 0.3), 0.15, 0.5) : clamp(num(s.size, 0.5), 0.3, 0.7);
    const start = Math.max(0, num(s.start, 0));
    const end = Math.max(0, num(s.end, 0));
    let crop = s.crop;
    if (typeof crop === "string") {
      const m = crop.match(/-?\d+(?:\.\d+)?/g) || [];
      crop = { x: m[0], y: m[1], zoom: m[2] };
    }
    crop = crop && typeof crop === "object" ? crop : {};
    const fx = clamp(num(crop.x, 50), 0, 100), fy = clamp(num(crop.y, 45), 0, 100);
    const zoom = clamp(num(crop.zoom, 1), 1, 3);
    const mirror = s.mirror === true || s.mirror === "true";
    const res = (u) => (u && typeof A.resolveUrl === "function" ? A.resolveUrl(u) : u);
    const col = (A.th && A.th.colors) || {};
    const accent = col.accent || "#D4A52A";

    const root = A.el("div", "hc-root abs", A.root, { left: 0, top: 0, right: 0, bottom: 0, overflow: "hidden", background: col.bg || "#0A0E15" });
    root.setAttribute("data-mode", mode);

    // ------------------------------------------------------------ the evidence (pip: behind the host · split: its half)
    const photo = String(s.photo || s.image || "").trim();
    let evid = null;
    if (mode !== "fullframe") {
      const eStyle = mode === "split"
        ? (pos === "left" ? { left: (size * 100) + "%", right: 0 } : { left: 0, right: (size * 100) + "%" })
        : { left: 0, right: 0 };
      evid = A.el("div", "hc-evidence abs", root, Object.assign({ top: 0, bottom: 0, overflow: "hidden", background: col.surface || "#141A25" }, eStyle));
      if (photo) {
        const im = A.el("img", "hc-photo", evid, { position: "absolute", inset: "0", width: "100%", height: "100%", objectFit: mode === "split" ? "contain" : "cover" });
        im.src = res(photo); im.alt = "";
        im.onerror = () => im.remove();
        S._imgs.push(im);
        if (A.kenburns) A.kenburns(im, "breathe");
        A.field("photo", evid);
      }
      if (s.caption) {
        const cap = A.text(evid, String(s.caption), "caption", "hc-caption", {
          position: "absolute", left: "4%", right: "4%", bottom: "6%", padding: "10px 18px", borderRadius: "10px",
          background: "rgba(0,0,0,.62)", color: col.text || "#F8F6F0", fontSize: "30px", fontWeight: 700, textAlign: "center",
        });
        A.field("caption", cap);
        if (A.enter) A.enter(cap, "badge", 1, 0.2);
      }
    }

    // ------------------------------------------------------------ the host box
    let box;
    if (mode === "fullframe") {
      box = A.el("div", "hc-host abs", root, { left: 0, top: 0, right: 0, bottom: 0, overflow: "hidden" });
    } else if (mode === "split") {
      box = A.el("div", "hc-host abs", root, Object.assign({ top: 0, bottom: 0, width: (size * 100) + "%", overflow: "hidden" },
        pos === "left" ? { left: 0 } : { right: 0 }));
      A.el("div", "hc-rule abs", root, Object.assign({ top: 0, bottom: 0, width: "6px", background: accent },
        pos === "left" ? { left: `calc(${size * 100}% - 3px)` } : { right: `calc(${size * 100}% - 3px)` }));
    } else {
      const m = "3.2%";
      const w = size * 100, h = w * 9 / 16 * ((S.W || 1920) / (S.H || 1080));
      const st = { width: w + "%", height: h + "%", overflow: "hidden", borderRadius: "18px", border: `4px solid ${accent}`,
        boxShadow: "0 18px 50px rgba(0,0,0,.55)" };
      st[pos.startsWith("top") ? "top" : "bottom"] = m;
      st[pos.endsWith("left") ? "left" : "right"] = m;
      box = A.el("div", "hc-host abs", root, st);
    }
    const vid = document.createElement("video");
    vid.className = "hc-video";
    vid.muted = true; vid.defaultMuted = true; vid.playsInline = true; vid.preload = "auto"; vid.loop = false;
    vid.setAttribute("muted", ""); vid.setAttribute("playsinline", "");
    Object.assign(vid.style, {
      position: "absolute", left: "0", top: "0", width: "100%", height: "100%", objectFit: "cover",
      objectPosition: `${fx}% ${fy}%`, transformOrigin: `${fx}% ${fy}%`,
      transform: `${mirror ? "scaleX(-1) " : ""}scale(${zoom.toFixed(4)})`,
    });
    const clip = String(s.clip || s.video || "").trim();
    if (clip) vid.src = res(clip);
    box.appendChild(vid);
    A.field("clip", box);
    const missing = () => {
      if (box.querySelector(".hc-missing")) return;
      A.text(box, "🎥 " + (clip || "clip: cam/….mp4"), "caption", "hc-missing abs center-all", { color: col.muted || "#A39E92", fontSize: "30px" });
    };
    if (!clip) missing();
    vid.addEventListener("error", missing, { once: true });
    const meta = new Promise((ok) => {
      if (!clip || vid.readyState >= 2) return ok();
      vid.addEventListener("loadeddata", () => ok(), { once: true });
      vid.addEventListener("error", () => ok(), { once: true });
      setTimeout(ok, 6000);
    });
    (S._mediaWait = S._mediaWait || []).push(meta);

    if (s.name_tag) {
      const tag = A.text(box, String(s.name_tag), "eyebrow", "hc-name", {
        position: "absolute", left: mode === "pip" ? "6%" : "4%", bottom: mode === "pip" ? "8%" : "7%", padding: "6px 16px",
        borderRadius: "8px", background: accent, color: "#090D16", fontWeight: 900, fontSize: mode === "pip" ? "22px" : "30px",
        letterSpacing: "0.06em",
      });
      A.field("name_tag", tag);
      if (A.enter) A.enter(tag, "badge", 2, 0.35);
    }
    if (mode !== "fullframe" && S.tl) S.tl.fromTo(box, { opacity: 0 }, { opacity: 1, duration: 0.45, ease: "power2.out", immediateRender: true }, 0);

    // ------------------------------------------------------------ frame sync (deterministic renders == live stage)
    const capture = () => Boolean(window.__KHORDEGIR_CAPTURE__) || (!S._liveLoop && window.parent === window);
    S._mediaPending = S._mediaPending || [];
    const seek = (want) => {
      if (!clip || !Number.isFinite(want)) return;
      if (capture()) {
        if (!vid.paused) vid.pause();
        if (Math.abs((vid.currentTime || 0) - want) < 0.004 && vid.readyState >= 2) return;
        S._mediaPending.push(new Promise((ok) => {
          let done = false;
          const fin = () => { if (!done) { done = true; vid.removeEventListener("seeked", fin); ok(); } };
          vid.addEventListener("seeked", fin);
          setTimeout(fin, 1500);
        }));
        try { vid.currentTime = want; } catch (_) {}
      } else if (S._playing) {
        if (Math.abs((vid.currentTime || 0) - want) > 0.35) { try { vid.currentTime = want; } catch (_) {} }
        if (vid.paused && !(end > start && want >= end)) { const p = vid.play(); if (p && p.catch) p.catch(() => {}); }
        if (end > start && want >= end && !vid.paused) vid.pause();
      } else {
        if (!vid.paused) vid.pause();
        if (Math.abs((vid.currentTime || 0) - want) > 0.04) { try { vid.currentTime = want; } catch (_) {} }
      }
    };
    S.onSeek((t) => {
      let want = start + Math.max(0, Number(t) || 0);
      if (end > start) want = Math.min(want, end);
      const d = vid.duration || 0;
      if (d > 0) want = Math.min(want, Math.max(0, d - 0.05));   // hold the last frame, never loop a talking head
      seek(want);
    });
  },
});
