/* Khordegir Studio — Preferences → Cloud sync, and the small cloud dot in ★ My words / ▶ Word Play.
 *
 * The server does the work (cloud_sync.py): it syncs at start, ~10 s after a change, every 10 minutes and on
 * "Sync now"; offline it keeps the changes and tries again. This page only shows the state and offers the buttons:
 *   GET  /live/sync/status · POST /live/sync/now {mode} · /connect · /disconnect · /delete-remote
 * Every element with [data-cloud-dot] (the Prefs tab, My words, Word Play) shows the state: green = synced,
 * pulsing amber = syncing / changes waiting, grey = offline (changes kept here), red = needs you; hidden while off.
 * Clicking a dot opens Preferences → Cloud sync. After a sync that brought words, "khordegir:cloud-synced" fires.
 */
(function () {
  "use strict";
  const $ = (id) => document.getElementById(id);
  if (!$("dlgPrefs") || !document.querySelector("section[data-pane=cloud]")) return;
  let st = null, poll = 0, connectPoll = 0, lastOk = 0;

  const getJ = (u) => fetch(u, { cache: "no-store" }).then((r) => r.json());
  const postJ = (u, b) => fetch(u, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(b || {}) }).then((r) => r.json());
  // the Studio's status line; a sync problem is a status, never an error dialog
  const say = (t, warn) => { const s = $("status"); if (!s) return; s.textContent = t; s.title = t; s.style.color = warn ? "var(--k-warn)" : ""; };

  function ago(t) {
    if (!t) return "never";
    const s = Math.max(0, Math.round(Date.now() / 1000 - t));
    if (s < 45) return "just now";
    if (s < 3600) return Math.round(s / 60) + " min ago";
    if (s < 86400) return Math.round(s / 3600) + " h ago";
    return new Date(t * 1000).toLocaleString();
  }
  // state → [dot class, headline]
  const LOOK = {
    off: ["", "Cloud sync is off"],
    ok: ["ok", "Synced with Google Drive"],
    syncing: ["busy", "Syncing…"],
    pending: ["busy", "Changes waiting to sync"],
    offline: ["offline", "Offline — your changes are kept and sync when you are back online"],
    retrying: ["offline", "Google Drive is busy — trying again shortly"],
    needs_connect: ["bad", "Connect Google Drive to keep syncing"],
    api_disabled: ["bad", "The Google Drive API is switched off"],
    error: ["bad", "Sync could not finish — it tries again by itself"],
  };
  function dotTitle(s) {
    const look = LOOK[s.state] || LOOK.error;
    return `Cloud sync: ${look[1]}${s.last_sync ? " · last sync " + ago(s.last_sync) : ""} — click for Preferences → Cloud sync`;
  }
  function paintDots() {
    const s = st;
    document.querySelectorAll("[data-cloud-dot]").forEach((d) => {
      const show = !!(s && s.enabled);
      d.hidden = !show;
      if (!show) return;
      d.className = "cloud-dot " + ((LOOK[s.state] || LOOK.error)[0] || "");
      d.title = dotTitle(s);
      d.setAttribute("role", "img"); d.setAttribute("aria-label", d.title);
      if (!d.dataset.wired) {
        d.dataset.wired = "1";
        d.addEventListener("click", (ev) => {
          if (d.closest("#dlgPrefs")) return;              // the tab itself: its button switches the tab
          ev.preventDefault(); ev.stopPropagation();
          const host = d.closest("dialog"); if (host && host.open) host.close();
          openCloud();
        });
      }
    });
  }
  function openCloud() {
    if (window.studio && window.studio.act) window.studio.act("prefs", { dataset: { tab: "cloud" } });
  }

  function paintPane() {
    const s = st; if (!s) return;
    const look = LOOK[s.state] || LOOK.error;
    $("csState").textContent = look[1];
    $("csOn").checked = !!s.enabled;
    const acct = s.account || {};
    const showAcct = s.enabled && !!(acct.email || acct.name);
    $("csAccount").hidden = !showAcct;
    if (showAcct) {
      $("csName").textContent = acct.name || acct.email;
      $("csEmail").textContent = acct.name ? acct.email : "Google account";
      $("csAvatar").textContent = (acct.name || acct.email || "?").trim().charAt(0).toUpperCase();
    }
    const c = (s.counts || {}), w = (c.words || {}).words, p = c["word-progress"] || {};
    const what = s.enabled ? [w != null ? `${w} word${w === 1 ? "" : "s"}` : "", p.xp ? `${p.xp} XP` : "", p.days ? `${p.days} day${p.days === 1 ? "" : "s"} studied` : ""].filter(Boolean).join(" · ") : "";
    $("csLast").textContent = !s.enabled ? "Off by default — press Connect Google Drive to turn it on (the same Google sign-in as YouTube, plus one permission)."
      : `Last sync: ${ago(s.last_sync)}${s.pending ? " · changes waiting" : ""}${what ? " · " + what : ""}`;
    // the problem line: plain words + the one thing to do
    const pr = $("csProblem");
    let msg = "", bad = false;
    if (s.enabled && s.state === "api_disabled") { msg = `${s.message || LOOK.api_disabled[1]}. <a href="${esc(s.fix_url)}" target="_blank" rel="noopener">Turn on the Google Drive API</a> (one click, then press Sync now).`; bad = true; }
    else if (s.enabled && s.state === "needs_connect") { msg = esc(s.message || "Google Drive needs one more Allow.") + " Press <b>Connect Google Drive</b>."; bad = true; }
    else if (s.enabled && (s.state === "offline" || s.state === "retrying")) msg = esc(LOOK[s.state][1]) + (s.retry_in ? ` (next try in ${Math.max(1, Math.round(s.retry_in / 60))} min)` : "");
    else if (s.enabled && s.state === "error") { msg = esc(s.message || LOOK.error[1]); bad = true; }
    const cn = s.connect || {};
    if (cn.error && !cn.running) { msg = esc(cn.error) + (cn.code === "not_set_up" ? ` <a href="#" id="csSetup">Open Channel → Connect YouTube…</a>` : ""); bad = true; }
    pr.hidden = !msg; pr.innerHTML = msg; pr.classList.toggle("bad", bad);
    const setup = $("csSetup"); if (setup) setup.onclick = (ev) => { ev.preventDefault(); $("dlgPrefs").close(); window.studio.act("youtubeDlg"); };
    // buttons
    const needConnect = !s.enabled || s.state === "needs_connect";
    $("csConnect").hidden = !needConnect;
    $("csConnect").textContent = s.enabled ? "Reconnect Google Drive" : "Connect Google Drive";
    $("csConnect").disabled = !!cn.running;
    $("csNow").hidden = !s.enabled; $("csNow").disabled = s.state === "syncing";
    $("csRestore").hidden = !s.enabled;
    $("csRestore").classList.toggle("primary", !!(s.enabled && s.local_empty && s.cloud_exists));
    $("csWait").hidden = !cn.running;
    $("csOpenAgain").hidden = !(cn.running && cn.url);
    if (cn.url) $("csOpenAgain").dataset.url = cn.url;
    $("csDelete").disabled = !s.cloud_exists && !s.enabled;
  }
  const esc = (t) => String(t == null ? "" : t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  async function refresh() {
    try { st = await getJ("/live/sync/status"); } catch (_) { return st; }
    paintDots(); paintPane();
    if (st.last_sync && st.last_sync !== lastOk) {
      const got = (st.last_result || {}).pulled || {};
      if (lastOk && Object.keys(got).length) window.dispatchEvent(new CustomEvent("khordegir:cloud-synced", { detail: got }));
      lastOk = st.last_sync;
    }
    return st;
  }
  function schedule() {
    clearTimeout(poll);
    // faster while the pane is open or something is happening, slow otherwise (the server does the syncing)
    const open = $("dlgPrefs").open && !document.querySelector("section[data-pane=cloud]").hidden;
    const busy = st && (st.state === "syncing" || st.state === "pending" || (st.connect || {}).running);
    poll = setTimeout(async () => { if (!document.hidden) await refresh(); schedule(); }, open || busy ? 2500 : 30000);
  }

  function result(j, verb) {
    if (j && j.ok) {
      const w = ((j.pulled || {}).words) || {};
      const n = (w.added || 0) + (w.changed || 0) + (w.removed || 0);
      say(`☁ ${verb}${n ? ` — ${w.added || 0} new, ${w.changed || 0} changed, ${w.removed || 0} removed word${n === 1 ? "" : "s"} from your other computers` : " — everything is up to date"}`);
      if (n || Object.keys(j.pulled || {}).length) window.dispatchEvent(new CustomEvent("khordegir:cloud-synced", { detail: j.pulled }));
    } else if (j) say("☁ " + (j.error || j.message || "Sync did not finish"), true);
  }

  async function connect() {
    let j;
    $("csConnect").disabled = true;
    try { j = await postJ("/live/sync/connect", {}); } catch (e) { j = { ok: false, error: e.message }; }
    if (j.connected) { result(j.result, "Cloud sync is on"); await refresh(); paintPane(); return; }
    if (j.url && !j.opened) window.open(j.url, "_blank", "noopener");  // the server could not open the browser itself
    await refresh(); paintPane();
    clearInterval(connectPoll);
    if (!j.running) return;
    connectPoll = setInterval(async () => {
      const s = await refresh();
      if (s && s.connect && s.connect.running) return;
      clearInterval(connectPoll); paintPane();
      if (s && s.connect && s.connect.error) say("☁ " + s.connect.error, true);
      else if (s && s.enabled) say("☁ Google Drive connected — cloud sync is on");
    }, 1500);
  }

  $("csConnect").onclick = connect;
  $("csOn").onchange = async () => {
    if ($("csOn").checked) return connect();
    await postJ("/live/sync/disconnect", {});
    say("☁ Cloud sync is off on this computer — your cloud copy stays in Google Drive");
    await refresh(); paintPane();
  };
  $("csNow").onclick = async () => {
    $("csNow").disabled = true; $("csState").textContent = LOOK.syncing[1];
    document.querySelectorAll("[data-cloud-dot]").forEach((d) => { if (!d.hidden) d.className = "cloud-dot busy"; });
    let j; try { j = await postJ("/live/sync/now", { mode: "both" }); } catch (e) { j = { ok: false, error: e.message }; }
    result(j, "Synced"); await refresh(); paintPane();
  };
  $("csRestore").onclick = async () => {
    $("csRestore").disabled = true;
    let j; try { j = await postJ("/live/sync/now", { mode: "pull" }); } catch (e) { j = { ok: false, error: e.message }; }
    $("csRestore").disabled = false;
    result(j, "Downloaded from Drive"); await refresh(); paintPane();
  };
  $("csOpenAgain").onclick = (ev) => { ev.preventDefault(); if ($("csOpenAgain").dataset.url) window.open($("csOpenAgain").dataset.url, "_blank", "noopener"); };
  $("csDelete").onclick = () => { const d = $("dlgCloudDelete"); if (!d.open) d.showModal(); };
  $("dlgCloudDelete").addEventListener("close", async () => {
    if ($("dlgCloudDelete").returnValue !== "delete") return;
    let j; try { j = await postJ("/live/sync/delete-remote", {}); } catch (e) { j = { ok: false, error: e.message }; }
    say(j.ok ? "☁ Your cloud copy was deleted and cloud sync is off — your words stay on this computer" : "☁ " + (j.error || "Could not delete the cloud copy"), !j.ok);
    await refresh(); paintPane();
  });

  // the Prefs tab: paint when it is shown
  document.querySelectorAll("#dlgPrefs .tabs button").forEach((b) => b.addEventListener("click", () => { if (b.dataset.tab === "cloud") { paintPane(); refresh().then(paintPane); schedule(); } }));
  new MutationObserver(() => { const sec = document.querySelector("section[data-pane=cloud]"); if (sec && !sec.hidden && $("dlgPrefs").open) paintPane(); })
    .observe(document.querySelector("section[data-pane=cloud]"), { attributes: true, attributeFilter: ["hidden"] });
  // dots in dialogs created later (My words, Word Play)
  new MutationObserver((muts) => { if (muts.some((m) => [...m.addedNodes].some((n) => n.nodeType === 1 && (n.matches("[data-cloud-dot]") || n.querySelector("[data-cloud-dot]"))))) paintDots(); })
    .observe(document.body, { childList: true, subtree: true });
  document.addEventListener("visibilitychange", () => { if (!document.hidden) refresh(); });

  window.KhordegirCloud = { refresh: () => refresh().then((s) => { paintPane(); return s; }), open: openCloud, state: () => st };
  refresh().then(() => { paintPane(); schedule(); });
})();
