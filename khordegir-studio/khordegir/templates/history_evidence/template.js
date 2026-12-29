/* history_evidence — one evidence still with its provenance (Phase 5.1; schema.json "history_scene": true).
   Draws the scene's evidence record named by evidence_view.show: the registry image fitted on the atlas paper, a
   provenance tag inside the image's top-left corner (ORIGINAL, REPLICA, RECONSTRUCTION, ILLUSTRATION, SYNTHETIC
   FIXTURE … + a plain qualifier; dashed rust frame for anything made later) and a caption card (label · date, where
   it is held / what it is based on, the asset credit).

   The tag is a child of the image group: it fades in and out WITH the image, so a reconstruction is never on screen
   without its label. The first block is Stage.history.evidence, the JS twin of khordegir/history/evidence.py (tag
   texts, caption lines, layout boxes; tests/test_history_evidence.py runs it in node and compares). It lives in the
   template file so no locked Stage file changes; constants come from HISTORY_CONTRACT.evidence. Everything is a pure
   function of the slide data and the seek time: no clock, no Math.random. */
(function () {
  "use strict";
  const root = typeof window !== "undefined" ? window : globalThis;
  const S = root.Stage;
  const H = S && S.history;
  if (!H || !H.contract || !H.contract.evidence || !H.carto) return;
  const EC = H.contract.evidence;
  const L = EC.layout;
  const tw = (t, size, weight, ls) => H.carto.textWidth(t, size, weight, ls || 0.0);
  const isObj = (v) => v != null && typeof v === "object" && !Array.isArray(v);
  const parse = (v) => { if (typeof v !== "string") return v; try { return JSON.parse(v); } catch (_) { return null; } };
  const E = {};

  const view = (slide) => { const v = parse(slide.evidence_view); return isObj(v) ? v : {}; };
  E.record = function (slide) {
    const all = parse(slide.evidence);
    const items = (Array.isArray(all) ? all : []).filter(isObj);
    const sid = view(slide).show;
    if (sid === undefined || sid === null) return items.length === 1 ? items[0] : null;
    for (const e of items) if (e.id === sid) return e;
    return null;
  };
  E.tagText = function (ev) {
    const st = ev.status;
    const t = Object.prototype.hasOwnProperty.call(EC.tag, st) ? EC.tag[st] : ["UNKNOWN STATUS", ""];
    let word = t[0];
    const note = t[1];
    if (ev.kind === "photograph" && (st === "authentic" || st === "restoration")) word = st === "authentic" ? EC.photo_tag : "RESTORED PHOTOGRAPH";
    return [word, note];
  };
  E.captionLines = function (ev, asset) {
    let title = String(ev.label || "");
    if (ev.date_label) title = title + " · " + String(ev.date_label);
    const lines = [{ role: "title", text: title }];
    const st = ev.status;
    if (EC.originals.indexOf(st) >= 0 && ev.holder) {
      let meta = String(ev.holder);
      if (ev.accession) meta = meta + ", " + String(ev.accession);
      lines.push({ role: "meta", text: meta });
    } else if (EC.made.indexOf(st) >= 0 && ev.basis) {
      lines.push({ role: "meta", text: "Based on: " + String(ev.basis) });
    }
    if (asset) {
      let credit = String(asset.attribution || asset.creator || "");
      const lic = String(asset.license || "");
      if (lic) credit = (credit ? credit + " · " : "") + lic;
      if (credit) lines.push({ role: "credit", text: credit });
    }
    return lines;
  };
  const sizeOf = (role) => ({ title: [L.cap_title, 600], meta: [L.cap_meta, 400], credit: [L.cap_credit, 400] })[role];
  E.fitText = function (text, size, weight, maxW) {
    if (tw(text, size, weight) <= maxW) return text;
    let words = text.split(" ");
    while (words.length > 1) {
      words = words.slice(0, -1);
      const t = words.join(" ") + " …";
      if (tw(t, size, weight) <= maxW) return t;
    }
    return words[0];
  };
  E.plan = function (slide, asset, width, height) {
    const ev = E.record(slide);
    if (ev === null) throw new Error("evidence_view.show names no evidence record (or the slide has several and no show)");
    const v = view(slide);
    const k = Math.min(width, height) / 1080.0;
    const dims = (asset && asset.dimensions) || [1600, 900];
    const iw = +dims[0], ih = +dims[1];
    const m = L.margin * k, top = L.top * k, gap = L.gap * k;
    const showCap = v.caption === undefined ? true : v.caption !== "hidden";
    const lines = showCap ? E.captionLines(ev, asset) : [];
    const capMax = Math.min(width - 2 * m, L.cap_max_w * k);
    const pad = L.cap_pad * k;
    const bd = L.border * k;   // the card's and the tag's border (inside their border-box)
    const outLines = [];
    let capH = 0.0, capW = 0.0;
    lines.forEach((ln) => {
      const sw = sizeOf(ln.role), size = sw[0], weight = sw[1];
      const t = E.fitText(ln.text, size * k, weight, capMax - 2 * pad - 2 * bd);
      const w = tw(t, size * k, weight);
      const h = size * k * L.cap_line;
      outLines.push({ role: ln.role, text: t, size: size * k, weight, w, h });
      capH += h;
      if (w > capW) capW = w;
    });
    let capBox = null;
    if (outLines.length) { capW = capW + 2 * pad + 2 * bd; capH = capH + 2 * pad + 2 * bd; }
    const availH = height - top - m - (outLines.length ? (capH + gap) : 0.0);
    const availW = width - 2 * m;
    let s = availW / iw;
    if (ih * s > availH) s = availH / ih;
    const w = iw * s, h = ih * s;
    const x = (width - w) / 2;
    const y = top + (availH - h) / 2;
    const img = [x, y, w, h];
    if (outLines.length) {
      capBox = [x, y + h + gap, capW, capH];
      if (capW > w) capBox[0] = (width - capW) / 2;
    }
    const wn = E.tagText(ev), word = wn[0], note = wn[1];
    let tagBox = null, tag = null;
    if (v.provenance !== "hidden" || ev.status !== "authentic") {
      const ts = L.tag_size * k, ns = L.tag_note_size * k;
      const ww = tw(word, ts, 600, L.tag_ls);
      const nw = note ? tw(note, ns, 400) : 0.0;
      const px = L.tag_pad_x * k, py = L.tag_pad_y * k;
      const tW = (ww > nw ? ww : nw) + 2 * px + 2 * bd;
      const tH = ts * 1.2 + (note ? ns * 1.25 : 0.0) + 2 * py + 2 * bd;
      const ins = L.tag_inset * k;
      tagBox = [x + ins, y + ins, tW, tH];
      tag = { word, note, size: ts, note_size: ns, ls: L.tag_ls,
        color: Object.prototype.hasOwnProperty.call(EC.tag_color, ev.status) ? EC.tag_color[ev.status] : "atlasRust",
        dashed: EC.made.indexOf(ev.status) >= 0 };
    }
    return { id: ev.id === undefined ? null : ev.id, status: ev.status === undefined ? null : ev.status, k, image: img,
      tag_box: tagBox, tag, caption_box: capBox, lines: outLines, fade_s: L.fade_s };
  };
  H.evidence = E;
})();

