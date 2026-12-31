"use strict";
/* App → Update… opens the Studio's update dialog; restartApp relaunches with the same arguments and quits cleanly. */
const test = require("node:test");
const assert = require("node:assert");
const { menuItem, restartApp, UPDATE_DIALOG_JS } = require("../lib/update");

test("the menu item runs the Studio's update dialog in the main window", async () => {
  const ran = [];
  const win = { isDestroyed: () => false, webContents: { executeJavaScript: async (js) => { ran.push(js); return true; } } };
  const item = menuItem(() => win);
  assert.match(item.label, /Update/);
  item.click();
  await new Promise((r) => setImmediate(r));
  assert.deepStrictEqual(ran, [UPDATE_DIALOG_JS]);
  assert.match(UPDATE_DIALOG_JS, /updateDlg/);
  assert.doesNotThrow(() => menuItem(() => null).click());
});

test("restartApp relaunches with the same arguments once and quits", () => {
  const calls = [];
  const app = { relaunch: (o) => calls.push(["relaunch", o]), quit: () => calls.push(["quit"]) };
  const r = restartApp(app, ["/usr/bin/electron", ".", "/v/a", "--updated"]);
  assert.deepStrictEqual(r, { ok: true });
  assert.deepStrictEqual(calls, [["relaunch", { args: [".", "/v/a", "--updated"] }], ["quit"]]);
});

test("the update's progress is mirrored on the taskbar: fraction, busy, cleared", () => {
  const { progressValue, showProgress } = require("../lib/update");
  assert.strictEqual(progressValue(0.25), 0.25);
  assert.strictEqual(progressValue(1), 1);
  assert.strictEqual(progressValue(2), 2);
  for (const off of [-1, null, undefined, NaN, "x"]) assert.strictEqual(progressValue(off), -1);
  const calls = [];
  const win = { isDestroyed: () => false, setProgressBar: (v, o) => calls.push([v, o]) };
  assert.deepStrictEqual(showProgress(win, 0.5), { ok: true, value: 0.5 });
  showProgress(win, 2);
  showProgress(win, -1);
  assert.deepStrictEqual(calls, [[0.5, undefined], [2, { mode: "indeterminate" }], [-1, undefined]]);
  assert.doesNotThrow(() => showProgress(null, 0.3));
  assert.doesNotThrow(() => showProgress({ isDestroyed: () => true }, 0.3));
});

// the Studio page script (plain browser JS: the repo root is "type": "module", so run it as the page would)
function loadUpdateView() {
  const vm = require("node:vm");
  const src = require("node:fs").readFileSync(require("node:path").join(__dirname, "../../khordegir-studio/khordegir/live_ui/update_view.js"), "utf8");
  const window = {};
  vm.runInNewContext(src, { window, Date, Intl });
  return window.KhordegirUpdate;
}

