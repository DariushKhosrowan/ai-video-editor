"use strict";
/* Light / dark for the desktop app's own windows (the Studio page itself: khordegir/live_ui/theme.js + theme.css).
 *
 * The choice (Preferences → Appearance → Theme: "system" | "light" | "dark") lives in the Studio's prefs; the page
 * tells the app (preload: khordegirDesktop.setTheme) and the app keeps a copy in its config.json, so the NEXT launch
 * knows it before any page paints:
 *   - nativeTheme.themeSource = the choice → the page's prefers-color-scheme, the native menus, dialogs, title bar and
 *     scrollbars all follow it ("system" = the OS, live);
 *   - every window's backgroundColor = the theme's window colour → no dark flash under a light page (or a white one
 *     under a dark page) while it loads; the splash page is drawn in the same theme.
 */
const COLORS = {
  dark: { bg: "#0b0b0d", text: "#f4f1ea", accent: "#ffcc4d", dim: "#8a8780" },
  light: { bg: "#f7f6f2", text: "#1c1b18", accent: "#855a00", dim: "#5b5850" },
};

const norm = (t) => (t === "light" || t === "dark" ? t : "system");

/** "light" | "dark" for a choice, given whether the OS is dark now. */
function effective(choice, osDark) {
  const c = norm(choice);
  return c === "system" ? (osDark ? "dark" : "light") : c;
}

function colors(choice, osDark) { return COLORS[effective(choice, osDark)]; }

function splashHtml(msg, choice, osDark) {
  const c = colors(choice, osDark);
  const esc = String(msg).replace(/[&<>]/g, (x) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[x]));
  return `<!doctype html><meta charset=utf-8><meta name="color-scheme" content="${effective(choice, osDark)}"><body style="margin:0;height:100vh;display:grid;place-items:center;background:${c.bg};color:${c.text};font:16px Inter,Segoe UI,sans-serif"><div style="text-align:center"><div style="font-size:28px;font-weight:800;color:${c.accent};margin-bottom:12px">Khordegir Studio</div><div>${esc}</div></div>`;
}

/**
 * Wire the theme into the app. `nativeTheme` and `BrowserWindow` are Electron's; `config` / `writeConfig` the app's
 * config.json. Returns { choice(), bg(), apply(choice) }.
 */
function install({ nativeTheme, BrowserWindow, config, writeConfig }) {
  let choice = norm(config.theme);
  const osDark = () => (nativeTheme ? nativeTheme.shouldUseDarkColors : true);
  const bg = () => colors(choice, osDark()).bg;
  const paintWindows = () => {
    for (const w of BrowserWindow.getAllWindows()) {
      try { if (!w.isDestroyed()) w.setBackgroundColor(bg()); } catch (_) {}
    }
  };
  function apply(next) {
    choice = norm(next);
    if (nativeTheme) nativeTheme.themeSource = choice;
    paintWindows();
    if (config.theme !== choice) { config.theme = choice; writeConfig(config); }
    return { ok: true, theme: choice, effective: effective(choice, osDark()) };
  }
  if (nativeTheme) {
    nativeTheme.themeSource = choice;               // before the first window: it opens in the right theme
    nativeTheme.on("updated", paintWindows);         // System: the OS switched — the windows follow at once
  }
  return { choice: () => choice, bg, apply, osDark };
}

module.exports = { COLORS, effective, colors, splashHtml, install, norm };
