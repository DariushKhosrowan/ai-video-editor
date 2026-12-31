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
  const API = { find, islands };
  if (typeof module !== "undefined" && module.exports) module.exports = API;
  root.KhHandRoi = API;
})(typeof self !== "undefined" ? self : typeof window !== "undefined" ? window : globalThis);
