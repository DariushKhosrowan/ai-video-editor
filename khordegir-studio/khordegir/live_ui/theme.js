/* Khordegir Studio — light / dark theme for every window (tokens: theme.css).
 *
 * Load it in <head>, before the stylesheets, as a plain (blocking) script: it sets
 *   <html data-color-scheme="light|dark" data-theme-choice="system|light|dark" data-prompter="dark|theme">
 * before the first paint, so a light window never flashes dark (and the other way round).
 *
 * The choice is Preferences → Appearance → Theme (prefs.theme: "system" (default) | "light" | "dark") and
 * "Prompter always dark" (prefs.prompterAlwaysDark, default off — the prompter follows the theme; on: the prompter is read on camera / through beam-splitter
 * glass, where light text on black is the readable one and a white page lights up your face and the glass).
 * It is read from the Studio's prefs cache (localStorage "khordegir_studio_prefs"); System follows the OS
 * (prefers-color-scheme) live — switching the OS theme updates every open window at once, no reload. In the desktop
 * app the OS theme is Electron's nativeTheme, which main.js sets from the same choice (khordegirDesktop.setTheme).
 *
 *   KhordegirTheme.set({ theme, prompterDark })   apply (and tell the desktop app); the Studio saves the prefs
 *   KhordegirTheme.choice() / .effective()        "system|light|dark" / "light|dark"
 *   KhordegirTheme.token("--k-text")              a token's current value (for a <canvas>: timeline.js)
 *   addEventListener("khordegir:theme", (e) => e.detail.effective)   after every change
 */
(function (root) {
  "use strict";
  const LS = "khordegir_studio_prefs";
  const doc = root.document.documentElement;
  const mq = root.matchMedia ? root.matchMedia("(prefers-color-scheme: light)") : null;
  const norm = (t) => (t === "light" || t === "dark" ? t : "system");
  let cur = { theme: "system", prompterDark: false };

  function stored() {
    try {
      const p = JSON.parse(root.localStorage.getItem(LS) || "{}") || {};
      return { theme: norm(p.theme), prompterDark: p.prompterAlwaysDark === true };
    } catch (_) { return { theme: "system", prompterDark: false }; }
  }
  const effective = () => (cur.theme === "system" ? (mq && mq.matches ? "light" : "dark") : cur.theme);

  function paint() {
    const eff = effective();
    const changed = doc.dataset.colorScheme !== eff || doc.dataset.themeChoice !== cur.theme;
    doc.dataset.colorScheme = eff;
    doc.dataset.themeChoice = cur.theme;
    doc.dataset.prompter = cur.prompterDark ? "dark" : "theme";
    const meta = root.document.querySelector('meta[name="color-scheme"]');
    if (meta) meta.content = eff;
    if (changed) {
      try { root.dispatchEvent(new CustomEvent("khordegir:theme", { detail: { effective: eff, choice: cur.theme, prompterDark: cur.prompterDark } })); } catch (_) {}
    }
    return eff;
  }

  let sentDesk = "";
  function tellDesktop() {
    const d = root.khordegirDesktop;
    if (!d || typeof d.setTheme !== "function" || sentDesk === cur.theme) return;
    sentDesk = cur.theme;
    try { const r = d.setTheme(cur.theme); if (r && r.catch) r.catch(() => {}); } catch (_) {}
  }

  function set(o) {
    o = o || {};
    if ("theme" in o) cur.theme = norm(o.theme);
    if ("prompterDark" in o) cur.prompterDark = o.prompterDark === true;
    tellDesktop();
    return paint();
  }

  function token(name) {
    try { return getComputedStyle(doc).getPropertyValue(name).trim(); } catch (_) { return ""; }
  }

  cur = stored();
  paint();
  // the OS theme changed: System follows it at once
  if (mq) {
    const on = () => { if (cur.theme === "system") paint(); };
    if (mq.addEventListener) mq.addEventListener("change", on); else if (mq.addListener) mq.addListener(on);
  }
  // another window of the Studio saved a new choice (Preferences in the main window → the prompter / job windows)
  root.addEventListener("storage", (e) => { if (e.key === LS) { cur = stored(); paint(); } });
  // the desktop app is told only by set() (the Studio calls it with the saved prefs from the server), never from
  // the cache here: a new port of the Studio server starts with an empty cache, and that must not reset the choice

  root.KhordegirTheme = { set, choice: () => cur.theme, prompterDark: () => cur.prompterDark, effective, token, refresh: () => { cur = stored(); return paint(); } };
})(window);
