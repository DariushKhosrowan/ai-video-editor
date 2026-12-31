/* Presenter Studio — where the raised hand is, for the person model's detail pass (P9). Mirror: presenter_ml.hand_roi.
   From the multiclass model's body-skin confidence (class 2: hands and arms; the face is class 3) and its person mask,
   both mw×mh over the whole frame: the skin blob that reaches highest (a raised hand, a fist by the head), its top part
   (the hand, not the forearm), padded to a square crop in camera pixels. null when there is no hand worth a second run
   (none, too small, or the crop would be nearly the whole frame anyway).

   KhHandRoi.find(skin Float32Array|number[] (0..1), person Uint8Array (0..255), mw, mh, W, H, face?) → {x, y, s} | null
   face (class 3 confidence): a skin blob right under the face is his neck, not a hand */
(function (root) {
  "use strict";
  function find(skin, person, mw, mh, W, H, face) {
    const n = mw * mh, lab = new Int32Array(n), stack = new Int32Array(n);
    let best = null, nl = 0;
    let fx0 = mw, fx1 = -1, fy0 = mh, fy1 = -1;
    if (face) for (let i = 0; i < n; i++) if (face[i] > 0.5) { const x = i % mw, y = (i - x) / mw; if (x < fx0) fx0 = x; if (x > fx1) fx1 = x; if (y < fy0) fy0 = y; if (y > fy1) fy1 = y; }
    for (let i = 0; i < n; i++) {
      if (lab[i] || !(skin[i] > 0.5 && person[i] > 128)) continue;
      nl += 1; let sp = 0, area = 0, x0 = mw, x1 = -1, y0 = mh, y1 = -1; stack[sp++] = i; lab[i] = nl;
      while (sp) {
        const k = stack[--sp], x = k % mw, y = (k - x) / mw; area += 1;
        if (x < x0) x0 = x; if (x > x1) x1 = x; if (y < y0) y0 = y; if (y > y1) y1 = y;
        const nb = [x > 0 ? k - 1 : -1, x < mw - 1 ? k + 1 : -1, y > 0 ? k - mw : -1, y < mh - 1 ? k + mw : -1];
        for (const j of nb) if (j >= 0 && !lab[j] && skin[j] > 0.5 && person[j] > 128) { lab[j] = nl; stack[sp++] = j; }
      }
      if (area < 24) continue;
      // his neck (and chest skin) under the face: not a hand
      if (fx1 >= fx0) { const cx = (x0 + x1) / 2, fw = fx1 - fx0 + 1; if (cx > fx0 - 0.15 * fw && cx < fx1 + 0.15 * fw && y0 >= (fy0 + fy1) / 2) continue; }
      if (!best || y0 < best.y0) best = { id: nl, area, x0, x1, y0, y1 };
    }
    if (!best) return null;
    const sx = W / mw, sy = H / mh;
    // the hand = the blob's top part: about 1.3× its width at the top, 110…330 camera px at 720p (scaled with H)
    const kH = H / 720;
    let hx0 = mw, hx1 = -1, hy1 = best.y0;
    const rowsTop = Math.max(2, Math.round(Math.min(330 * kH, Math.max(110 * kH, 0)) / sy));
    // width of the blob over its first rows decides how tall the hand is
    let wTop = 0;
    for (let y = best.y0; y < Math.min(mh, best.y0 + rowsTop); y++) {
      let a = mw, b = -1;
      for (let x = best.x0; x <= best.x1; x++) if (lab[y * mw + x] === best.id) { if (x < a) a = x; if (x > b) b = x; }
      if (b >= a) wTop = Math.max(wTop, (b - a + 1) * sx);
    }
    const handH = Math.max(110 * kH, Math.min(330 * kH, wTop * 1.3));
    const yEnd = Math.min(mh - 1, best.y0 + Math.ceil(handH / sy));
    for (let y = best.y0; y <= yEnd; y++) for (let x = best.x0; x <= best.x1; x++) if (lab[y * mw + x] === best.id) { if (x < hx0) hx0 = x; if (x > hx1) hx1 = x; hy1 = y; }
    if (hx1 < hx0) return null;
    const bx0 = hx0 * sx, bx1 = (hx1 + 1) * sx, by0 = best.y0 * sy, by1 = (hy1 + 1) * sy;
    const big = Math.max(bx1 - bx0, by1 - by0);
    if (big > 0.62 * H) return null;   // a hand that big: the full pass already sees it at a fine enough scale
    let s = Math.max(160 * kH, Math.min(big * 1.6, 0.62 * H));
    s = Math.round(Math.min(s, W, H));
    let x = Math.round((bx0 + bx1) / 2 - s / 2), y = Math.round((by0 + by1) / 2 - s / 2);
    x = Math.max(0, Math.min(W - s, x)); y = Math.max(0, Math.min(H - s, y));
    return { x, y, s };
  }
  // P9: drop the model's islands — blobs apart from him that are not a person (in a dark room the lifted sensor noise
  // and a door frame became "person" blobs at full confidence). A blob stays when it is the biggest, or ≥ 30 % of the
  // biggest's size (another person), or has his face skin in it, or is mostly body skin (a hand the model cut off his arm).
  // person: Uint8Array 0..255 (changed in place); skin / face: class confidences 0..1 or null. Returns the number dropped.
  function islands(person, skin, face, mw, mh) {
    const n = mw * mh, lab = new Int32Array(n), stack = new Int32Array(n), info = [];
    let nl = 0;
    for (let i = 0; i < n; i++) {
      if (lab[i] || person[i] < 64) continue;
      nl += 1; let sp = 0, area = 0, sk = 0, fc = 0; stack[sp++] = i; lab[i] = nl;
      while (sp) {
        const k = stack[--sp], x = k % mw; area += 1;
        if (skin && skin[k] > 0.5) sk += 1; if (face && face[k] > 0.5) fc += 1;
        const nb = [x > 0 ? k - 1 : -1, x < mw - 1 ? k + 1 : -1, k >= mw ? k - mw : -1, k < n - mw ? k + mw : -1];
        for (const j of nb) if (j >= 0 && !lab[j] && person[j] >= 64) { lab[j] = nl; stack[sp++] = j; }
      }
      info.push({ area, sk, fc });
    }
    if (nl < 2) return 0;
    const big = Math.max(...info.map((o) => o.area));
    const drop = info.map((o) => !(o.area === big || o.area >= 0.3 * big || o.fc >= 4 || (o.sk >= 0.3 * o.area && o.area >= 6)));
    let dropped = 0;
    for (let i = 0; i < n; i++) if (lab[i] && drop[lab[i] - 1]) { person[i] = 0; }
    for (const d of drop) if (d) dropped += 1;
    return dropped;
  }
  // P11: enclosed room pockets. The person model fills a small patch of wall that his hand and his face (or head) close
  // in on all sides — the grey wall between the index finger, the thumb side and the cheek / beard: the model is
  // SURE there (≈ 1.0), so no edge test downstream ever reaches it, and with no valid background scan nothing else
  // does either. Here, at the model's size with the frame's colours (rgba: the model's own copy, mw×mh RGBA 0..255):
  // a patch of "person" whose colour matches the room the model is sure of nearby (≤ 160 camera px at 720p), that is
  // mostly bordered by him (≥ 75 %, not by the room), a good share of that border is skin (a hand, his face — not
  // his shirt or hair) on both sides of it, and clearly unlike the parts of him round it, is the room: its mask drops to the room's level.
  // A grey shirt in a grey room is one big patch bordered by shirt, not a small one bordered by skin: it stays.
  // lifted: a dark frame lifted for the model — a bigger patch and a closer colour match are asked (a dark wristband
  // and a shadowed forearm matched the lifted wall).
  // Mirror: presenter_ml.pockets. Changes person in place; returns the number of cells opened.
  function skinLike(r, g, b) { return 0.299 * r + 0.587 * g + 0.114 * b > 0.2 && r - g > 0.07 && g >= b * 0.8 && r - b > 0.1 * r; }
  let B0 = null;
  function buf(n) {
    if (!B0 || B0.n !== n) B0 = { n, col: new Float32Array(n * 3), tmp: new Float32Array(n * 3), cand: new Uint8Array(n), dB: new Float32Array(n),
      lab: new Int32Array(n), stack: new Int32Array(n), pix: new Int32Array(n), prb: new Int32Array(4 * n), pm: new Float32Array(n * 3 + 3), okL: new Uint8Array(n + 1) };
    return B0;
  }
  function pockets(person, rgba, mw, mh, skin, face, lifted, hair, oval) {
    const n = mw * mh;
    // P12: a dark probe (his beard) counts as a side only near his face — a watch / dark sleeve beside the wrist is no
    // beard (the black hole at the owner's wrist). oval undefined: no face detector ran (P11 rule: dark counts anywhere)
    const nearF = oval === undefined ? null : near(oval, mw, mh, 1.9);
    if (!rgba || rgba.length < n * 4) return 0;
    const hist = new Int32Array(256);
    for (let i = 0; i < n; i++) hist[person[i]] += 1;
    let f = 0, acc = 0;
    for (f = 0; f < 256; f++) { acc += hist[f]; if (acc >= 0.15 * n) break; }
    f = Math.min(f, 51);
    const roomT = f + 10;
    // the colour, 3×3 mean (edge pixels repeated)
    const B = buf(n), col = B.col;
    // separable: rows of 3, then columns of 3
    const tmp = B.tmp;
    for (let y = 0; y < mh; y++) for (let x = 0; x < mw; x++) {
      const k0 = (y * mw + Math.max(0, x - 1)) * 4, k1 = (y * mw + x) * 4, k2 = (y * mw + Math.min(mw - 1, x + 1)) * 4, i = (y * mw + x) * 3;
      tmp[i] = rgba[k0] + rgba[k1] + rgba[k2]; tmp[i + 1] = rgba[k0 + 1] + rgba[k1 + 1] + rgba[k2 + 1]; tmp[i + 2] = rgba[k0 + 2] + rgba[k1 + 2] + rgba[k2 + 2]; }
    for (let y = 0; y < mh; y++) { const y0 = Math.max(0, y - 1) * mw, y2 = Math.min(mh - 1, y + 1) * mw;
      for (let x = 0; x < mw; x++) { const i = (y * mw + x) * 3, i0 = (y0 + x) * 3, i2 = (y2 + x) * 3;
        col[i] = (tmp[i0] + tmp[i] + tmp[i2]) / 2295; col[i + 1] = (tmp[i0 + 1] + tmp[i + 1] + tmp[i2 + 1]) / 2295; col[i + 2] = (tmp[i0 + 2] + tmp[i + 2] + tmp[i2 + 2]) / 2295; } }
    // the sure room's mean colour in blocks of ≈ 40 camera px (32 × 18 over the frame)
    const bw = Math.max(1, Math.round(mw / 32)), bh = Math.max(1, Math.round(mh / 18)), nbx = Math.ceil(mw / bw), nby = Math.ceil(mh / bh), nb = nbx * nby;
    const bs = new Float32Array(nb * 3), bc = new Int32Array(nb), lo = new Float32Array(nb * 3).fill(9), hi = new Float32Array(nb * 3).fill(-9);
    for (let i = 0; i < n; i++) if (person[i] < roomT) { const x = i % mw, y = (i - x) / mw, j = ((y / bh | 0) * nbx + (x / bw | 0));
      bc[j] += 1; bs[j * 3] += col[i * 3]; bs[j * 3 + 1] += col[i * 3 + 1]; bs[j * 3 + 2] += col[i * 3 + 2]; }
    for (let j = 0; j < nb; j++) if (bc[j] >= 3) { bs[j * 3] /= bc[j]; bs[j * 3 + 1] /= bc[j]; bs[j * 3 + 2] /= bc[j]; } else bc[j] = 0;
    // each block's room colours within ±4 blocks, as a short list (a mean within 0.01 of one already listed is left
    // out — a plain wall gives dozens of near-equal means), and their range: a cell outside it (+0.07) is no candidate
    const lst = new Array(nb).fill(null);   // built when a cell of him in that block first needs it
    const blockList = (bi) => {
      const by = bi / nbx | 0, bx = bi - by * nbx, o = bi * 3, L = [];
      for (let v = Math.max(0, by - 4); v <= Math.min(nby - 1, by + 4); v++) for (let u = Math.max(0, bx - 4); u <= Math.min(nbx - 1, bx + 4); u++) {
        const j = v * nbx + u; if (!bc[j]) continue;
        const r = bs[j * 3], g = bs[j * 3 + 1], b = bs[j * 3 + 2]; let dup = false;
        for (let t = 0; t < L.length; t += 3) { const er = r - L[t], eg = g - L[t + 1], eb = b - L[t + 2]; if (er * er + eg * eg + eb * eb < 1e-4) { dup = true; break; } }
        if (dup) continue;
        L.push(r, g, b);
        if (r < lo[o]) lo[o] = r; if (r > hi[o]) hi[o] = r; if (g < lo[o + 1]) lo[o + 1] = g; if (g > hi[o + 1]) hi[o + 1] = g; if (b < lo[o + 2]) lo[o + 2] = b; if (b > hi[o + 2]) hi[o + 2] = b; }
      return (lst[bi] = Float32Array.from(L)); };
    const cand = B.cand, dB = B.dB; cand.fill(0);
    let nc = 0;
    for (let i = 0; i < n; i++) {
      if (person[i] < 128) continue;
      const x = i % mw, y = (i - x) / mw, bi = (y / bh | 0) * nbx + (x / bw | 0), o = bi * 3;
      const L = lst[bi] || blockList(bi);
      const r = col[i * 3], g = col[i * 3 + 1], b = col[i * 3 + 2];
      if (r < lo[o] - 0.07 || r > hi[o] + 0.07 || g < lo[o + 1] - 0.07 || g > hi[o + 1] + 0.07 || b < lo[o + 2] - 0.07 || b > hi[o + 2] + 0.07) continue;
      let d = 81;
      for (let t = 0; t < L.length; t += 3) { const er = r - L[t], eg = g - L[t + 1], eb = b - L[t + 2], e = er * er + eg * eg + eb * eb; if (e < d) d = e; }
      if (d < 0.0049) { cand[i] = 1; dB[i] = Math.sqrt(d); nc += 1; }
    }
    if (!nc) return 0;
    const lab = B.lab, stack = B.stack, pix = B.pix, prb = B.prb; lab.fill(0);
    let nl = 0, opened = 0; const pm = B.pm, okL = B.okL; okL.fill(0); const done = [];
    for (let i0 = 0; i0 < n; i0++) {
      if (!cand[i0] || lab[i0]) continue;
      nl += 1; let sp = 0, np = 0, nq = 0; stack[sp++] = i0; lab[i0] = nl;
      let cr = 0, cg = 0, cb = 0, sd = 0, nRoom = 0, nPers = 0, nSkin = 0, nHair = 0; const sD = [0, 0, 0, 0];
      while (sp) {
        const k = stack[--sp], x = k % mw; pix[np++] = k;
        cr += col[k * 3]; cg += col[k * 3 + 1]; cb += col[k * 3 + 2]; sd += dB[k];
        const y = (k - x) / mw;
        for (let d = 0; d < 4; d++) {
          const dx = d === 0 ? -1 : d === 1 ? 1 : 0, dy = d === 2 ? -1 : d === 3 ? 1 : 0;
          if (x + dx < 0 || x + dx >= mw || y + dy < 0 || y + dy >= mh) continue;
          const j = k + dy * mw + dx;
          if (cand[j]) { if (!lab[j]) { lab[j] = nl; stack[sp++] = j; } continue; }
          if (person[j] < 128) { nRoom += 1; continue; }
          nPers += 1;
          // his colour there: 3 cells further out (the cell next to the patch is a mix of him and the wall)
          const x3 = x + 4 * dx, y3 = y + 4 * dy, j3 = y3 * mw + x3;
          const t = x3 >= 0 && x3 < mw && y3 >= 0 && y3 < mh && person[j3] >= 128 && !cand[j3] ? j3 : j;
          prb[nq++] = t;
          const isSkin = (skin && skin[t] > 0.5) || (face && face[t] > 0.5) || skinLike(col[t * 3], col[t * 3 + 1], col[t * 3 + 2]);
          if (isSkin) nSkin += 1;
          if (hair && hair[t] > 0.5) nHair += 1;
          // the sides: with the multiclass classes, only his skin, face or hair (beard) classes — a watch between his hand
          // and a sleeve has clothes on one side; without them, skin-coloured or dark (beard) probes
          if (hair && skin && face ? (skin[t] > 0.5 || face[t] > 0.5 || hair[t] > 0.5)
            : (isSkin || ((!nearF || nearF[t]) && 0.299 * col[t * 3] + 0.587 * col[t * 3 + 1] + 0.114 * col[t * 3 + 2] < 0.2))) sD[d] += 1;
        }
      }
      if (!nPers || np < (lifted ? 16 : 12) || np > 0.04 * n || nRoom > 0.25 * (nPers + nRoom) || nSkin < 0.3 * nPers || sd / np > (lifted ? 0.035 : 0.06)) continue;
      // closed in BETWEEN him: skin (or his dark beard) on both sides, each ≥ a fifth of the border — left and right, or
      // above and below — not the edge of a sleeve or a gap in his hair (mostly hair round it)
      // with the multiclass model's hair class: a patch mostly in his hair is a gap in it (not opened), and the sides
      // need only 2 probes each; without it (Balanced) each side needs a fifth of the border (hair highlights look like skin)
      if (hair && nHair >= 0.4 * nPers) continue;
      const sm = hair ? 2 : Math.max(2, 0.2 * nPers);
      if (!((sD[0] >= sm && sD[1] >= sm) || (sD[2] >= sm && sD[3] >= sm))) continue;
      // clearly unlike him round it: most of the border's probes differ from the patch's mean colour
      let nu = 0; const mr = cr / np, mg = cg / np, mb = cb / np;
      for (let t = 0; t < nq; t++) { const k = prb[t]; if (Math.hypot(col[k * 3] - mr, col[k * 3 + 1] - mg, col[k * 3 + 2] - mb) > 0.1) nu += 1; }
      if (nu < 0.6 * nPers) continue;
      // not a dark patch: in a dark room his hair, an eyebrow or a wristband between skin matches the dark wall
      if (0.299 * mr + 0.587 * mg + 0.114 * mb < 0.2) continue;
      for (let t = 0; t < np; t++) { const k = pix[t]; if (person[k] > f) person[k] = f; done.push(k); }
      opened += np; pm[nl * 3] = mr; pm[nl * 3 + 1] = mg; pm[nl * 3 + 2] = mb; okL[nl] = 1;
    }
    if (!opened) return 0;
    // the rim (2 rounds): a cell of "him" next to an opened patch whose colour is nearer the patch than his own colour
    // 3 cells further out is the wall mixed into a blurred finger edge (the grey haze / dark specks left beside it)
    for (let it = 0; it < 2; it++) {
      const add = [], seen = new Set();
      // the cells next to what is open (ascending, as a full scan would visit them)
      const fr = [];
      for (const k0 of done) { const x0 = k0 % mw;
        if (x0 > 0) fr.push(k0 - 1); if (x0 < mw - 1) fr.push(k0 + 1); if (k0 >= mw) fr.push(k0 - mw); if (k0 < n - mw) fr.push(k0 + mw); }
      fr.sort((p, q) => p - q);
      for (const k of fr) {
        if (seen.has(k)) continue; seen.add(k);
        if (lab[k] && okL[lab[k]] || person[k] < 128) continue;
        const x = k % mw, y = (k - x) / mw;
        for (let d = 0; d < 4; d++) {
          const dx = d === 0 ? -1 : d === 1 ? 1 : 0, dy = d === 2 ? -1 : d === 3 ? 1 : 0;
          if (x + dx < 0 || x + dx >= mw || y + dy < 0 || y + dy >= mh) continue;
          const j = k + dy * mw + dx, L = lab[j]; if (!L || !okL[L]) continue;
          const x3 = x - 3 * dx, y3 = y - 3 * dy; if (x3 < 0 || x3 >= mw || y3 < 0 || y3 >= mh) continue;
          const h = y3 * mw + x3;
          const dP = Math.hypot(col[k * 3] - pm[L * 3], col[k * 3 + 1] - pm[L * 3 + 1], col[k * 3 + 2] - pm[L * 3 + 2]);
          const dH = Math.hypot(col[k * 3] - col[h * 3], col[k * 3 + 1] - col[h * 3 + 1], col[k * 3 + 2] - col[h * 3 + 2]);
          if (dP < dH) { add.push(k, L); break; }
        }
      }
      for (let t = 0; t < add.length; t += 2) { const k = add[t]; lab[k] = add[t + 1]; if (person[k] > f) person[k] = f; opened += 1; done.push(k); }
      if (!add.length) break;
    }
    return opened;
  }
  // P12: his face. The owner's eyes went dark / see-through in a dim room: his eye whites and the shadowed sockets
  // matched his grey wall, and the steps that open "room-coloured" patches (the pockets pass here; the colour choke /
  // colour key in the GL matte where a dim room leaves the model < 0.99 on his face) cut them. A face detector (BlazeFace
  // short range, vendor/mediapipe) on a square crop round his head gives a box + 6 key points; the oval inside it
  // (eyes, brows, nose, mouth — not the cheeks' outer edge, where a hand pocket can sit) is always him: the mask is set
  // to 1 there and the composite keeps alpha 1 (cutout-gl.js u_faceOv). Mirror: presenter_ml.face_oval / face_guard.
  // det: {score, box: [x, y, w, h], kp: [[x, y] × 6]} in 0..1 of the square crop; crop [x0, y0, s] in frame px.
  // → {cx, cy, rx, ry} in 0..1 of the frame | null
  function faceOval(det, crop, W, H) {
    if (!det || !(det.score >= 0.5) || !det.box) return null;
    const [bx, by, bw, bh] = det.box, [x0, y0, s] = crop, kp = det.kp || [];
    // centred between the eyes and the mouth across (a turned head), on the box down
    const ex = kp.length >= 4 ? 0.25 * (kp[0][0] + kp[1][0]) + 0.5 * kp[3][0] : bx + bw / 2;
    return { cx: (x0 + ex * s) / W, cy: (y0 + (by + bh / 2) * s) / H, rx: 0.36 * bw * s / W, ry: 0.5 * bh * s / H };
  }
  // the cells of a mw×mh grid over the frame inside the oval scaled by k (Uint8Array 0/1)
  function near(ov, mw, mh, k) {
    const o = new Uint8Array(mw * mh);
    if (!ov) return o;
    const rx = ov.rx * k, ry = ov.ry * k, y0 = Math.max(0, Math.floor((ov.cy - ry) * mh)), y1 = Math.min(mh - 1, Math.ceil((ov.cy + ry) * mh));
    for (let y = y0; y <= y1; y++) { const v = ((y + 0.5) / mh - ov.cy) / ry; if (v * v > 1) continue; const hw = rx * Math.sqrt(1 - v * v);
      const xa = Math.max(0, Math.ceil((ov.cx - hw) * mw - 0.5)), xb = Math.min(mw - 1, Math.floor((ov.cx + hw) * mw - 0.5));
      for (let x = xa; x <= xb; x++) o[y * mw + x] = 1; }
    return o;
  }
  // the mask is 255 inside the face oval where the model said "him" (≥ 0.5 in the cell and its 8 neighbours) before any
  // pass opened something (pre: the mask then; default the mask itself) — a turned head's oval reaches past his profile
  // onto the wall, and that wall stays wall. Returns the number of cells raised.
  function faceGuard(person, mw, mh, ov, pre) {
    if (!ov) return 0;
    const m = near(ov, mw, mh, 1), b = pre || person; let k = 0;
    for (let y = 0; y < mh; y++) for (let x = 0; x < mw; x++) {
      const i = y * mw + x; if (!m[i] || person[i] === 255) continue;
      let ok = true;
      for (let v = Math.max(0, y - 1); v <= Math.min(mh - 1, y + 1) && ok; v++) for (let u = Math.max(0, x - 1); u <= Math.min(mw - 1, x + 1); u++) if (b[v * mw + u] < 128) { ok = false; break; }
      if (ok) { person[i] = 255; k += 1; }
    }
    return k;
  }
  // where to look for his face: a square crop (side = the frame's height) round the top of the person mask
  // (mw×mh, 0..255; the last frame's) — the detector is trained on faces filling a good part of a square picture
  function faceCrop(person, mw, mh, W, H) {
    const s = Math.min(W, H); let cx = W / 2;
    if (person) {
      let y0 = -1;
      for (let y = 0; y < mh && y0 < 0; y++) { let c = 0; for (let x = 0; x < mw; x++) if (person[y * mw + x] > 128) c += 1; if (c >= 3) y0 = y; }
      if (y0 >= 0) { let sx = 0, c = 0; const y1 = Math.min(mh, y0 + Math.max(2, Math.round(0.2 * mh)));
        for (let y = y0; y < y1; y++) for (let x = 0; x < mw; x++) if (person[y * mw + x] > 128) { sx += x; c += 1; }
        if (c) cx = (sx / c + 0.5) / mw * W; }
    }
    const x0 = Math.round(Math.max(0, Math.min(W - s, cx - s / 2))), y0 = Math.round((H - s) / 2);
    return [x0, y0, s];
  }
  // a MediaPipe FaceDetector result on a crop of size px → the best detection, normalised (faceOval's det)
  function bestFace(r, px) {
    const ds = (r && r.detections) || []; let b = null;
    for (const d of ds) { const sc = d.categories && d.categories[0] ? d.categories[0].score : 0; if (!b || sc > b.score) b = { score: sc, d }; }
    if (!b) return null;
    const bb = b.d.boundingBox;
    return { score: b.score, box: [bb.originX / px, bb.originY / px, bb.width / px, bb.height / px], kp: (b.d.keypoints || []).map((k) => [k.x, k.y]) };
  }
  const API = { find, islands, pockets, faceOval, faceGuard, faceCrop, bestFace, near };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  root.KhHandRoi = API;
})(typeof self !== "undefined" ? self : typeof window !== "undefined" ? window : globalThis);
