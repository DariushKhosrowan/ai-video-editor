"use strict";
// Camera-close prompter, desktop side (lib/camclose.js): native menu bar hidden + full screen while the strip is shown,
// and exactly the previous window state back afterwards.
const test = require("node:test");
const assert = require("node:assert");
const { CamClose } = require("../lib/camclose");

function fakeWin(s = {}) {
  const st = Object.assign({ full: false, menu: true, autoHide: false, destroyed: false }, s), calls = [];
  return {
    st, calls,
    isDestroyed: () => st.destroyed,
    isFullScreen: () => st.full, setFullScreen: (v) => { calls.push(["full", v]); st.full = v; },
    isMenuBarVisible: () => st.menu, setMenuBarVisibility: (v) => { calls.push(["menu", v]); st.menu = v; },
    isMenuBarAutoHide: () => st.autoHide, setAutoHideMenuBar: (v) => { calls.push(["autoHide", v]); st.autoHide = v; },
  };
}

test("on: menu bar hidden + full screen; off: everything back", () => {
  const w = fakeWin(), cc = new CamClose();
  assert.deepStrictEqual(cc.apply(w, true, { fullscreen: true }), { ok: true, on: true, fullscreen: true });
  assert.strictEqual(w.st.menu, false); assert.strictEqual(w.st.autoHide, true); assert.strictEqual(w.st.full, true);
  assert.ok(cc.on);
  assert.deepStrictEqual(cc.apply(w, false), { ok: true, on: false, fullscreen: false });
  assert.deepStrictEqual([w.st.menu, w.st.autoHide, w.st.full], [true, false, false]);
  assert.ok(!cc.on);
});

test("already full screen before: stays full screen after", () => {
  const w = fakeWin({ full: true, menu: false, autoHide: true }), cc = new CamClose();
  cc.apply(w, true);
  assert.ok(!w.calls.some((c) => c[0] === "full"));
  cc.apply(w, false);
  assert.strictEqual(w.st.full, true);
});

test("fullscreen: false only hides the menu bar; switching it off mid-way leaves full screen it made", () => {
  const w = fakeWin(), cc = new CamClose();
  cc.apply(w, true, { fullscreen: false });
  assert.deepStrictEqual([w.st.menu, w.st.full], [false, false]);
  cc.apply(w, true, { fullscreen: true });
  assert.strictEqual(w.st.full, true);
  cc.apply(w, true, { fullscreen: false });
  assert.strictEqual(w.st.full, false);
  cc.apply(w, false);
  assert.deepStrictEqual([w.st.menu, w.st.autoHide, w.st.full], [true, false, false]);
});

test("a second on keeps the first saved state; off twice is harmless; no window → error", () => {
  const w = fakeWin(), cc = new CamClose();
  cc.apply(w, true); cc.apply(w, true);
  cc.apply(w, false); cc.apply(w, false);
  assert.deepStrictEqual([w.st.menu, w.st.full], [true, false]);
  assert.strictEqual(cc.apply(null, true).ok, false);
  assert.strictEqual(cc.apply(fakeWin({ destroyed: true }), true).ok, false);
});

test("main.js wires it (IPC + reload restore) and preload exposes camClose", () => {
  const fs = require("node:fs"), path = require("node:path");
  const main = fs.readFileSync(path.join(__dirname, "..", "main.js"), "utf8");
  const pre = fs.readFileSync(path.join(__dirname, "..", "preload.js"), "utf8");
  assert.match(main, /ipcMain\.handle\("kd:camclose"/);
  assert.match(main, /camClose\.apply\(mainWin, false\)/);
  assert.match(pre, /camClose: \(on, opts\) => ipcRenderer\.invoke\("kd:camclose"/);
});