Stage.template({
  name: "history_evidence",   // label, fields, example: see schema.json
  build(s, A) {
    const H = Stage.history;
    const W = A.W, Hh = A.H;
    const fail = (msg) => {
      const box = A.el("div", "abs", A.root, { left: 80, top: 80, right: 80, padding: "28px 32px", background: "#2a1d1d", color: "#ffd9d0", fontSize: "30px", lineHeight: 1.35, borderRadius: "12px", direction: "ltr", textAlign: "left" });
      box.textContent = "history_evidence: " + msg;
      if (window.console) console.error("history_evidence: " + msg);
    };
    if (!H || !H.evidence) { fail("Stage.history / its evidence engine is not loaded (stage/history-core.js, history-contract.js)"); return; }
    const E = H.evidence;
    const col = (tok) => H.color(tok) || H.color("atlasInk");
    const FONT = '"Inter", "Vazirmatn", sans-serif'; // bundled fonts only (khordegir/fonts)
    const ev = E.record(s);
    if (!ev) { fail("evidence_view.show names no evidence record of this slide"); return; }
    const found = H.asset(String(ev.asset_ref || ""));
    if (found.error) { fail(found.error); return; }
    let p;
    try { p = E.plan(s, found.asset, W, Hh); } catch (err) { fail(String(err && err.message || err)); return; }
    const k = p.k;
    const px = (v) => (+v).toFixed(2) + "px";

    /* ---- paper + seeded grain (same rule as the other history templates) */
    const frame = A.el("div", "abs fullbleed", A.root, { left: 0, top: 0, width: W, height: Hh, overflow: "hidden", background: col("atlasPaper") });
    const r = H.rng(s, "paper");
    const NS = "http://www.w3.org/2000/svg";
    const grain = document.createElementNS(NS, "svg");
    grain.setAttribute("viewBox", `0 0 ${W} ${Hh}`); grain.setAttribute("width", W); grain.setAttribute("height", Hh);
    Object.assign(grain.style, { position: "absolute", left: "0px", top: "0px" });
    for (let i = 0; i < 70; i++) {
      const c = document.createElementNS(NS, "circle");
      c.setAttribute("cx", (r() * W).toFixed(2)); c.setAttribute("cy", (r() * Hh).toFixed(2));
      c.setAttribute("r", (0.8 + r() * 1.6).toFixed(2)); c.setAttribute("fill", col("atlasInkSoft"));
      c.setAttribute("opacity", (0.08 + r() * 0.12).toFixed(3));
      grain.appendChild(c);
    }
    frame.appendChild(grain);

    /* ---- the image group: mount, image, neatline and the provenance tag (one opacity) */
    const [ix, iy, iw, ih] = p.image;
    const group = A.el("div", "abs", A.root, { left: 0, top: 0, width: W, height: Hh, opacity: 0 });
    group.setAttribute("data-evidence", String(p.id));
    A.el("div", "abs", group, { left: px(ix - 12 * k), top: px(iy - 12 * k), width: px(iw + 24 * k), height: px(ih + 24 * k),
      background: col("atlasPaperLight"), boxShadow: `${px(6 * k)} ${px(6 * k)} 0 ${col("atlasPaperDeep")}` });
    const img = A.el("img", "abs", group, { left: px(ix), top: px(iy), width: px(iw), height: px(ih) });
    img.alt = String(ev.label || "");
    img.decoding = "sync";
    img.src = found.url;
    Stage._imgs.push(img); // core waits for decode before the first frame
    A.el("div", "abs", group, { left: px(ix), top: px(iy), width: px(iw), height: px(ih), boxSizing: "border-box",
      border: `${px(2 * k)} solid ${col("atlasInk")}` });
    if (p.tag) {
      const [tx, ty, tW, tH] = p.tag_box;
      const t = p.tag;
      const tagEl = A.el("div", "abs", group, { left: px(tx), top: px(ty), width: px(tW), height: px(tH), boxSizing: "border-box",
        padding: `${px(H.contract.evidence.layout.tag_pad_y * k)} ${px(H.contract.evidence.layout.tag_pad_x * k)}`, background: col("atlasPaperLight"), direction: "ltr", textAlign: "left",
        border: `${px(H.contract.evidence.layout.border * k)} ${t.dashed ? "dashed" : "solid"} ${col(t.color)}`, whiteSpace: "nowrap" });
      tagEl.setAttribute("data-provenance", String(p.status));
      const w1 = A.el("div", "", tagEl, { fontFamily: FONT, fontWeight: 600, fontSize: px(t.size), lineHeight: 1.2,
        letterSpacing: (t.ls * t.size).toFixed(2) + "px", color: col(t.color) });
      w1.textContent = t.word;
      if (t.note) {
        const w2 = A.el("div", "", tagEl, { fontFamily: FONT, fontWeight: 400, fontSize: px(t.note_size), lineHeight: 1.25, color: col("atlasInkSoft") });
        w2.textContent = t.note;
      }
    }

    /* ---- caption card */
    let cap = null;
    if (p.caption_box) {
      const [cx, cy, cw, ch] = p.caption_box;
      cap = A.el("div", "abs", A.root, { left: px(cx), top: px(cy), width: px(cw), height: px(ch), boxSizing: "border-box",
        padding: px(H.contract.evidence.layout.cap_pad * k), background: col("atlasPaperLight"), border: `${px(H.contract.evidence.layout.border * k)} solid ${col("atlasInk")}`,
        direction: "ltr", textAlign: "left", opacity: 0, whiteSpace: "nowrap" });
      cap.setAttribute("data-evidence-caption", String(p.id));
      p.lines.forEach((ln) => {
        const el = A.el("div", "", cap, { fontFamily: FONT, fontWeight: ln.weight, fontSize: px(ln.size), lineHeight: 1.3,
          color: col(ln.role === "title" ? "atlasInk" : "atlasInkSoft") });   // upright: the measured metrics are upright
        el.textContent = ln.text;
      });
    }

    /* ---- time: the image group (with its tag) fades in, then the caption; both hold to the end */
    const fade = p.fade_s;
    const ease = (q) => H.ease("soft_out", q);
    const apply = (time) => {
      const a = ease(Math.min(1, Math.max(0, (time - 0.1) / fade)));
      const c = ease(Math.min(1, Math.max(0, (time - 0.1 - fade * 0.5) / fade)));
      group.style.opacity = a.toFixed(4);
      if (cap) cap.style.opacity = c.toFixed(4);
      Stage._historyEvidence = { id: p.id, status: p.status, image: a, caption: c, tag: p.tag ? p.tag.word : null };
    };
    Stage.tl.to({ _ev: 0 }, { _ev: 1, duration: 0.1 + fade * 1.5, ease: "none" }, 0);
    apply(0);
    Stage.onSeek(apply);
  },
});
