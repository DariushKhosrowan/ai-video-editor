"use strict";
/* Camera-close prompter, desktop side: while the Studio docks its script under the webcam (live_ui/camera-close.js), the
   window hides its native menu bar and (by default) goes full screen, so the strip sits on the very top edge of the
   display — no title bar, no OS panel between the words and the lens. Leaving restores exactly what was there before:
   the menu bar's visibility / auto-hide and whether the window was already full screen. A reload of the page also
   restores it (the page's strip is gone then). */
class CamClose {
  constructor() { this.saved = null; }
  get on() { return !!this.saved; }
  apply(win, on, opts) {
    if (!win || (win.isDestroyed && win.isDestroyed())) return { ok: false, error: "no window" };
    const o = opts || {};
    if (on) {
      if (!this.saved) {
        this.saved = {
          fullscreen: !!win.isFullScreen(),
          menuBar: typeof win.isMenuBarVisible === "function" ? !!win.isMenuBarVisible() : true,
          autoHide: typeof win.isMenuBarAutoHide === "function" ? !!win.isMenuBarAutoHide() : true,
        };
      }
      if (typeof win.setAutoHideMenuBar === "function") win.setAutoHideMenuBar(true);
      if (typeof win.setMenuBarVisibility === "function") win.setMenuBarVisibility(false);
      const full = o.fullscreen !== false;
      if (full && !win.isFullScreen()) win.setFullScreen(true);
      else if (!full && win.isFullScreen() && !this.saved.fullscreen) win.setFullScreen(false);
      return { ok: true, on: true, fullscreen: !!win.isFullScreen() };
    }
    const s = this.saved; this.saved = null;
    if (s) {
      if (!s.fullscreen && win.isFullScreen()) win.setFullScreen(false);
      if (typeof win.setAutoHideMenuBar === "function") win.setAutoHideMenuBar(s.autoHide);
      if (typeof win.setMenuBarVisibility === "function") win.setMenuBarVisibility(s.menuBar);
    }
    return { ok: true, on: false, fullscreen: !!win.isFullScreen() };
  }
}
/* Prompter v2 (P8): at app start / project open, ask the Studio server to install the offline speech model for the
   project's language in the background (POST /live/asr/model/install — the vosk package if missing, then the small en / fa
   model), so voice follow is ready by the first take and runs offline afterwards. Never throws, never blocks the window;
   a config switch (config.prompterModelAutoInstall === false) or KHORDEGIR_ASR_NO_AUTOINSTALL=1 turns it off. */
async function prewarmPrompterModel(base, opts) {
  const o = opts || {};
  const env = o.env || process.env, doFetch = o.fetch || (typeof fetch === "function" ? fetch : null);
  if (!base || !doFetch || o.enabled === false || env.KHORDEGIR_ASR_NO_AUTOINSTALL === "1") return { ok: false, skipped: true };
  try {
    const r = await doFetch(`${base}/live/asr/model/install`, { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" });
    const j = await r.json();
    if (o.log) o.log(`prompter model: ${j.lang || "?"} ${j.state}${j.error ? " — " + j.error : ""}`);
    return Object.assign({ ok: true }, j);
  } catch (e) { if (o.log) o.log(`prompter model: ${e.message}`); return { ok: false, error: e.message }; }
}
module.exports = { CamClose, prewarmPrompterModel };
