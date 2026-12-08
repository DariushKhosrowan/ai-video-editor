/* checklist_reveal — items tick one by one on the narration (viral-v1), also used as recap_stack.
   Each item slides in, its box draws a ✓ (or ✗ for tone "no") on its word; earlier items dim slightly so the
   newest one leads. Optional photo on the right third, title + eyebrow, closing `question` line (a phrase of
   the narration) that lands last.
   Fields: items* [{text, at, tone (yes|no|todo)}] or "text|at" strings, title, eyebrow, image, question,
   question_at, source. Pure function of t. */
(function () {
  const build = (s, A) => {
    const S = Stage;
    const accent = A.color("accent");
    const clock = S.sayClock ? S.sayClock(s) : { t: (n, f) => f, end: 5 };
    const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
    const smooth = (u) => { u = clamp(u, 0, 1); return u * u * (3 - 2 * u); };
    const back = (u) => { u = clamp(u, 0, 1); const c1 = 1.6, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); };
    const res = (p) => (p && typeof A.resolveUrl === "function" ? A.resolveUrl(p) : p);
    const root = A.el("div", "cl-root fullbleed", A.root, { position: "absolute", inset: "0", overflow: "hidden", background: "#06080e", direction: "ltr", fontFamily: "Inter,Montserrat,Vazirmatn,sans-serif" });
    root.setAttribute("data-cine-keep", "1");
    let im = null;
    if (s.image) {
      im = document.createElement("img"); im.src = res(s.image); im.alt = "";
      Object.assign(im.style, { position: "absolute", inset: "0", width: "100%", height: "100%", objectFit: "cover", transformOrigin: "70% 50%" });
      im.onerror = () => im.remove(); root.appendChild(im); if (S._imgs) S._imgs.push(im);
      A.el("div", "", root, { position: "absolute", inset: "0", background: "linear-gradient(90deg,rgba(5,8,14,.94) 0%,rgba(5,8,14,.82) 50%,rgba(5,8,14,.25) 100%)" });
    }
    const box = A.el("div", "", root, { position: "absolute", left: "128px", right: "560px", top: "50%", transform: "translateY(-50%)" });
    if (s.eyebrow) { const e = A.el("div", "t-eyebrow", box, { font: "800 26px/1 Inter,sans-serif", letterSpacing: ".22em", color: accent, marginBottom: "22px" }); e.textContent = String(s.eyebrow).toUpperCase(); }
    let title = null;
    if (s.title) { title = A.el("div", "t-hero", box, { font: "900 70px/1.08 Montserrat,Vazirmatn,sans-serif", color: "#F8FAFC", marginBottom: "44px" }); title.innerHTML = S.rich(s.title); }
    const items = (Array.isArray(s.items) ? s.items : S.T.list(s.items || "")).map((x) => {
      if (typeof x === "string") { const [text, at] = x.split("|"); return { text: text.trim(), at: at && at.trim() }; }
      return x || {};
    });
    const n = Math.max(1, items.length);
    const rows = items.map((it, i) => {
      const r = A.el("div", "", box, { display: "flex", alignItems: "center", gap: "34px", margin: "0 0 34px" });
      const tone = it.tone || "yes";
      const col = tone === "no" ? "#E0242F" : (tone === "todo" ? accent : "#22C55E");
      const b = A.el("div", "", r, { flex: "0 0 74px", height: "74px", borderRadius: "16px", border: "5px solid rgba(248,250,252,.7)", boxSizing: "border-box", position: "relative" });
      const mark = A.el("div", "", b, { position: "absolute", inset: "-5px", borderRadius: "16px", background: col, color: "#06210f", font: "900 52px/74px Inter,sans-serif", textAlign: "center", opacity: 0 });
      mark.textContent = tone === "no" ? "✗" : (tone === "todo" ? "→" : "✓");
      if (tone === "no") mark.style.color = "#fff";
      const tx = A.el("div", "t-h1", r, { font: "800 52px/1.15 Inter,Montserrat,sans-serif", color: "#F8FAFC" }); tx.innerHTML = S.rich(it.text || "");
      const at = it.at ? (clock.t(String(it.at), null)) : null;
      return { r, mark, tx, at: at != null ? at : 0.5 + (Math.max(1, clock.end - 1.5) * i) / n };
    });
    for (let i = 1; i < rows.length; i += 1) rows[i].at = Math.max(rows[i].at, rows[i - 1].at + 0.6);
    let q = null;
    if (s.question) { q = A.el("div", "t-h1", root, { position: "absolute", left: "128px", right: "128px", bottom: "96px", font: "900 54px/1.12 Montserrat,Vazirmatn,sans-serif", color: accent, textShadow: "0 4px 26px rgba(0,0,0,.8)" }); q.innerHTML = S.rich(s.question); }
    const tQ = q ? (clock.t(String(s.question_at || String(s.question).replace(/[*"“”]/g, "").split(/\s+/)[0]), clock.end - 1.2) ?? clock.end - 1.2) : 99;
    S.onSeek((t) => {
      if (im) im.style.transform = `scale(${(1.04 + 0.05 * smooth(t / Math.max(3, clock.end))).toFixed(4)})`;
      if (title) { const a = smooth((t - 0.1) / 0.45); title.style.opacity = a.toFixed(3); title.style.transform = `translateY(${((1 - a) * 20).toFixed(1)}px)`; }
      const lastOn = rows.reduce((k, r, i) => (t >= r.at - 0.3 ? i : k), -1);
      rows.forEach((r, i) => {
        const a = smooth((t - r.at + 0.35) / 0.45);
        r.r.style.opacity = (a * (i < lastOn ? 0.62 : 1)).toFixed(3);
        r.r.style.transform = `translateX(${((1 - a) * -60).toFixed(1)}px)`;
        const m = back((t - r.at) / 0.3);
        r.mark.style.opacity = Math.min(1, Math.max(0, m) * 2).toFixed(3);
        r.mark.style.transform = `scale(${(1.6 - 0.6 * Math.max(0, m)).toFixed(3)})`;
      });
      if (q) { const a = smooth((t - tQ + 0.1) / 0.5); q.style.opacity = a.toFixed(3); q.style.transform = `translateY(${((1 - a) * 24).toFixed(1)}px)`; }
    });
    if (S.fx && S.fx.cue) { rows.forEach((r) => S.fx.cue(r.at, "click-mech", "tick")); if (q) S.fx.cue(tQ - 0.3, "riser-cinematic", "question"); }
    S.tl.to({}, { duration: Math.max(3, clock.end + 0.5) }, 0);
  };
  Stage.template({ name: "checklist_reveal", build });
})();
