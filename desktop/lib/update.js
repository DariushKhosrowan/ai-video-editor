"use strict";
/* One-click self-update, desktop side. The git work (stash → fetch → fast-forward → reinstall what changed → rollback on
   failure) lives in ONE place, the Python studio (khordegir/selfupdate.py, `khordegir update`); the app only
   - opens the Studio's Help → Update… dialog from its own App menu (a second click while an update runs just shows
     that run: the Studio never starts two),
   - mirrors the update's progress on the taskbar / dock icon (window.khordegirDesktop.updateProgress), and
   - restarts itself when the page asks (window.khordegirDesktop.restartApp) so the new main.js, recorder and Studio
     server all run the updated code. */

const UPDATE_DIALOG_JS = "window.studio && window.studio.act ? (window.studio.act('updateDlg'), true) : false";

function menuItem(getWin) {
  return {
    label: "Update Khordegir Studio…",
    click: () => {
      const w = getWin();
      if (w && !w.isDestroyed()) w.webContents.executeJavaScript(UPDATE_DIALOG_JS).catch(() => {});
    },
  };
}

// relaunch with the same arguments (minus a one-shot flag), then quit: before-quit stops the recorder and servers cleanly
function restartApp(app, argv = process.argv) {
  const args = argv.slice(1).filter((a) => a !== "--updated");
  app.relaunch({ args: args.concat(["--updated"]) });
  app.quit();
  return { ok: true };
}

// the page's update progress → BrowserWindow.setProgressBar: 0..1 = done fraction, 2 (any value > 1) = busy with an
// unknown size (indeterminate), anything else (-1, null, NaN) = remove the bar
function progressValue(p) {
  const n = Number(p);
  if (p === null || p === undefined || !Number.isFinite(n) || n < 0) return -1;
  if (n > 1) return 2;
  return n;
}

function showProgress(win, p) {
  const v = progressValue(p);
  if (win && !win.isDestroyed()) win.setProgressBar(v, v === 2 ? { mode: "indeterminate" } : undefined);
  return { ok: true, value: v };
}

module.exports = { menuItem, restartApp, progressValue, showProgress, UPDATE_DIALOG_JS };
