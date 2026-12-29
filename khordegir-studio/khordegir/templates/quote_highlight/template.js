/* quote_highlight — a quote or document line with marker-pen highlights that sweep across the key words exactly
   when the narrator says them (viral-v1). Words wrapped in *stars* or listed in `highlights` get the marker.
   Paper look (default) or dark. Optional speaker line, eyebrow, background photo.
   Fields: quote*, highlights [words], speaker, role, eyebrow, image, paper (true|false), source.
   Pure function of t. */
Stage.template({
  name: "quote_highlight",
  build(s, A) {
    const S = Stage;
    const accent = A.color("accent");
    const clock = S.sayClock ? S.sayClock(s) : { t: (n, f) => f, end: 5 };
    const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
    const smooth = (u) => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };
    const res = (p) => (p && typeof A.resolveUrl === "function" ? A.resolveUrl(p) : p);
    const paper = s.paper !== false;
    const root = A.el("div", "qh-root fullbleed", A.root, { position: "absolute", inset: "0", overflow: "hidden", background: "#06080e", direction: "ltr" });
    root.setAttribute("data-cine-keep", "1");
    let im = null;
    if (s.image) {
      im = document.createElement("img"); im.src = res(s.image); im.alt = "";
      Object.assign(im.style, { position: "absolute", inset: "0", width: "100%", height: "100%", objectFit: "cover", filter: "blur(4px) brightness(.55)" });
      im.onerror = () => im.remove(); root.appendChild(im); if (S._imgs) S._imgs.push(im);
    }
    const sheet = A.el("div", "", root, { position: "absolute", left: "260px", right: "260px", top: "50%", transform: "translateY(-50%) rotate(-1.2deg)", padding: "80px 96px", boxSizing: "border-box", borderRadius: paper ? "6px" : "0",
      background: paper ? "#F4F0E6" : "transparent", boxShadow: paper ? "0 50px 120px rgba(0,0,0,.65)" : "none", color: paper ? "#14161c" : "#F8FAFC" });
    if (s.eyebrow) { const e = A.el("div", "t-eyebrow", sheet, { font: "800 26px/1 Inter,sans-serif", letterSpacing: ".22em", color: paper ? "#8a6a00" : accent, marginBottom: "30px" }); e.textContent = String(s.eyebrow).toUpperCase(); }
    const q = A.el("div", "t-quote", sheet, { font: paper ? "700 76px/1.22 Georgia,'Times New Roman',serif" : "900 80px/1.15 Montserrat,sans-serif" });
    const raw = String(s.quote || "");
    const want = new Set((Array.isArray(s.highlights) ? s.highlights : []).map((w) => String(w).toLowerCase().replace(/[^a-z0-9']/g, "")));
    const marks = [];
    let starOn = false;
    raw.split(/(\s+)/).forEach((tok) => {
      if (!tok) return;
      if (/^\s+$/.test(tok)) { q.appendChild(document.createTextNode(tok)); return; }
      let w = tok;
      const open = w.startsWith("*") || /^[“"‘(]\*/.test(w);
      if (open) starOn = true;
      const inStar = starOn;
      if (w.replace(/[“”"’‘).,!?:;]+$/, "").endsWith("*")) starOn = false;
      w = w.replace(/\*/g, "");
      const key = w.toLowerCase().replace(/[^a-z0-9']/g, "");
      const span = document.createElement("span"); span.textContent = w; span.style.position = "relative"; span.style.whiteSpace = "nowrap";
      if (inStar || want.has(key)) {
        const m = document.createElement("span");
        Object.assign(m.style, { position: "absolute", left: "-6px", right: "-6px", top: "18%", bottom: "6%", background: paper ? "rgba(255,214,10,.85)" : accent, zIndex: "-1", transformOrigin: "0 50%", transform: "scaleX(0)", borderRadius: "4px", mixBlendMode: paper ? "multiply" : "normal" });
        span.style.zIndex = "0"; span.style.isolation = "isolate";
        span.insertBefore(m, span.firstChild);
        marks.push({ m, key });
      }
      q.appendChild(span);
    });
    let sp = null;
    if (s.speaker) { sp = A.el("div", "t-label", sheet, { font: "800 32px/1.3 Inter,sans-serif", marginTop: "40px", color: paper ? "#3b3f47" : "#F8FAFC" }); sp.innerHTML = `— ${S.rich(s.speaker)}${s.role ? `<span style="font-weight:500;opacity:.75"> · ${S.rich(s.role)}</span>` : ""}`; }
    // highlight time: the word as spoken, else staggered after the sheet lands
    marks.forEach((o, i) => { const at = clock.t(o.key, null); o.at = at != null ? at : 1.0 + i * 0.35; });
    S.onSeek((t) => {
      const a = smooth((t - 0.1) / 0.55);
      sheet.style.opacity = a.toFixed(3);
      sheet.style.transform = `translateY(calc(-50% + ${((1 - a) * 60).toFixed(1)}px)) rotate(${(-1.2 - (1 - a) * 2).toFixed(2)}deg) scale(${(1 + 0.03 * smooth(t / Math.max(3, clock.end))).toFixed(4)})`;
      marks.forEach((o) => { o.m.style.transform = `scaleX(${smooth((t - o.at) / 0.35).toFixed(3)})`; });
      if (sp) sp.style.opacity = smooth((t - 0.6) / 0.5).toFixed(3);
    });
    if (S.fx && S.fx.cue) marks.forEach((o) => S.fx.cue(o.at, "swish", "marker"));
    S.tl.to({}, { duration: Math.max(3, clock.end + 0.5) }, 0);
  },
});
