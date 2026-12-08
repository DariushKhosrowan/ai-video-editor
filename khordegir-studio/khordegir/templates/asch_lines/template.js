/* asch_lines — the Asch line test as something the viewer experiences, one continuous set across beats:
   mode "test"     : the line cards; the viewer is asked to pick, a 3-2-1 beat, then the right line lights up
   mode "baseline" : cards shrink to a corner; "<1%" wrong when alone
   mode "group"    : a row of seated people answer one by one — all the same wrong letter — the real
                     participant (gold) hesitates
   mode "answers"  : answer tiles fill red to the share of WRONG ANSWERS (optionally beside a crossed-out
                     "people" reading, to show what the number does NOT mean)
   mode "people"   : participants as figures: share that never went along vs. went along at least once
   mode "bars"     : errors by size of the wrong majority, bars added on the narration (`show` = bars at t=0)
   All numbers come from the slide fields; times come from `say`. */
Stage.template({
  name: "asch_lines",
  build(s, A) {
    const S = Stage;
    const accent = A.color("accent"), danger = A.color("danger"), muted = A.th.colors.muted, text = "#F8FAFC";
    const clock = S.sayClock ? S.sayClock(s) : { t: (n, f) => f };
    const smooth = (u) => { u = Math.max(0, Math.min(1, u)); return u * u * (3 - 2 * u); };
    const back = (u) => { u = Math.max(0, Math.min(1, u)); const c1 = 1.6, c3 = c1 + 1; return 1 + c3 * Math.pow(u - 1, 3) + c1 * Math.pow(u - 1, 2); };
    const mode = String(s.mode || "test");
    const root = A.el("div", "al-root fullbleed", A.root, { position: "absolute", inset: "0", direction: "ltr", fontFamily: "Inter,Vazirmatn,sans-serif" });
    root.setAttribute("data-cine-keep", "1");
    const hooks = [];
    const at = (w, f) => { const v = clock.t(w, f); return v == null ? f : v; };

    const head = A.el("div", "t-hero al-title", root, { position: "absolute", left: "120px", right: "120px", top: "70px", font: "900 62px/1.12 Montserrat,Vazirmatn,sans-serif", color: text });
    head.innerHTML = S.rich(s.title || "");
    if (s.eyebrow) { const e = A.el("div", "t-eyebrow", root, { position: "absolute", left: "122px", top: "34px", font: "800 24px Inter,sans-serif", letterSpacing: ".2em", color: accent }); e.textContent = s.eyebrow; }
    hooks.push((t) => { head.style.opacity = smooth((t - 0.15) / 0.5).toFixed(3); head.style.transform = `translateY(${((1 - smooth((t - 0.15) / 0.5)) * 20).toFixed(1)}px)`; });

    // the stimulus cards (standard X + comparison A/B/C); C matches
    const mkCards = (x, y, k) => {
      const wrap = A.el("div", "al-cards", root, { position: "absolute", left: x + "px", top: y + "px", width: (1280 * k) + "px", height: (560 * k) + "px", transformOrigin: "0 0" });
      const card = (cx, w) => A.el("div", "", wrap, { position: "absolute", left: (cx * k) + "px", top: "0", width: (w * k) + "px", height: (560 * k) + "px", background: "#F1EEE6", borderRadius: (10 * k) + "px", boxShadow: "0 30px 90px rgba(0,0,0,.55)" });
      const c1 = card(0, 380), c2 = card(470, 810);
      const line = (parent, lx, h, lab) => {
        const l = A.el("div", "", parent, { position: "absolute", left: (lx * k) + "px", bottom: (90 * k) + "px", width: (16 * k) + "px", height: (h * k) + "px", background: "#111827", borderRadius: (3 * k) + "px", transformOrigin: "50% 100%" });
        const t = A.el("div", "", parent, { position: "absolute", left: ((lx - 30) * k) + "px", width: (76 * k) + "px", bottom: (24 * k) + "px", textAlign: "center", font: `800 ${44 * k}px Montserrat,sans-serif`, color: "#111827" }); t.textContent = lab;
        return { l, t };
      };
      const X = line(c1, 182, 300, "X");
      const opts = [line(c2, 170, 230, "A"), line(c2, 395, 390, "B"), line(c2, 620, 300, "C")];
      return { wrap, X, opts, c1, c2 };
    };

    if (mode === "test" || mode === "baseline" || mode === "group") {
      const small = mode !== "test";
      const G0 = mode === "test" && Number(s.guess_hold) > 0;
      const C = mkCards(small ? 120 : (G0 ? 170 : 320), small ? 190 : (G0 ? 250 : 260), small ? 0.42 : (G0 ? 0.92 : 1));
      const tIn = 0.2;
      hooks.push((t) => {
        const p = small ? 1 : smooth((t - tIn) / 0.6);
        C.wrap.style.opacity = p.toFixed(3);
        [C.X, ...C.opts].forEach((o, i) => { o.l.style.transform = `scaleY(${(small ? 1 : smooth((t - tIn - 0.25 - i * 0.12) / 0.5)).toFixed(3)})`; });
      });
      if (mode === "test") {
        const q = A.el("div", "", root, { position: "absolute", left: "0", right: "0", bottom: "110px", textAlign: "center", font: "800 46px Inter,sans-serif", color: text });
        q.innerHTML = S.rich(s.question || "Which line matches *X*?");
        const G = Number(s.guess_hold) || 0; // live-feel "pause and guess": a real n-second countdown before the reveal
        const step = G ? G / 3 : 0.6;
        const cd = A.el("div", "", root, { position: "absolute", right: G ? "130px" : "150px", top: G ? "330px" : "300px", width: G ? "300px" : "auto", height: G ? "300px" : "auto", font: "900 160px/300px Montserrat,sans-serif", textAlign: "center", color: accent, opacity: 0 });
        let ring = null, gp = null;
        if (G) {
          cd.innerHTML = '<svg width="300" height="300" style="position:absolute;left:0;top:0;transform:rotate(-90deg)"><circle cx="150" cy="150" r="128" fill="rgba(5,7,11,.55)" stroke="rgba(248,250,252,.18)" stroke-width="14"/><circle class="al-ring" cx="150" cy="150" r="128" fill="none" stroke="' + accent + '" stroke-width="14" stroke-linecap="round" stroke-dasharray="804.2" stroke-dashoffset="0"/></svg><span class="al-n" style="position:relative"></span>';
          ring = cd.querySelector(".al-ring");
          gp = A.el("div", "", root, { position: "absolute", left: "170px", right: "120px", top: "130px", textAlign: "left", font: "900 52px/1.1 Montserrat,Inter,sans-serif", color: "#fff", opacity: 0, textShadow: "0 6px 30px rgba(0,0,0,.7)" });
          gp.innerHTML = S.rich(s.guess_prompt || "Pause & guess — *A, B or C?*");
          const chip = A.el("span", "", gp, { display: "inline-block", marginLeft: "26px", verticalAlign: "middle", font: "800 30px/1 Inter,sans-serif", color: "#0B1220", background: "#F8FAFC", padding: "12px 22px", borderRadius: "999px" });
          chip.textContent = s.guess_cta || "Comment your answer";
        }
        const tQ = at(s.question_word || "matched", 0.8), tAns = Math.max(tQ + 2.0 + G, Number(s.reveal_at) || 0);
        const span = G || 1.8;
        hooks.push((t) => {
          q.style.opacity = smooth((t - tQ) / 0.4).toFixed(3);
          const left = tAns - t; const n = Math.ceil(left / step);
          const on = left > 0 && left < span;
          cd.style.opacity = on ? smooth((span - left) / 0.25).toFixed(3) : "0";
          const num = String(Math.max(1, Math.min(3, n)));
          if (G) { cd.querySelector(".al-n").textContent = num; ring.setAttribute("stroke-dashoffset", (804.2 * (1 - Math.max(0, left) / G)).toFixed(1)); const pq = smooth((span - left) / 0.4) * (left > -0.2 ? 1 : 0); gp.style.opacity = pq.toFixed(3); gp.style.transform = `translateY(${((1 - pq) * -20).toFixed(1)}px)`; }
          else cd.textContent = num;
          const ph = (left / step) % 1; cd.style.transform = `scale(${(1 + (G ? 0.08 : 0.3) * Math.pow(ph, 3)).toFixed(3)})`;
          const r = smooth((t - tAns) / 0.35);
          C.opts[2].l.style.background = r > 0.5 ? accent : "#111827"; C.opts[2].t.style.color = r > 0.5 ? "#B45309" : "#111827";
          C.X.l.style.background = r > 0.5 ? accent : "#111827";
        });
        if (S.fx && S.fx.cue) { S.fx.cue(tAns - 3 * step, "countdown-beep", "3"); S.fx.cue(tAns - 2 * step, "countdown-beep", "2"); S.fx.cue(tAns - step, "countdown-beep", "1"); S.fx.cue(tAns, "ding", "C"); }
      } else {
        C.opts[2].l.style.background = accent; C.X.l.style.background = accent;
      }
      if (mode === "baseline") {
        const num = A.el("div", "t-number", root, { position: "absolute", left: "760px", top: "250px", font: "900 300px/1 Montserrat,sans-serif", color: text });
        const lab = A.el("div", "t-h1", root, { position: "absolute", left: "770px", right: "120px", top: "580px", font: "700 46px/1.25 Inter,sans-serif", color: text });
        lab.innerHTML = S.rich(s.label || "");
        const v = Number(s.value) || 1, tN = at(s.value_word || String(v), 1.2);
        hooks.push((t) => { const p = smooth((t - tN + 0.2) / 0.7); num.textContent = (s.prefix || "") + S.fmt(v * p, 0) + (s.suffix || ""); num.style.opacity = Math.min(1, p * 3).toFixed(3); lab.style.opacity = smooth((t - tN - 0.4) / 0.5).toFixed(3); });
      }
      if (mode === "group") {
        const n = Number(s.people) || 7, real = Math.min(n - 1, Number(s.real_index ?? n - 2));
        const wrong = s.answer || "A";
        const row = A.el("div", "", root, { position: "absolute", left: "140px", right: "140px", bottom: "150px", height: "330px", display: "flex", justifyContent: "space-between", alignItems: "flex-end" });
        const tStart = at(s.answers_word || "everyone", 1.2), step = Number(s.step) || 0.32;
        for (let i = 0; i < n; i += 1) {
          const isReal = i === real;
          const f = A.el("div", "", row, { width: "150px", height: "300px", position: "relative", color: isReal ? accent : "rgba(226,232,240,.85)" });
          A.el("div", "", f, { position: "absolute", left: "45px", top: "80px", width: "60px", height: "60px", borderRadius: "50%", background: "currentColor" });
          A.el("div", "", f, { position: "absolute", left: "15px", top: "150px", width: "120px", height: "150px", borderRadius: "60px 60px 12px 12px", background: "currentColor" });
          const chip = A.el("div", "", f, { position: "absolute", left: "35px", top: "0", width: "80px", height: "64px", borderRadius: "16px", background: isReal ? "rgba(245,183,0,.15)" : "#1E293B", border: `3px solid ${isReal ? accent : danger}`, color: isReal ? accent : "#FCA5A5", font: "900 40px/58px Montserrat,sans-serif", textAlign: "center", opacity: 0 });
          chip.textContent = isReal ? "…?" : wrong;
          const ti = isReal ? tStart + step * n + 0.4 : tStart + step * (i > real ? i - 1 : i);
          hooks.push((t) => { const q = back((t - ti) / 0.35); chip.style.opacity = Math.min(1, Math.max(0, q) * 2).toFixed(3); chip.style.transform = `scale(${Math.max(0, q).toFixed(3)})`; if (isReal) f.style.transform = `translateY(${(Math.sin(t * 2) * 3).toFixed(1)}px)`; });
          if (S.fx && S.fx.cue && !isReal) S.fx.cue(ti, "click-mech", "answer " + wrong);
        }
        const lbl = A.el("div", "", root, { position: "absolute", left: "140px", bottom: "92px", font: "700 26px Inter,sans-serif", color: muted }); lbl.textContent = s.caption || "";
      }
    }

    if (mode === "answers") {
      const pct = Number(s.value) || 0;
      const grid = A.el("div", "", root, { position: "absolute", left: "140px", top: "250px", width: "720px", height: "720px", display: "grid", gridTemplateColumns: "repeat(10,1fr)", gap: "10px" });
      const tiles = []; for (let i = 0; i < 100; i += 1) tiles.push(A.el("div", "", grid, { borderRadius: "8px", background: "rgba(148,163,184,.22)" }));
      const nRed = Math.round(pct);
      const num = A.el("div", "t-number", root, { position: "absolute", left: "940px", top: "250px", font: "900 220px/1 Montserrat,sans-serif", color: danger });
      const lab = A.el("div", "t-h1", root, { position: "absolute", left: "950px", right: "120px", top: "490px", font: "800 50px/1.2 Inter,sans-serif", color: text }); lab.innerHTML = S.rich(s.label || "of the test *answers* were wrong");
      const tN = s.filled ? -10 : at(s.value_word || String(pct), 0.8);
      let notPeople = null;
      if (s.not_label) {
        notPeople = A.el("div", "", root, { position: "absolute", left: "950px", right: "120px", top: "690px", display: "flex", alignItems: "center", gap: "22px", opacity: 0 });
        const figs = A.el("div", "", notPeople, { display: "flex", gap: "10px", position: "relative" });
        for (let i = 0; i < 5; i += 1) { const f = A.el("div", "", figs, { width: "44px", height: "92px", position: "relative", color: "rgba(226,232,240,.6)" }); A.el("div", "", f, { position: "absolute", left: "11px", top: "0", width: "22px", height: "22px", borderRadius: "50%", background: "currentColor" }); A.el("div", "", f, { position: "absolute", left: "0", top: "28px", width: "44px", height: "64px", borderRadius: "22px 22px 6px 6px", background: "currentColor" }); }
        const strike = A.el("div", "", figs, { position: "absolute", left: "-10px", right: "-10px", top: "44px", height: "8px", background: danger, transform: "rotate(-14deg)", transformOrigin: "0 50%" });
        const nl = A.el("div", "", notPeople, { font: "800 38px/1.2 Inter,sans-serif", color: "#FCA5A5" }); nl.innerHTML = S.rich(s.not_label);
        const tNot = at(s.not_word || "people", tN + 1.5);
        hooks.push((t) => { notPeople.style.opacity = smooth((t - tNot + 0.3) / 0.5).toFixed(3); strike.style.transform = `rotate(-14deg) scaleX(${smooth((t - tNot) / 0.4).toFixed(3)})`; });
      }
      hooks.push((t) => {
        const p = smooth((t - tN + 0.3) / 1.1);
        tiles.forEach((tl, i) => { tl.style.background = i < nRed * p ? danger : "rgba(148,163,184,.22)"; });
        num.textContent = S.fmt(pct * p, 1) + "%"; num.style.opacity = Math.min(1, p * 3).toFixed(3);
        lab.style.opacity = smooth((t - tN) / 0.5).toFixed(3);
      });
    }

    if (mode === "people") {
      const groups = (s.groups || []).slice(0, 2);
      const total = Number(s.figures) || 8;
      const row = A.el("div", "", root, { position: "absolute", left: "140px", right: "140px", top: "300px", height: "360px", display: "flex", justifyContent: "center", gap: "28px", alignItems: "flex-end" });
      const figs = [];
      for (let i = 0; i < total; i += 1) { const f = A.el("div", "", row, { width: "120px", height: "300px", position: "relative", color: "rgba(226,232,240,.4)" }); A.el("div", "", f, { position: "absolute", left: "34px", top: "0", width: "52px", height: "52px", borderRadius: "50%", background: "currentColor" }); A.el("div", "", f, { position: "absolute", left: "8px", top: "64px", width: "104px", height: "236px", borderRadius: "52px 52px 12px 12px", background: "currentColor" }); figs.push(f); }
      let cursor = 0;
      const labs = groups.map((g, gi) => {
        const n = Math.round(total * (Number(g.share) || 0)); const from = cursor; cursor += n;
        const col = A.color(g.color || (gi ? "danger" : "accent"));
        const lab = A.el("div", "", root, { position: "absolute", top: "700px", width: "760px", left: gi ? "1020px" : "140px", textAlign: gi ? "right" : "left" });
        const big = A.el("div", "", lab, { font: "900 92px/1 Montserrat,sans-serif", color: col }); big.textContent = g.value || "";
        const tx = A.el("div", "", lab, { font: "700 40px/1.25 Inter,sans-serif", color: text, marginTop: "8px" }); tx.innerHTML = S.rich(g.label || "");
        return { lab, from, n, col, at: at(g.word || "", 0.8 + gi * 1.6) };
      });
      hooks.push((t) => {
        figs.forEach((f, i) => { const g = labs.find((l) => i >= l.from && i < l.from + l.n); const on = g && t >= g.at + (i - g.from) * 0.08; f.style.color = on ? g.col : "rgba(226,232,240,.25)"; f.style.transform = on ? `translateY(${(-8 * Math.exp(-(t - g.at - (i - g.from) * 0.08) * 6)).toFixed(1)}px)` : ""; });
        labs.forEach((l) => { const q = smooth((t - l.at) / 0.5); l.lab.style.opacity = q.toFixed(3); l.lab.style.transform = `translateY(${((1 - q) * 24).toFixed(1)}px)`; });
      });
    }

    if (mode === "bars") {
      const items = (s.bars || []).slice(0, 4);
      const max = Number(s.max) || 40;
      const show = Math.max(0, Number(s.show) || 0);
      const chart = A.el("div", "", root, { position: "absolute", left: "140px", right: "140px", top: "260px", height: "620px" });
      const plateau = s.plateau_label ? A.el("div", "", root, { position: "absolute", right: "140px", top: "186px", font: "900 46px Inter,sans-serif", color: "#FFD600", letterSpacing: "-0.01em", textShadow: "0 4px 24px rgba(0,0,0,.6)" }) : null;
      if (plateau) { plateau.textContent = s.plateau_label; const tp = s.plateau_at ? at(s.plateau_at, 0.4) : -1; hooks.push((t) => { const q = tp < 0 ? 1 : smooth((t - tp) / 0.45); plateau.style.opacity = q.toFixed(3); plateau.style.transform = `translateY(${((1 - q) * 18).toFixed(1)}px)`; }); }
      items.forEach((b, i) => {
        const y = i * 200;
        const lab = A.el("div", "", chart, { position: "absolute", left: "0", top: (y + 40) + "px", width: "340px", font: "800 40px/1.1 Inter,sans-serif", color: text });
        const icons = A.el("div", "", lab, { display: "flex", gap: "8px", marginBottom: "10px" });
        for (let k = 0; k < (Number(b.opponents) || i + 1); k += 1) { const f = A.el("div", "", icons, { width: "26px", height: "48px", position: "relative", color: danger }); A.el("div", "", f, { position: "absolute", left: "6px", top: "0", width: "14px", height: "14px", borderRadius: "50%", background: "currentColor" }); A.el("div", "", f, { position: "absolute", left: "0", top: "17px", width: "26px", height: "31px", borderRadius: "13px 13px 4px 4px", background: "currentColor" }); }
        const lt = A.el("div", "", lab, {}); lt.textContent = b.label || "";
        const trackW = 1640 - 340 - 260;
        const bar = A.el("div", "", chart, { position: "absolute", left: "360px", top: (y + 70) + "px", height: "84px", width: (trackW * (Number(b.value) || 0) / max) + "px", borderRadius: "12px", background: b.highlight ? danger : "rgba(239,68,68,.55)", transformOrigin: "0 50%" });
        const val = A.el("div", "t-number", chart, { position: "absolute", left: (360 + trackW * (Number(b.value) || 0) / max + 24) + "px", top: (y + 62) + "px", font: "900 84px/1 Montserrat,sans-serif", color: b.highlight ? "#FCA5A5" : text });
        const limit = s.limit != null ? Number(s.limit) : 99;
        const tb = i < show ? -1 : (i >= limit ? 9999 : at(b.word || String(b.value), 0.6 + i));
        hooks.push((t) => { const p = tb < 0 ? 1 : smooth((t - tb + 0.15) / 0.8); bar.style.transform = `scaleX(${p.toFixed(4)})`; val.textContent = S.fmt((Number(b.value) || 0) * p, Number(s.decimals ?? 1)) + (s.suffix || "%"); const q = tb < 0 ? 1 : smooth((t - tb + 0.3) / 0.4); val.style.opacity = q.toFixed(3); lab.style.opacity = q.toFixed(3); });
        if (S.fx && S.fx.cue && tb >= 0 && tb < 999) S.fx.cue(tb + 0.65, i === items.length - 1 ? "boom" : "pop", "bar " + (b.label || ""));
      });
    }
    S.onSeek((t) => hooks.forEach((h) => h(t)));
    S.tl.to({}, { duration: 2.0 }, 0);
  },
});
