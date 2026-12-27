/* history_map — the historical documentary map scene (Phase 1.3 foundation; schema.json "history_scene": true).
   Draws: the registry base map (map_asset id → Stage.history.asset), one marker + label per place from the data,
   and one deterministic camera move. Everything is a pure function of the slide and the seek time:
   positions come from Stage.history (normalised map_viewbox → viewport), easing from contract tokens,
   randomness from Stage.history.rng (Stage.fx.rngFor). No clock, no Math.random.
   Phase 2 grows this template (routes, territories, layers) instead of adding a template per mode. */
Stage.template({
  name: "history_map",   // label, fields, example: see schema.json
  build(s, A) {
    const H = Stage.history;
    const W = A.W, Hh = A.H;
    const fail = (msg) => {
      const box = A.el("div", "abs", A.root, { left: 80, top: 80, right: 80, padding: "28px 32px", background: "#2a1d1d", color: "#ffd9d0", fontSize: "30px", lineHeight: 1.35, borderRadius: "12px", direction: "ltr", textAlign: "left" });
      box.textContent = "history_map: " + msg;
      if (window.console) console.error("history_map: " + msg);
    };
    if (!H) { fail("Stage.history is not loaded (stage/history-core.js)"); return; }
    const parse = (v) => { if (typeof v !== "string") return v; try { return JSON.parse(v); } catch (_) { return null; } };
    const col = (tok) => H.color(tok);
    const FONT = '"Inter", "Vazirmatn", sans-serif'; // bundled fonts only (khordegir/fonts): no network, same glyphs everywhere

    const found = H.asset(String(s.map_asset || ""));
    if (found.error) { fail(found.error); return; }
    const dims = found.asset.dimensions || [1600, 900];
    const mapW = +dims[0], mapH = +dims[1];
    const vp = H.viewport(W, Hh, mapW, mapH, "cover");

    // camera: an explicit move, or a still frame; endpoints are clamped so what is interpolated is what is shown
    const camRaw = parse(s.camera) || {};
    const move = {
      from: H.parseCamera(camRaw.from || camRaw.to),
      to: H.parseCamera(camRaw.to || camRaw.from),
      at_s: +camRaw.at_s || 0,
      duration_s: +camRaw.duration_s || 0,
      ease: camRaw.ease || H.contract.default_ease,
    };
    H.ease(move.ease, 0); // unknown token → throws here (lint blocks it before render)

    /* ---- base map layer (map pixel space, one CSS matrix per frame) */
    const frame = A.el("div", "abs fullbleed", A.root, { left: 0, top: 0, width: W, height: Hh, overflow: "hidden", background: col("atlasPaper") });
    const mapLayer = A.el("div", "abs", frame, { left: 0, top: 0, width: mapW, height: mapH, transformOrigin: "0 0" });
    const img = A.el("img", "abs", mapLayer, { left: 0, top: 0, width: mapW, height: mapH });
    img.alt = "";
    img.decoding = "sync";
    img.src = found.url;
    Stage._imgs.push(img); // core waits for decode before the first frame

    // seeded paper grain (map space): the same specks for the same project / slide / seed on every machine
    const r = H.rng(s, "paper");
    const NS = "http://www.w3.org/2000/svg";
    const grain = document.createElementNS(NS, "svg");
    grain.setAttribute("viewBox", `0 0 ${mapW} ${mapH}`);
    grain.setAttribute("width", mapW); grain.setAttribute("height", mapH);
    Object.assign(grain.style, { position: "absolute", left: "0px", top: "0px" });
    for (let i = 0; i < 90; i++) {
      const c = document.createElementNS(NS, "circle");
      c.setAttribute("cx", (r() * mapW).toFixed(2));
      c.setAttribute("cy", (r() * mapH).toFixed(2));
      c.setAttribute("r", (0.8 + r() * 1.8).toFixed(2));
      c.setAttribute("fill", col("atlasInkSoft"));
      c.setAttribute("opacity", (0.10 + r() * 0.16).toFixed(3));
      grain.appendChild(c);
    }
    mapLayer.appendChild(grain);

    /* ---- places (viewport space: symbols keep their size while the map zooms) */
    const overlay = A.el("div", "abs", frame, { left: 0, top: 0, width: W, height: Hh, pointerEvents: "none" });
    const places = (Array.isArray(parse(s.places)) ? parse(s.places) : []).filter((p) => p && typeof p === "object");
    const solid = { high: true, medium: true };
    const pins = places.map((p) => {
      const primary = (p.priority || "primary") === "primary";
      const size = primary ? 26 : 18;
      const pin = A.el("div", "abs", overlay, { left: 0, top: 0, width: 0, height: 0 });
      const dot = A.el("div", "abs", pin, {
        left: -size / 2, top: -size / 2, width: size, height: size, borderRadius: "50%", boxSizing: "border-box",
        background: solid[p.certainty] ? col("atlasRust") : col("atlasPaperLight"),
        border: `${primary ? 5 : 4}px ${solid[p.certainty] ? "solid" : "dashed"} ${col("atlasRust")}`,
        boxShadow: `0 0 0 3px ${col("atlasPaperLight")}`,
      });
      const label = A.el("div", "abs", pin, {
        left: size / 2 + 16, top: -(primary ? 26 : 20), whiteSpace: "nowrap", direction: "ltr",
        fontFamily: FONT, fontWeight: primary ? 600 : 400, fontSize: (primary ? 40 : 30) + "px",
        lineHeight: 1.1, color: col("atlasInk"), textShadow: `0 0 6px ${col("atlasPaperLight")}, 0 0 2px ${col("atlasPaperLight")}`,
      });
      label.textContent = String(p.label || "");
      return { p, pin, dot, label };
    });

    /* ---- title cartouche */
    if (s.title || s.period_label) {
      const cart = A.el("div", "abs", A.root, {
        left: 64, top: 56, padding: "18px 28px 20px", background: col("atlasPaperLight"), direction: "ltr", textAlign: "left",
        border: `2px solid ${col("atlasInk")}`, boxShadow: `6px 6px 0 ${col("atlasPaperDeep")}`, maxWidth: (W * 0.55) + "px",
      });
      if (s.title) {
        const t = A.el("div", "", cart, { fontFamily: FONT, fontWeight: 600, fontSize: "46px", lineHeight: 1.1, color: col("atlasInk") });
        t.textContent = String(s.title);
        A.field("title", t);
      }
      if (s.period_label) {
        const pl = A.el("div", "", cart, { marginTop: "6px", fontFamily: FONT, fontWeight: 400, fontSize: "22px", letterSpacing: "0.06em", textTransform: "uppercase", color: col("atlasInkSoft") });
        pl.textContent = String(s.period_label);
        A.field("period_label", pl);
      }
      Stage.tl.fromTo(cart, { opacity: 0 }, { opacity: 1, duration: 0.6, ease: H.gsapEase("soft_out"), immediateRender: true }, 0.2);
    }

    /* ---- events → timeline (explicit timing only; cue-only events use their fallback_s) */
    const evs = (Array.isArray(parse(s.events)) ? parse(s.events) : []).filter((e) => e && typeof e === "object");
    const evAt = (e) => (e.at_s != null ? +e.at_s : e.fallback_s != null ? +e.fallback_s : 0);
    const reveal = evs.find((e) => e.action === "reveal");
    const rAt = reveal ? evAt(reveal) : 0, rDur = reveal ? +reveal.duration_s || 0.8 : 0.8;
    Stage.tl.fromTo(mapLayer, { opacity: 0 }, { opacity: 1, duration: rDur, ease: H.gsapEase((reveal && reveal.ease) || "soft_out"), immediateRender: true }, rAt);
    pins.forEach((pp, i) => {
      const ev = evs.find((e) => e.action === "place" && e.target === pp.p.id);
      const at = ev ? evAt(ev) : rAt + rDur + 0.15 * i;
      const dur = ev ? +ev.duration_s || 0.6 : 0.6;
      const ease = H.gsapEase((ev && ev.ease) || "gentle_settle");
      Stage.tl.fromTo(pp.dot, { opacity: 0, scale: 0.2 }, { opacity: 1, scale: 1, duration: dur, ease, immediateRender: true }, at);
      Stage.tl.fromTo(pp.label, { opacity: 0, x: -14 }, { opacity: 1, x: 0, duration: dur, ease, immediateRender: true }, at + dur * 0.35);
    });

    /* ---- camera: one pure function of time, applied on every seek (preview and export alike) */
    if (move.duration_s > 0) Stage.tl.to({ _cam: 0 }, { _cam: 1, duration: move.duration_s, ease: "none" }, move.at_s); // keeps the move inside the clip
    const apply = (t) => {
      const cam = H.cameraAt(t, move, vp);
      const m = H.mapMatrix(cam, vp);
      mapLayer.style.transform = `matrix(${m.scale},0,0,${m.scale},${m.tx},${m.ty})`;
      pins.forEach((pp) => {
        const xy = H.toViewport(+pp.p.x, +pp.p.y, cam, vp);
        pp.pin.style.transform = `translate(${xy[0].toFixed(2)}px,${xy[1].toFixed(2)}px)`;
      });
      Stage._historyCam = cam; // read by tests / the preview check
    };
    apply(0);
    Stage.onSeek(apply);
  },
});
