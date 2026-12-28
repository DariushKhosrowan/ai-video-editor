// Structural guard for the "write EIO" crash: main-process code must not write to the terminal directly. Use
// require("./lib/safeio").out / .err, which survive a terminal that went away.
const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

const root = path.join(__dirname, "..");
const files = ["main.js", ...fs.readdirSync(path.join(root, "lib")).filter((f) => f.endsWith(".js") && f !== "safeio.js").map((f) => "lib/" + f)];
const RAW = /process\.(stdout|stderr)\.write\s*\(|\bconsole\.(log|error|warn|info|debug)\s*\(/;

for (const f of files) {
  test(`${f} writes to the terminal only through lib/safeio.js`, () => {
    const bad = fs.readFileSync(path.join(root, f), "utf8").split("\n")
      .map((l, i) => [i + 1, l]).filter(([, l]) => RAW.test(l.replace(/\/\/.*$/, "")));
    assert.deepStrictEqual(bad.map(([n, l]) => `${f}:${n}: ${l.trim()}`), []);
  });
}

test("main.js installs safeio before anything else can log", () => {
  const src = fs.readFileSync(path.join(root, "main.js"), "utf8");
  const at = src.indexOf("safeio.install(");
  assert.ok(at > 0 && at < src.indexOf('require("electron")'), "safeio.install() must run before Electron is loaded");
  assert.ok(/process\.on\("uncaughtException"/.test(src), "main.js must handle uncaught exceptions (log + report)");
});