test("the Studio's update view: step list with times, download line, report and failure (update_view.js)", () => {
  const UV = loadUpdateView();
  const html = UV.stepsHtml({ check: { state: "done", secs: 0.4 }, download: { state: "running", start: 100 }, verify: { state: "pending" },
    install: { state: "pending" }, restart: { state: "pending" } }, 112);
  assert.match(html, /upd-done.*Checking GitHub.*0\.4 s/);
  assert.match(html, /upd-running.*Downloading.*12 s/);
  assert.strictEqual((html.match(/upd-pending/g) || []).length, 3);
  assert.strictEqual(UV.transferLine({ stage: "receiving", pct: 25, bytes: 12 * 1048576, total: 48 * 1048576, rate: 2.1 * 1048576, eta: 17 }),
    "12.0 MB of ≈48.0 MB · 25% · 2.10 MB/s · 17 s left");
  assert.strictEqual(UV.transferLine({ stage: "done", pct: 100, bytes: 5 * 1048576, total: 5 * 1048576 }), "5.0 MB of 5.0 MB · 100%");
  assert.match(UV.transferLine({}), /Waiting for the first data/);
  assert.strictEqual(UV.fraction({ pct: 40 }), 0.4);
  assert.strictEqual(UV.fraction({ stage: "preparing" }), null);
  assert.strictEqual(UV.dur(75), "1:15");
  const ok = UV.reportHtml({ updated: true, from_commit: { sha: "a".repeat(40), short: "aaaaaaa", subject: "old" }, to_commit: { sha: "b".repeat(40), short: "bbbbbbb", subject: "new" },
    downloaded_bytes: 3 * 1048576, duration: 42, files_count: 4, commits: [{ short: "bbbbbbb", subject: "Calm chapters (#6)", pr: 6, pr_title: "Calm chapters", pr_url: "https://github.com/o/r/pull/6" }] });
  assert.match(ok, /From.*aaaaaaa.*old/s);
  assert.match(ok, /To.*bbbbbbb.*new/s);
  assert.match(ok, /3\.0 MB/);
  assert.match(ok, /42 s/);
  assert.match(ok, /PR #6/);
  const bad = UV.failureHtml({ failed_step: "download", failed_name: "Downloading", hint: "The download stopped.", error: "stalled", changed: false });
  assert.match(bad, /Stopped at <b>Downloading<\/b>/);
  assert.match(bad, /Nothing was changed/);
  assert.strictEqual(UV.retryLabel({ failed_step: "download" }), "Retry download");
  assert.strictEqual(UV.retryLabel({ failed_step: "install" }), "Retry from Installing");
});

test("the up-to-date state: no Update now, installed vs latest, checked time, local edits, roll back target", () => {
  const UV = loadUpdateView();
  const c = { sha: "a".repeat(40), short: "aa9a601", subject: "Faster upload", date: "2026-12-21T10:00:00Z" };
  const now = 1_800_000_000;
  const v = UV.statusView({ ok: true, updatable: true, available: false, branch: "master", installed: c, latest: c, checked_at: now - 120, check_secs: 0.6 }, now);
  assert.strictEqual(v.kind, "uptodate");
  assert.strictEqual(v.canUpdate, false);
  assert.match(v.updateWhy, /already has the newest commit/);
  assert.match(v.installed, /aa9a601.*Faster upload/);
  assert.match(v.checked, /Checked 2 min ago \(took 0\.6 s\)/);
  const a = UV.statusView({ ok: true, updatable: true, available: true, behind: 3, target: "origin/master", installed: c, latest: c }, now);
  assert.strictEqual(a.kind, "available");
  assert.strictEqual(a.canUpdate, true);
  assert.match(a.title, /3 new changes on master/);
  assert.match(UV.statusView({ ok: true, error: "x", hint: "Check the connection." }).detail, /Check the connection/);
  assert.match(UV.statusView(null).title, /Could not ask/);
  assert.strictEqual(UV.dirtySummary([{ path: "a" }, { path: "b" }]), "2 files with your own local edits — kept safe during an update");
  assert.match(UV.dirtyItems([{ path: "x.py", what: "edited", code: "M" }]), /edited.*x\.py/);
  const rb = UV.rollbackText({ at: "2026-12-21T14:02:00", from: { sha: "b".repeat(40), short: "bbbbbbb", subject: "new" }, to: { sha: "c".repeat(40), short: "ccccccc", subject: "old" }, commits: 2 });
  assert.match(rb, /undoes the update of .*: goes back from <code>bbbbbbb<\/code> “new” to <code>ccccccc<\/code> “old” \(2 changes\)/);
  assert.strictEqual(UV.rollbackText({}), "");
});

test("weak internet: strategy notes, file-by-file progress, pause and background-ready states (update_view.js)", () => {
  const UV = loadUpdateView();
  assert.strictEqual(UV.transferLine({ strategy: "file-by-file", files_done: 3, files_total: 12, bytes: 40 * 1024, rate: 3.2 * 1024 }),
    "File by file: 3 of 12 files · 40 KB · 3.20 KB/s"); // net.fmt_rate rule (b6b92b2): 2 decimals under 10
  // the same rule as net.fmt_rate / job-panel.js: B/s whole, 2 decimals under 10, 1 under 100, none above
  for (const [rate, want] of [[512, "512 B/s"], [3.2 * 1024, "3.20 KB/s"], [48 * 1024, "48.0 KB/s"],
    [250 * 1024, "250 KB/s"], [2.5 * 1048576, "2.50 MB/s"]]) {
    assert.ok(UV.transferLine({ bytes: 1024, rate }).endsWith(" · " + want), `${rate} → ${want}: ${UV.transferLine({ bytes: 1024, rate })}`);
  }
  assert.strictEqual(UV.fraction({ strategy: "file-by-file", files_done: 3, files_total: 12 }), 0.25);
  assert.strictEqual(UV.transferLine({ note: "Weak connection, retrying (attempt 3/6) in 8 s…" }), "Weak connection, retrying (attempt 3/6) in 8 s…");
  assert.match(UV.transferLine({ note: "Switching to file-by-file download…", strategy: "file-by-file", files_done: 0, files_total: 4 }),
    /^Switching to file-by-file download… · File by file: 0 of 4 files/);
  assert.match(UV.transferLine({ stage: "receiving", pct: 50, bytes: 2048, rate: 3000, strategy: "git-steps" }), /KB\/s \(small steps\)$/);
  assert.match(UV.runningTitle({ step: "download", paused: true, transfer: {} }), /Paused/);
  assert.match(UV.runningTitle({ step: "download", transfer: { strategy: "file-by-file", files_done: 2, files_total: 5 } }), /file by file… 2\/5/);
  assert.match(UV.reportHtml({ ready: true }), /Downloaded and verified in the background — nothing was changed yet/);
  assert.match(UV.reportHtml({ updated: true, strategy: "file-by-file", downloaded_bytes: 1048576, commits: [] }), /1\.0 MB \(file by file\)/);
  const r = UV.statusView({ ok: true, updatable: true, available: true, ready: true, behind: 2, target: "origin/master" });
  assert.strictEqual(r.ready, true);
  assert.match(r.title, /downloaded — ready to install/);
});
