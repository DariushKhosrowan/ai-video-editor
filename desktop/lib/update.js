"use strict";
/* One-click self-update, desktop side. The git work (stash → fetch → fast-forward → reinstall what changed → rollback on
   failure) lives in ONE place, the Python studio (khordegir/selfupdate.py, `khordegir update`); the app only
   - opens the Studio's Help → Update… dialog from its own App menu, and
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

module.exports = { menuItem, restartApp, UPDATE_DIALOG_JS };
