/* group_chat — a real-feeling messaging interface that fills the frame (the "phone screen becomes the scene"):
   messages arrive on the narration (typing indicator first, then the bubble pushes the thread up),
   reactions pop, "seen by" ticks land, and silence is shown as silence. `prior: N` opens with the first N
   messages already on screen so a thread can continue across beats as one shot. */
Stage.template({
  name: "group_chat",
  build(s, A) {
    const S = Stage;
    const accent = A.color("accent"), muted = A.th.colors.muted;
    const clock = S.sayClock ? S.sayClock(s) : { t: (n, f) => f, end: 5 };
    const smooth = (u) => { u = Math.max(0, Math.min(1, u)); return u * u * (3 - 2 * u); };
    const back = (u) => { u = Math.max(0, Math.min(1, u)); const c1 = 1.5, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); };
    const hasSide = Boolean(s.caption);
    const root = A.el("div", "gc-root fullbleed", A.root, { position: "absolute", inset: "0", direction: "ltr", fontFamily: "Inter,Vazirmatn,sans-serif" });
    root.setAttribute("data-cine-keep", "1");

    // the phone-sized thread, scaled up to fill the frame height (no device bezel — the UI IS the shot)
    const colW = hasSide ? 820 : 900;
    const colX = hasSide ? (s.side === "right" ? 140 : A.W - colW - 150) : (A.W - colW) / 2;
    const ui = A.el("div", "gc-ui", root, { position: "absolute", left: colX + "px", top: "-20px", width: colW + "px", height: "1120px",
      background: "linear-gradient(180deg,#0E1420 0%,#0A0F18 100%)", borderLeft: "1px solid rgba(255,255,255,.06)", borderRight: "1px solid rgba(255,255,255,.06)",
      boxShadow: "0 0 160px rgba(0,0,0,.65)", overflow: "hidden" });
    const head = A.el("div", "gc-head", ui, { position: "absolute", left: "0", right: "0", top: "20px", height: "118px", display: "flex", alignItems: "center", gap: "20px",
      padding: "0 34px", background: "rgba(20,27,40,.96)", borderBottom: "1px solid rgba(255,255,255,.07)", zIndex: 3 });
    const av = A.el("div", "", head, { width: "66px", height: "66px", borderRadius: "50%", background: `linear-gradient(135deg,${accent},#F97316)`, display: "flex", alignItems: "center", justifyContent: "center", font: "800 28px Inter,sans-serif", color: "#111" });
    av.textContent = String(s.avatar || (s.title || "G").trim()[0] || "G").toUpperCase();
    const hb = A.el("div", "", head, {});
    const ht = A.el("div", "", hb, { font: "700 34px/1.1 Inter,Vazirmatn,sans-serif", color: "#F8FAFC" }); ht.textContent = s.title || "Group chat";
    const hs = A.el("div", "", hb, { font: "500 24px/1.3 Inter,Vazirmatn,sans-serif", color: muted, marginTop: "4px" }); hs.textContent = s.members || "";
    if (s.tag) {
      const tg = A.el("div", "", head, { marginLeft: "auto", font: "700 18px Inter,sans-serif", letterSpacing: ".14em", color: muted, border: "1px solid rgba(148,163,184,.4)", borderRadius: "8px", padding: "6px 10px" });
      tg.textContent = s.tag;
    }
    const thread = A.el("div", "gc-thread", ui, { position: "absolute", left: "0", right: "0", top: "140px", bottom: "40px", display: "flex", flexDirection: "column", justifyContent: "flex-end", padding: "0 30px 40px", gap: "0px" });

    const raw = Array.isArray(s.messages) ? s.messages : S.T.list(s.messages);
    const msgs = raw.map((m) => {
      if (m && typeof m === "object") return m;
      const str = String(m); const k = str.indexOf(":");
      return k > 0 ? { from: str.slice(0, k).trim(), text: str.slice(k + 1).trim() } : { from: "", text: str };
    });
    const prior = Math.max(0, Number(s.prior) || 0);
    let seq = 0.55;
    const items = msgs.map((m, i) => {
      const me = m.me === true || /^(me|you)$/i.test(String(m.from || ""));
      const wrap = A.el("div", "gc-item", thread, { display: "flex", flexDirection: "column", alignItems: me ? "flex-end" : "flex-start", overflow: "visible", flex: "0 0 auto" });
      if (!me && m.from) { const nm = A.el("div", "", wrap, { font: "600 21px Inter,sans-serif", color: m.color || "#7DD3FC", margin: "16px 0 6px 18px" }); nm.textContent = m.from; }
      const b = A.el("div", "gc-bubble", wrap, { maxWidth: "78%", padding: "18px 24px", borderRadius: me ? "28px 28px 8px 28px" : "28px 28px 28px 8px",
        background: me ? (m.tone === "danger" ? "#7F1D1D" : "#1D4ED8") : "#1E293B", color: "#F8FAFC", font: "500 34px/1.32 Inter,Vazirmatn,sans-serif", marginTop: me ? "16px" : "0", position: "relative", transformOrigin: me ? "100% 100%" : "0 100%" });
      b.innerHTML = S.rich(m.text || "");
      if (m.strike) {
        // a rejected draft: red bubble, struck through, with a small verdict tag
        b.style.background = "rgba(127,29,29,.85)"; b.style.textDecoration = "line-through"; b.style.textDecorationColor = "#FCA5A5"; b.style.textDecorationThickness = "4px";
        if (m.verdict) { const v = A.el("div", "", wrap, { font: "800 20px Inter,sans-serif", letterSpacing: ".14em", color: "#FCA5A5", marginTop: "8px" }); v.textContent = m.verdict; }
      } else if (m.verdict) { const v = A.el("div", "", wrap, { font: "800 20px Inter,sans-serif", letterSpacing: ".14em", color: "#86EFAC", marginTop: "8px" }); v.textContent = m.verdict; }
      let react = null;
      if (m.react) { react = A.el("div", "", b, { position: "absolute", right: me ? "auto" : "-16px", left: me ? "-16px" : "auto", bottom: "-20px", font: "28px/1 sans-serif", background: "#0F172A", borderRadius: "20px", padding: "4px 8px", border: "1px solid rgba(255,255,255,.12)" }); react.textContent = m.react; }
      let seen = null;
      if (m.seen) { seen = A.el("div", "", wrap, { font: "500 20px Inter,sans-serif", color: muted, marginTop: "8px", marginRight: "6px" }); seen.textContent = m.seen; }
      const typing = me ? null : A.el("div", "gc-typing", thread, { alignSelf: "flex-start", display: "flex", gap: "9px", padding: "20px 24px", borderRadius: "28px 28px 28px 8px", background: "#1E293B", marginTop: "14px", flex: "0 0 auto" });
      const dots = [];
      if (typing) { thread.insertBefore(typing, wrap); for (let d = 0; d < 3; d += 1) dots.push(A.el("i", "", typing, { width: "13px", height: "13px", borderRadius: "50%", background: "#94A3B8", display: "block" })); }
      let at;
      if (i < prior) at = -10;
      else if (m.at != null && typeof m.at === "number") at = m.at;
      else if (m.at) at = clock.t(m.at, null, 0);
      if (at == null) at = seq;
      seq = Math.max(seq, at) + (m.gap || 1.05);
      return { wrap, b, react, seen, typing, dots, at, me, typeFor: me ? 0 : (m.typing ?? 0.75), h: 0, th: 0 };
    });
    // measure natural heights once, then collapse/expand them on the clock (thread pushes up like a real app)
    items.forEach((it) => { it.h = it.wrap.offsetHeight + 14; if (it.typing) it.th = it.typing.offsetHeight + 14; });
    items.forEach((it) => { it.wrap.style.marginTop = "0"; });

    // optional silence marker ("…no one types")
    let silence = null;
    if (s.silence) {
      silence = A.el("div", "gc-silence", thread, { alignSelf: "center", font: "600 22px Inter,sans-serif", letterSpacing: ".18em", color: muted, margin: "24px 0 4px", opacity: 0 });
      silence.textContent = s.silence;
    }
    const silenceAt = s.silence_at ? (typeof s.silence_at === "number" ? s.silence_at : clock.t(s.silence_at, seq)) : seq;

    // big kinetic caption beside the thread
    let cap = null, capWords = [];
    if (hasSide) {
      cap = A.el("div", "t-hero gc-cap", root, { position: "absolute", left: (s.side === "right" ? colX + colW + 90 : 150) + "px", width: (A.W - colW - 380) + "px", top: "50%",
        transform: "translateY(-50%)", font: "900 74px/1.12 Montserrat,Vazirmatn,sans-serif", color: "#F8FAFC", textShadow: "0 4px 30px rgba(0,0,0,.6)" });
      cap.innerHTML = S.rich(s.caption);
      const walker = document.createTreeWalker(cap, NodeFilter.SHOW_TEXT, null); const tns = [];
      while (walker.nextNode()) tns.push(walker.currentNode);
      tns.forEach((tn) => { const fr = document.createDocumentFragment(); tn.nodeValue.split(/(\s+)/).forEach((p) => { if (!p) return; if (/^\s+$/.test(p)) { fr.appendChild(document.createTextNode(p)); return; } const sp = document.createElement("span"); sp.style.display = "inline-block"; sp.textContent = p; fr.appendChild(sp); capWords.push(sp); }); tn.parentNode.replaceChild(fr, tn); });
    }
    const capAt = s.caption_at ? (typeof s.caption_at === "number" ? s.caption_at : clock.t(s.caption_at, 0.6)) : 0.6;

    S.onSeek((t) => {
      items.forEach((it, i) => {
        const tStart = it.at - it.typeFor;
        // typing indicator
        if (it.typing) {
          const tp = it.at < 0 ? 0 : (t >= tStart && t < it.at ? 1 : 0);
          const grow = it.at < 0 ? 0 : smooth((t - tStart) / 0.2) * (t < it.at ? 1 : 0);
          it.typing.style.display = tp || grow ? "flex" : "none";
          it.typing.style.opacity = grow.toFixed(2);
          it.dots.forEach((d, k) => { d.style.transform = `translateY(${(-6 * Math.max(0, Math.sin((t * 7) - k * 0.9))).toFixed(1)}px)`; });
        }
        const p = it.at < 0 ? 1 : smooth((t - it.at) / 0.28);
        it.wrap.style.height = p >= 1 ? "auto" : (it.h * p).toFixed(1) + "px";
        it.wrap.style.overflow = p >= 1 ? "visible" : "hidden";
        const bp = it.at < 0 ? 1 : back((t - it.at) / 0.38);
        it.b.style.transform = `scale(${(0.6 + 0.4 * bp).toFixed(3)})`;
        it.b.style.opacity = Math.min(1, p * 2).toFixed(3);
        if (it.react) { const rp = it.at < 0 ? 1 : back((t - it.at - 0.7) / 0.3); it.react.style.transform = `scale(${Math.max(0, rp).toFixed(3)})`; }
        if (it.seen) it.seen.style.opacity = (it.at < 0 ? 1 : smooth((t - it.at - 1.0) / 0.4)).toFixed(3);
      });
      if (silence) silence.style.opacity = smooth((t - silenceAt) / 0.6).toFixed(3);
      capWords.forEach((w, i) => { const q = smooth((t - capAt - i * 0.16) / 0.42); w.style.opacity = q.toFixed(3); w.style.transform = `translateY(${((1 - q) * 26).toFixed(1)}px)`; w.style.filter = q < 1 ? `blur(${((1 - q) * 8).toFixed(1)}px)` : "none"; });
    });
    if (S.fx && S.fx.cue) items.forEach((it) => { if (it.at >= 0) { if (it.typing) S.fx.cue(Math.max(0, it.at - it.typeFor), "typewriter-key", "typing…"); S.fx.cue(it.at, it.me ? "bubble" : "pop", "message"); } });
    S.tl.to({}, { duration: Math.max(1.5, seq) }, 0);
  },
});
