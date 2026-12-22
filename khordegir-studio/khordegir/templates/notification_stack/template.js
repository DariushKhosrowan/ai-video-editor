/* notification_stack — a phone lock screen fills with notifications, one per narration word (viral-more).
   Each banner drops in from the top with a spring and pushes the older ones down (they shrink into a stack after
   four); the phone buzzes on each arrival. Beside the phone: a title and a counter that climbs to `count`.
   Fields: items* [{app, icon, title, text, time, color, at}], title, count, count_label, clock, date, image
   (wallpaper), side (phone on start|end, default end). Pure function of t; RTL-first. */
Stage.template({
  name: "notification_stack",
  build(s, A) {
    const S = Stage, VK = S.VK;
    if (!VK || !VK.more) throw new Error("notification_stack needs stage/viral-kit.js (viral-more)");
    const E = VK.EASE;
    const items = VK.items(s.items).slice(0, 7);
    const X = VK.ctx(s, A, { texts: items.map((i) => (i.title || "") + " " + (i.text || "")).concat([s.title]), name: "notification_stack" });
    const plate = VK.backdrop(X, null, { glow: true });
    const PW = 500, PH = 990;
    const onStart = s.side === "start";
    const px = (onStart ? !X.fa : X.fa) ? 200 : 1920 - 200 - PW;
    const phone = VK.div(X.root, { position: "absolute", left: px + "px", top: "45px", width: PW + "px", height: PH + "px", borderRadius: "78px", background: "#0B0B0D",
      boxShadow: "0 0 0 3px #3A3A3F, 0 60px 140px rgba(0,0,0,.75)", padding: "16px" });
    const scr = VK.div(phone, { position: "relative", width: "100%", height: "100%", borderRadius: "64px", overflow: "hidden", background: "linear-gradient(160deg,#2B3A67,#16132E 60%,#0B0B14)" });
    if (s.image) { VK.img(scr, X.res(s.image), { filter: "blur(2px) brightness(.62) saturate(1.1)" }); }
    VK.div(scr, { position: "absolute", left: "50%", top: "18px", width: "150px", height: "44px", marginLeft: "-75px", borderRadius: "22px", background: "#000", zIndex: "3" });
    const clk = VK.div(scr, { position: "absolute", left: "0", right: "0", top: "110px", textAlign: "center", color: "#fff", direction: "ltr" });
    const dt = VK.div(clk, { font: `600 30px/1.2 ${X.font}`, opacity: ".9", direction: X.dir });
    dt.textContent = s.date || X.label("Monday, June 3", "دوشنبه، ۱۳ خرداد");
    const big = VK.div(clk, { font: `700 150px/1 ${X.fa ? "Vazirmatn" : "Inter"}, sans-serif`, letterSpacing: "-3px" });
    big.textContent = VK.digits(s.clock || "9:41", X.dir);
    const lane = VK.div(scr, { position: "absolute", left: "18px", right: "18px", top: "350px", bottom: "40px" });
    const cards = items.map((it, i) => {
      const c = VK.div(lane, { position: "absolute", left: "0", right: "0", top: "0", padding: "18px 20px", borderRadius: "30px", background: "rgba(245,245,247,.82)", backdropFilter: "blur(18px)",
        color: "#111", display: "flex", gap: "16px", alignItems: "flex-start", boxShadow: "0 10px 30px rgba(0,0,0,.25)", direction: VK.dirOf({}, it.title, it.text, it.app) });
      const ic = VK.div(c, { width: "62px", height: "62px", borderRadius: "16px", flex: "0 0 auto", background: it.color || ["#34C759", "#0A84FF", "#FF9F0A", "#FF375F", "#5E5CE6", "#30B0C7", "#FFD60A"][i % 7],
        display: "flex", alignItems: "center", justifyContent: "center", font: `800 34px/1 ${X.font}`, color: "#fff" });
      ic.textContent = it.icon || Array.from(VK.plain(it.app || "•"))[0];
      const col = VK.div(c, { flex: "1", minWidth: "0" });
      const top = VK.div(col, { display: "flex", justifyContent: "space-between", gap: "10px", font: `600 22px/1.2 ${X.font}`, color: "rgba(0,0,0,.55)" });
      VK.rich(VK.div(top, {}, "", "span"), it.app || "");
      VK.div(top, { whiteSpace: "nowrap" }, "", "span").textContent = it.time ? (VK.hasFa(it.time) ? it.time : VK.digits(it.time, X.dir)) : X.label("now", "اکنون");
      const ti = VK.div(col, { marginTop: "4px", font: `800 27px/1.3 ${X.font}`, whiteSpace: "nowrap", overflow: "hidden", textOverflow: "ellipsis" }); VK.rich(ti, it.title || "");
      if (it.text) { const tx = VK.div(col, { marginTop: "2px", font: `500 25px/1.35 ${X.font}`, color: "rgba(0,0,0,.78)", display: "-webkit-box", webkitLineClamp: "2", webkitBoxOrient: "vertical", overflow: "hidden" }); VK.rich(tx, it.text); tx.style.webkitLineClamp = "2"; }
      return { c, h: 0 };
    });
    cards.forEach((k) => { k.h = k.c.offsetHeight || 130; });
    // side text
    const side = VK.div(X.root, { position: "absolute", top: "0", bottom: "0", [onStart ? X.end : X.start]: "130px", width: "980px", display: "flex", flexDirection: "column", justifyContent: "center", gap: "28px" });
    let title = null;
    if (s.title) { title = VK.div(side, { font: `900 ${X.fa ? 86 : 82}px/1.2 ${X.display}`, color: "#fff" }, "t-hero"); VK.rich(title, s.title); VK.fit(title, { maxH: 320, min: 52 }); }
    const total = s.count != null && s.count !== "" ? VK.toNum(s.count) : items.length;
    const cbox = VK.div(side, { display: "flex", alignItems: "baseline", gap: "24px" });
    const cnum = VK.div(cbox, { font: `900 170px/1 ${X.display}`, color: X.danger, direction: "ltr", fontVariantNumeric: "tabular-nums", textShadow: `0 20px 70px ${X.danger}66` });
    const clab = VK.div(cbox, { font: `700 ${X.fa ? 44 : 40}px/1.25 ${X.font}`, color: "rgba(248,250,252,.85)" }); VK.rich(clab, s.count_label || X.label("unread", "پیام بی‌جواب"));
    const times = [];
    let last = 0.2;
    items.forEach((it, i) => { const t = X.at(it.at, null); last = Math.max(t != null ? t : last + (i ? 0.75 : 0.25), last + (i ? 0.3 : 0)); times.push(last); X.cue(last, "bell-notify", "notification"); });
    const tLast = times[times.length - 1] || 0.3;
    X.hold(Math.max(X.clock.end + 0.4, tLast + 2));
    X.seek((t) => {
      const up = VK.tw(t, 0, 0.8, "outQuint");
      phone.style.transform = `translate3d(0,${((1 - up) * 120).toFixed(1)}px,0) rotate(${(X.sign * -2 * (1 - up)).toFixed(2)}deg)`;
      phone.style.opacity = E.smooth(t / 0.3).toFixed(3);
      // buzz on each arrival
      let bz = 0;
      times.forEach((ti) => { if (t >= ti && t < ti + 0.25) bz = Math.sin((t - ti) * 120) * 6 * (1 - (t - ti) / 0.25); });
      phone.style.translate = `${bz.toFixed(1)}px 0`;
      // stack: newest on top; position = sum of heights of newer, arrived cards (eased)
      const arrived = times.map((ti) => VK.tw(t, ti, 0.7, "spring"));
      cards.forEach((k, i) => {
        if (t < times[i]) { k.c.style.opacity = "0"; return; }
        let y = 0, newer = 0;
        for (let j = i + 1; j < cards.length; j += 1) { y += (cards[j].h + 14) * VK.clamp(arrived[j], 0, 1.05); if (t >= times[j]) newer += 1; }
        const a = arrived[i];
        const sc = newer >= 4 ? 0.9 : 1;
        k.c.style.opacity = (E.smooth((t - times[i]) / 0.15) * (newer >= 4 ? 0.0 : 1)).toFixed(3);
        k.c.style.transform = `translate3d(0,${(y + (1 - a) * -140).toFixed(1)}px,0) scale(${(sc * (0.9 + 0.1 * Math.min(1, a))).toFixed(4)})`;
      });
      const n = times.filter((ti) => t >= ti).length;
      const v = n ? Math.round(VK.lerp(total / Math.max(1, items.length) * (n - 1), total / Math.max(1, items.length) * n, VK.tw(t, times[n - 1], 0.4, "outCubic"))) : 0;
      cnum.textContent = VK.num(n === items.length ? (t >= tLast + 0.4 ? total : v) : v, 0, X.dir);
      cbox.style.opacity = E.smooth((t - times[0]) / 0.3).toFixed(3);
      if (title) VK.rise(title, t, 0.25, { dist: 30 });
    });
  },
});
