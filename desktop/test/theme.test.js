"use strict";
// Light / dark for the app's own windows (lib/theme.js): nativeTheme follows the choice, windows get the theme's colour
// (no flash), the choice is kept in config.json for the next launch, the OS switching repaints at once.
const test = require("node:test");
const assert = require("node:assert");
const { EventEmitter } = require("node:events");
const theme = require("../lib/theme");

function rig(cfg = {}, osDark = true) {
  const nt = new EventEmitter();
  nt.themeSource = "system";
  Object.defineProperty(nt, "shouldUseDarkColors", { get: () => (nt.themeSource === "system" ? osDark : nt.themeSource === "dark") });
  const painted = [];
  const win = { isDestroyed: () => false, setBackgroundColor: (c) => painted.push(c) };
  const BrowserWindow = { getAllWindows: () => [win] };
  const config = Object.assign({}, cfg), writes = [];
  const t = theme.install({ nativeTheme: nt, BrowserWindow, config, writeConfig: (c) => writes.push(Object.assign({}, c)) });
  return { nt, t, painted, config, writes, setOs: (d) => { osDark = d; nt.emit("updated"); } };
}

test("the saved choice is applied before the first window", () => {
  const r = rig({ theme: "light" }, true);
  assert.strictEqual(r.nt.themeSource, "light");
  assert.strictEqual(r.t.bg(), theme.COLORS.light.bg);
  assert.strictEqual(rig({}, true).t.bg(), theme.COLORS.dark.bg);          // System, OS dark
  assert.strictEqual(rig({}, false).t.bg(), theme.COLORS.light.bg);        // System, OS light
  assert.strictEqual(rig({ theme: "bogus" }, false).nt.themeSource, "system");
});

test("a new choice: nativeTheme, every window's colour, config.json", () => {
  const r = rig({}, true);
  const out = r.t.apply("light");
  assert.deepStrictEqual(out, { ok: true, theme: "light", effective: "light" });
  assert.strictEqual(r.nt.themeSource, "light");
  assert.deepStrictEqual(r.painted, [theme.COLORS.light.bg]);
  assert.strictEqual(r.config.theme, "light");
  assert.strictEqual(r.writes.length, 1);
  r.t.apply("light");                                                      // same again: no extra write
  assert.strictEqual(r.writes.length, 1);
  r.t.apply("system");
  assert.strictEqual(r.nt.themeSource, "system");
  assert.strictEqual(r.painted.pop(), theme.COLORS.dark.bg);
});

test("System: the OS switching repaints the windows at once", () => {
  const r = rig({ theme: "system" }, true);
  r.setOs(false);
  assert.strictEqual(r.painted.pop(), theme.COLORS.light.bg);
  r.setOs(true);
  assert.strictEqual(r.painted.pop(), theme.COLORS.dark.bg);
});

test("the splash page is drawn in the theme (and escapes its message)", () => {
  assert.match(theme.splashHtml("Opening <x>…", "light", true), /background:#f7f6f2/);
  assert.match(theme.splashHtml("Opening <x>…", "light", true), /Opening &lt;x&gt;…/);
  assert.match(theme.splashHtml("Starting", "system", true), /background:#0b0b0d/);
  assert.strictEqual(theme.effective("dark", false), "dark");
});
