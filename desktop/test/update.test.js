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
