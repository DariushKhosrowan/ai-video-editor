/* Khordegir Studio — Help → Update Khordegir Studio… : what the dialog shows (data-feature="help.update_dialog").
   Pure functions (no DOM; the node test calls them) that turn the server's answers into the dialog's text:
   - GET  /live/update?fetch=1        → statusView(): up to date / update available / cannot move forward / error,
                                         installed vs latest commit (title + date), when it was checked, your local edits,
                                         what "Roll back" would undo
   - GET  /live/update/stream (SSE)   → stepsHtml() + transferLine(): Checking GitHub → Downloading → Verifying →
     or /live/update/progress?since=     Installing → Restart, each with ✓/✗ and its time; "12.3 MB of ≈48.0 MB · 25% ·
                                         2.10 MB/s · 0:17 left"
   - the finished run                 → reportHtml() (from → to, size, duration, what changed with PR links) or
                                         failureHtml() (the step that failed, the reason in plain words, Retry). */
(function (root) {
  "use strict";
  const esc = (t) => String(t == null ? "" : t).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
  const PHASES = ["check", "download", "verify", "install", "restart"];
  const NAMES = { check: "Checking GitHub", download: "Downloading", verify: "Verifying", install: "Installing", restart: "Restart (when you choose)" };
  const ICON = { pending: "○", running: "◌", done: "✓", failed: "✗", skipped: "–" };

  function mb(n) { return ((+n || 0) / 1048576).toFixed(1) + " MB"; }
  // 4.2 → "4.2 s", 75 → "1:15", 3725 → "1:02:05"
  function dur(s) {
    s = Math.max(0, +s || 0);
    if (s < 10) return s.toFixed(1) + " s";
    s = Math.round(s);
    const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), x = s % 60;
    if (s < 60) return s + " s";
    return (h ? h + ":" + String(m).padStart(2, "0") : m) + ":" + String(x).padStart(2, "0");
  }
  // an ISO date or epoch seconds → "22 Dec 2026, 14:05" (the user's clock)
  function when(d) {
    if (d == null || d === "" || d === 0) return "";
    const t = typeof d === "number" ? new Date(d * 1000) : new Date(d);
    if (isNaN(t)) return String(d);
    return t.toLocaleString(undefined, { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" });
  }
  // "just now" / "3 min ago" / "2 h ago" / the date
  function ago(epoch, now) {
    if (!epoch) return "never";
    const s = Math.max(0, (now || Date.now() / 1000) - epoch);
    if (s < 45) return "just now";
    if (s < 3600) return Math.round(s / 60) + " min ago";
    if (s < 86400) return Math.round(s / 3600) + " h ago";
    return when(epoch);
  }

  // the download line under the progress bar
  // how the downloader gets the update on a weak line (update_fetch.py): shown before the numbers
  const STRATEGY = { "git-pack": "git", "git-steps": "small steps", "file-by-file": "file by file", archive: "archive" };
  function kb(n) { n = +n || 0; return n >= 1048576 ? mb(n) : Math.round(n / 1024) + " KB"; }
  function rateText(r) {
    r = +r || 0;
    const [v, u] = r >= 1048576 ? [r / 1048576, "MB/s"] : r >= 1024 ? [r / 1024, "KB/s"] : [r, "B/s"];
    return u === "B/s" ? `${Math.round(v)} B/s` : `${v.toFixed(v >= 100 ? 0 : v >= 10 ? 1 : 2)} ${u}`;
  }
  function transferLine(d) {
    d = d || {};
    const pre = d.note && /retrying|Switching|paused/i.test(d.note) ? d.note + " · " : "";
    if (d.strategy === "file-by-file" && d.files_total != null) {
      let t = `File by file: ${d.files_done || 0} of ${d.files_total} files`;
      if (d.bytes) t += ` · ${kb(d.bytes)}`;
      if (d.rate) t += ` · ${rateText(d.rate)}`;
      return pre + t;
    }
    if (pre && !d.bytes) return d.note;
    if (d.stage === "preparing") return `GitHub is preparing the download… ${d.stage_pct || 0}%`;
    if (d.stage === "resolving") return `Unpacking what arrived… ${d.stage_pct || 0}% (${mb(d.bytes)})`;
    if (!d.bytes && d.objects_total) return `Receiving ${d.objects || 0} of ${d.objects_total} objects · ${d.pct || 0}%`;
    if (!d.bytes) return "Waiting for the first data from GitHub…";
    let t = mb(d.bytes);
    if (d.total) t += ` of ${d.stage === "done" || d.pct >= 100 ? "" : "≈"}${mb(d.total)}`;
    if (d.pct != null) t += ` · ${d.pct}%`;
    if (d.rate) t += ` · ${rateText(d.rate)}`;
    if (d.eta != null && d.stage !== "done") t += ` · ${dur(d.eta)} left`;
    if (d.strategy && STRATEGY[d.strategy] && d.strategy !== "git-pack") t += ` (${STRATEGY[d.strategy]})`;
    return pre + t;
  }
  // 0..1 for the bar (and the desktop taskbar), or null while the size is unknown (bar shows "busy")
  function fraction(d) {
    if (!d) return null;
    if (d.stage === "done" || d.stage === "resolving") return 1;
    if (d.strategy === "file-by-file" && d.files_total) return Math.max(0, Math.min(1, (d.files_done || 0) / d.files_total));
    if (d.pct != null) return Math.max(0, Math.min(1, d.pct / 100));
    return null;
  }

  // the step list: "✓ Checking GitHub 0.4 s" … "◌ Downloading 12 s" … "○ Restart"
  function stepsHtml(phases, now) {
    phases = phases || {};
    now = now || Date.now() / 1000;
    return PHASES.map((k) => {
      const p = phases[k] || { state: "pending" };
      const st = p.state || "pending";
      const secs = st === "running" ? now - (p.start || now) : p.secs;
      const time = st === "running" || st === "done" || st === "failed" ? `<small class="upd-t">${dur(secs)}</small>` : st === "skipped" ? `<small class="upd-t">not needed</small>` : "";
      return `<li class="upd-st upd-${st}" data-phase="${k}"><span class="upd-ic" aria-hidden="true">${ICON[st] || "○"}</span><span class="upd-nm">${esc(NAMES[k])}</span>${time}</li>`;
    }).join("");
  }
  // the headline while running: "Downloading… 25%" / "Installing…"
  function runningTitle(p) {
    const k = (p && p.step) || "check", d = (p && p.transfer) || {};
    if (p && p.paused) return "Paused — Resume continues where it stopped";
    if (k === "download" && d.strategy === "file-by-file" && d.files_total) return `Downloading file by file… ${d.files_done || 0}/${d.files_total}`;
    if (k === "download" && d.pct != null && d.stage === "receiving") return `Downloading… ${d.pct}%`;
    return `${NAMES[k] || k}…`;
  }

  function commitLine(c) {
    if (!c || !c.sha) return "—";
    const title = c.subject ? ` “${esc(c.subject)}”` : "";
    return `<code>${esc(c.short || c.sha.slice(0, 7))}</code>${title}${c.date ? ` <small>· ${esc(when(c.date))}</small>` : ""}`;
  }
  function commitLi(c) {
    const link = c.pr_url ? ` <a href="${esc(c.pr_url)}" target="_blank" rel="noopener">PR #${c.pr}</a>` : "";
    const title = c.pr && c.pr_title ? c.pr_title : c.subject;
    return `<li><code>${esc(c.short)}</code> ${esc(title)}${link}${c.author ? ` <small>${esc(c.author)}</small>` : ""}${c.date ? ` <small>· ${esc(when(c.date))}</small>` : ""}</li>`;
  }

  // what GET /live/update?fetch=1 says → the dialog's headline, versions, buttons
  function statusView(s, now) {
    const v = { kind: "error", title: "", detail: "", canUpdate: false, updateWhy: "", versions: false, commits: (s && s.commits) || [] };
    if (!s) return Object.assign(v, { title: "Could not ask the Studio server.", detail: "Is the Studio still running? Close this window and open it again." });
    v.checked = s.checked_at ? `Checked ${ago(s.checked_at, now)}${s.check_secs != null ? ` (took ${dur(s.check_secs)})` : ""} · ${when(s.checked_at)}` : "";
    if (s.error) return Object.assign(v, { title: "✗ Could not check for updates", detail: (s.hint ? s.hint.replace(/\bRetry\b/g, "Check again") + " " : "") + "(" + s.error + ")", updateWhy: "Check again first" });
    if (s.updatable === false) return Object.assign(v, { kind: "na", title: "Updates come with a new release", detail: s.reason, updateWhy: s.reason });
    v.versions = true;
    v.installed = commitLine(s.installed);
    v.latest = commitLine(s.latest);
    if (s.diverged) return Object.assign(v, { kind: "diverged", title: "This copy cannot move forward automatically",
      detail: `“${s.branch}” has ${s.ahead} commit(s) of its own that are not on GitHub. Push or merge them first (or switch to master).`, updateWhy: "This copy has its own commits" });
    if (s.available) {
      const n = s.behind > 0 ? `${s.behind} new change${s.behind === 1 ? "" : "s"}` : "A new version";
      if (s.ready) return Object.assign(v, { kind: "available", ready: true, title: `${n} downloaded — ready to install`, canUpdate: true,
        detail: "Already on this computer and verified: installing needs no internet." });
      return Object.assign(v, { kind: "available", title: `${n} on ${String(s.target || "").replace(/^origin\//, "")}`, canUpdate: true,
        detail: s.behind < 0 ? "The list of changes appears once they are downloaded." : "" });
    }
    return Object.assign(v, { kind: "uptodate", title: "✓ You're up to date", updateWhy: "Nothing to install: this copy already has the newest commit.",
      detail: `Installed is the newest commit on ${esc(s.branch)}.` + (s.master_ahead ? ` origin/master has ${s.master_ahead} newer commit(s) — switch to master to get them.` : "") });
  }

  // "22 files with your own local edits" + the list (M edited, ?? new file …)
  function dirtySummary(list) {
    const n = (list || []).length;
    return n ? `${n} file${n === 1 ? "" : "s"} with your own local edits — kept safe during an update` : "";
  }
  function dirtyItems(list) {
    return (list || []).map((d) => `<li><span class="upd-dw upd-dw-${esc(String(d.code || "").replace(/\?/g, "n"))}">${esc(d.what)}</span> <code>${esc(d.path)}</code></li>`).join("");
  }
  // "Undoes the update of 21 Dec 2026, 14:02: goes back from bb12345 “…” to aa9a601 “…” (3 changes)"
  function rollbackText(rb) {
    if (!rb || !rb.to || !rb.to.sha) return "";
    const from = rb.from && rb.from.sha ? `from <code>${esc(rb.from.short)}</code>${rb.from.subject ? ` “${esc(rb.from.subject)}”` : ""} ` : "";
    return `Roll back undoes the update${rb.at ? " of " + esc(when(rb.at)) : ""}: goes back ${from}to <code>${esc(rb.to.short)}</code>${rb.to.subject ? ` “${esc(rb.to.subject)}”` : ""}${rb.commits ? ` (${rb.commits} change${rb.commits === 1 ? "" : "s"})` : ""}.`;
  }

  // the finished run
  function reportHtml(r) {
    r = r || {};
    if (r.ready) return `<p class="upd-ok">✓ Downloaded and verified in the background — nothing was changed yet.</p><p class="hint">Press <b>Install now</b> when you choose; the Studio restarts only when you say so.</p>`;
    if (!r.updated) return `<p class="upd-ok">✓ Already up to date — nothing to install.</p>`;
    const fc = r.from_commit || { sha: r.from, short: (r.from || "").slice(0, 7) }, tc = r.to_commit || { sha: r.to, short: (r.to || "").slice(0, 7) };
    const rows = [
      ["From", commitLine(fc)], ["To", commitLine(tc)],
      ["Downloaded", (r.downloaded_bytes ? mb(r.downloaded_bytes) : "already on this computer") + (r.strategy && STRATEGY[r.strategy] && r.strategy !== "git-pack" ? ` (${STRATEGY[r.strategy]})` : "")],
      ["Took", dur(r.duration)],
      ["Files changed", String(r.files_count != null ? r.files_count : (r.files || []).length)],
    ];
    if (r.installed && r.installed.length) rows.push(["Reinstalled", esc(r.installed.join(", "))]);
    const cs = r.commits || [];
    return `<p class="upd-ok">✓ Updated — ${cs.length} change${cs.length === 1 ? "" : "s"}</p>`
      + `<dl class="upd-kv">${rows.map(([k, x]) => `<dt>${k}</dt><dd>${x}</dd>`).join("")}</dl>`
      + (cs.length ? `<h4>What changed</h4><ul class="upd-commits">${cs.map(commitLi).join("")}</ul>` : "")
      + (r.compare_url ? `<p class="hint"><a href="${esc(r.compare_url)}" target="_blank" rel="noopener">All changes on GitHub</a></p>` : "")
      + (r.stash_note ? `<p class="hint">⚠ ${esc(r.stash_note)}</p>` : "");
  }
  function failureHtml(p) {
    p = p || {};
    const step = p.failed_name || NAMES[p.failed_step] || "the update";
    const safe = p.changed ? "" : " Nothing was changed on this computer.";
    return `<p class="upd-err">✗ Stopped at <b>${esc(step)}</b></p>`
      + `<p>${esc(p.hint || "")}${esc(safe)}</p>`
      + `<details class="upd-why"><summary>Details</summary><p>${esc(p.error)}</p></details>`;
  }
  function retryLabel(p) {
    const k = p && p.failed_step;
    return k === "download" ? "Retry download" : k && k !== "check" ? `Retry from ${NAMES[k]}` : "Retry";
  }

  const api = { PHASES, NAMES, STRATEGY, kb, rateText, mb, dur, when, ago, transferLine, fraction, stepsHtml, runningTitle, commitLine, commitLi,
    statusView, dirtySummary, dirtyItems, rollbackText, reportHtml, failureHtml, retryLabel, esc };
  root.KhordegirUpdate = api;
  if (typeof module !== "undefined" && module.exports) module.exports = api;
})(typeof window !== "undefined" ? window : globalThis);
