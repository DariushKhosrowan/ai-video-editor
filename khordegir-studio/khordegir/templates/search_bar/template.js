/* search_bar — "everyone was googling it": a browser window, the query is typed letter by letter with a caret,
   autocomplete suggestions drop under it (the `pick` one highlighted), then on `search_at` the page jumps to the
   results (result count, result cards, the `highlight` phrase marked). Typing keeps Persian letters joined (the
   typed prefix is one text node). Direction follows the query's language.
   Fields: query*, suggestions (list), pick (1-based), results [{title, url, snippet}], highlight, result_count,
   brand (wordmark, default "Google"), type_at, search_at, image (backdrop). Pure function of t. */
Stage.template({
  name: "search_bar",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("search_bar needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const X = VK.ctx(s, A, { texts: [s.query], name: "search_bar" });
    const qdir = VK.dirOf({ dir: s.dir }, s.query), qfa = qdir === "rtl";
    const font = qfa ? "Vazirmatn, Inter, sans-serif" : "Inter, Vazirmatn, sans-serif";
    const plate = VK.backdrop(X, s.image, { dim: 0.82, blur: 12, dur: 14 });
    const win = VK.div(X.root, { position: "absolute", left: "150px", top: "70px", width: "1620px", height: "940px", borderRadius: "26px", overflow: "hidden", background: "#FFFFFF",
      boxShadow: "0 60px 140px rgba(0,0,0,.7)", direction: qdir, fontFamily: font, color: "#202124" }, "vk-browser");
    const bar = VK.div(win, { height: "74px", background: "#F1F3F4", display: "flex", alignItems: "center", gap: "14px", padding: "0 28px", direction: "ltr", borderBottom: "1px solid #DADCE0" });
    ["#FF5F57", "#FEBC2E", "#28C840"].forEach((c) => VK.div(bar, { width: "20px", height: "20px", borderRadius: "50%", background: c }));
    const url = VK.div(bar, { marginLeft: "30px", flex: "1", height: "44px", borderRadius: "22px", background: "#fff", display: "flex", alignItems: "center", padding: "0 24px", font: "500 24px/1 Inter, sans-serif", color: "#5F6368" });
    url.textContent = "🔒  " + String(s.brand || "google").toLowerCase().replace(/\s+/g, "") + ".com";
    const page = VK.div(win, { position: "absolute", left: "0", right: "0", top: "74px", bottom: "0" });
    // --- home state: wordmark + box (moves to the top on search)
    const home = VK.div(page, { position: "absolute", left: "0", right: "0", top: "0", height: "100%" });
    const brand = String(s.brand || "Google");
    const mark = VK.div(home, { position: "absolute", left: "0", right: "0", top: "120px", textAlign: "center", direction: "ltr", font: `700 150px/1 "Product Sans", Montserrat, Inter, sans-serif`, letterSpacing: "-4px" });
    const COLS = ["#4285F4", "#EA4335", "#FBBC05", "#4285F4", "#34A853", "#EA4335"];
    Array.from(brand).forEach((ch, i) => { const sp = VK.div(mark, { color: COLS[i % COLS.length] }, "", "span"); sp.textContent = ch; });
    const BW = 1080;
    const box = VK.div(page, { position: "absolute", left: (810 - BW / 2) + "px", top: "330px", width: BW + "px", minHeight: "86px", borderRadius: "43px", background: "#fff",
      boxShadow: "0 2px 10px rgba(32,33,36,.22)", border: "1px solid #DFE1E5", overflow: "hidden" });
    const row = VK.div(box, { height: "86px", display: "flex", alignItems: "center", gap: "22px", padding: "0 34px" });
    const mag = '<svg viewBox="0 0 24 24" width="34" height="34"><path fill="#9AA0A6" d="M15.5 14h-.79l-.28-.27A6.47 6.47 0 0 0 16 9.5 6.5 6.5 0 1 0 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z"/></svg>';
    VK.div(row, { width: "34px", height: "34px", flex: "0 0 auto" }).innerHTML = mag;
    const field = VK.div(row, { flex: "1", font: `500 ${qfa ? 42 : 40}px/1.2 ${font}`, whiteSpace: "nowrap", overflow: "hidden" });
    const typed = VK.div(field, {}, "", "span");
    const caret = VK.div(field, { display: "inline-block", width: "3px", height: "46px", background: "#1A73E8", verticalAlign: "middle", marginInlineStart: "3px" }, "", "span");
    VK.div(row, { width: "34px", height: "40px", flex: "0 0 auto" }).innerHTML = '<svg viewBox="0 0 24 24" width="34" height="40"><path fill="#4285F4" d="M12 15c1.66 0 3-1.34 3-3V6c0-1.66-1.34-3-3-3S9 4.34 9 6v6c0 1.66 1.34 3 3 3z"/><path fill="#34A853" d="M11 18.92h2V22h-2z"/><path fill="#F4B400" d="M7 12H5c0 1.93.78 3.68 2.05 4.95l1.41-1.41A4.96 4.96 0 0 1 7 12z"/><path fill="#EA4335" d="M12 17c-1.38 0-2.63-.56-3.54-1.47l-1.41 1.41A6.99 6.99 0 0 0 12.01 19c3.87 0 6.98-3.13 6.98-7h-2c0 2.76-2.23 5-4.99 5z"/></svg>';
    const sugg = VK.items(s.suggestions).slice(0, 5);
    const pick = Math.max(0, Math.min(sugg.length - 1, (Number(s.pick) || 1) - 1));
    const list = VK.div(box, { borderTop: "1px solid #E8EAED", padding: "8px 0 16px" });
    const rows = sugg.map((it, i) => {
      const r = VK.div(list, { height: "70px", display: "flex", alignItems: "center", gap: "26px", padding: "0 34px", font: `500 ${qfa ? 36 : 34}px/1 ${font}` });
      VK.div(r, { width: "30px", height: "30px", flex: "0 0 auto", opacity: ".8" }).innerHTML = mag.replace(/34/g, "30");
      const tx = VK.div(r, { whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" });
      // the typed part in normal weight, the completion bold (like the real thing)
      const q = String(s.query || "");
      const txt = String(it.text || "");
      if (txt.startsWith(q)) { VK.div(tx, {}, "", "span").textContent = q; VK.div(tx, { fontWeight: "800" }, "", "span").textContent = txt.slice(q.length); } else tx.textContent = txt;
      return r;
    });
    // --- results state
    const res = VK.div(page, { position: "absolute", left: "0", right: "0", top: "150px", bottom: "0", padding: qfa ? "0 150px 0 120px" : "0 120px 0 150px", opacity: "0" });
    const cnt = VK.div(res, { font: `400 28px/1 ${font}`, color: "#70757A", margin: "10px 0 26px" });
    const nres = s.result_count ? VK.toNum(s.result_count) : 0;
    const results = VK.items(s.results).slice(0, 3).map((r, i) => {
      const c = VK.div(res, { marginBottom: "34px", maxWidth: "1250px" });
      const u = VK.div(c, { font: `400 26px/1.2 Inter, sans-serif`, color: "#202124", direction: "ltr", textAlign: qfa ? "right" : "left" }); u.textContent = r.url || "";
      const ti = VK.div(c, { font: `500 ${qfa ? 42 : 40}px/1.3 ${font}`, color: "#1A0DAB", margin: "8px 0" }); VK.rich(ti, VK.plain(r.title || r.text || ""));
      const sn = VK.div(c, { font: `400 ${qfa ? 32 : 30}px/1.55 ${font}`, color: "#4D5156" });
      const snip = String(r.snippet || r.sub || "");
      const hi = s.highlight && snip.includes(s.highlight) ? s.highlight : null;
      let mk = null;
      if (hi) { const k = snip.indexOf(hi); sn.appendChild(document.createTextNode(snip.slice(0, k))); mk = VK.div(sn, { fontWeight: "700", color: "#202124" }, "", "span"); mk.textContent = hi; VK.marker({ fa: qfa }, mk, "rgba(255,214,0,.75)"); sn.appendChild(document.createTextNode(snip.slice(k + hi.length))); } else sn.textContent = snip;
      return { c, mk };
    });

    const q = String(s.query || "");
    const nq = Array.from(q).length;
    const tType = X.at(s.type_at, 0.5);
    const typeDur = Math.min(3.2, Math.max(0.8, nq / 14));
    const tEnd = tType + typeDur;
    const tSearch = Math.max(tEnd + 0.5, X.at(s.search_at, tEnd + 1.1));
    for (let k = 0; k < Math.min(12, Math.ceil(nq / 4)); k += 1) X.cue(tType + (k * 4 / nq) * typeDur, "typewriter-key", "typing");
    X.cue(tSearch - 0.05, "click-mech", "search"); X.cue(tSearch + 0.1, "whoosh", "results");
    X.hold(Math.max(X.clock.end + 0.4, tSearch + (results.length ? 2.6 : 1.4)));
    X.seek((t) => {
      plate.update(t);
      const uw = VK.tw(t, 0.05, 0.7, "outQuint");
      win.style.opacity = E.smooth(t / 0.25).toFixed(3);
      win.style.transform = `translate3d(0,${((1 - uw) * 60).toFixed(1)}px,0) scale(${(0.96 + 0.04 * uw).toFixed(4)})`;
      const ut = VK.tw(t, tType, typeDur, "linear");
      typed.textContent = VK.typed(q, ut);
      const typing = t >= tType && t < tEnd;
      caret.style.opacity = typing || Math.floor(t * 2.2) % 2 === 0 ? "1" : "0";
      const showS = sugg.length ? E.smooth((t - (tType + typeDur * 0.45)) / 0.2) : 0;
      list.style.display = showS > 0 && t < tSearch ? "block" : "none";
      rows.forEach((r, i) => {
        r.style.opacity = E.smooth((t - (tType + typeDur * 0.45) - i * 0.06) / 0.2).toFixed(3);
        const sel = i === pick && t >= tEnd + 0.15;
        r.style.background = sel ? "#E8EAED" : "transparent";
      });
      const us = VK.tw(t, tSearch, 0.6, "outQuint");
      const searched = t >= tSearch;
      if (searched && sugg.length) typed.textContent = String(sugg[pick].text || q);
      mark.style.opacity = (1 - us).toFixed(3);
      mark.style.transform = `translate3d(0,${(-90 * us).toFixed(1)}px,0) scale(${(1 - 0.5 * us).toFixed(4)})`;
      box.style.top = VK.lerp(330, 34, us).toFixed(1) + "px";
      box.style.left = VK.lerp(810 - BW / 2, qfa ? 1620 - 150 - BW : 150, us).toFixed(1) + "px";
      res.style.opacity = E.smooth((t - tSearch - 0.2) / 0.3).toFixed(3);
      cnt.textContent = nres ? (qfa ? `حدود ${VK.num(nres * VK.tw(t, tSearch + 0.2, 1.2, "outExpo"), 0, "rtl")} نتیجه` : `About ${VK.num(nres * VK.tw(t, tSearch + 0.2, 1.2, "outExpo"), 0, "ltr")} results`) : "";
      results.forEach((r, i) => {
        VK.rise(r.c, t, tSearch + 0.35 + i * 0.18, { dist: 24, dur: 0.5 });
        if (r.mk) r.mk.sweep(VK.tw(t, tSearch + 1.1 + i * 0.18, 0.6, "smoother"));
      });
    });
  },
});
