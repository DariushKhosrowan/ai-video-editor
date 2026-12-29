// main.js must at least parse: a merge once left `const themeLib` declared twice and the app would not start.
const test = require("node:test");
const assert = require("node:assert");
const { execFileSync } = require("node:child_process");
const fs = require("node:fs");
const path = require("node:path");

for (const f of ["main.js", "preload.js", "preload-jobs.js", ...fs.readdirSync(path.join(__dirname, "..", "lib")).filter((x) => x.endsWith(".js")).map((x) => "lib/" + x)]) {
  test(`${f} parses`, () => { execFileSync(process.execPath, ["--check", path.join(__dirname, "..", f)]); });
}

test("main.js declares each top-level name once", () => {
  const src = fs.readFileSync(path.join(__dirname, "..", "main.js"), "utf8");
  const names = [...src.matchAll(/^(?:const|let|var|function)\s+([A-Za-z_$][\w$]*)/gm)].map((m) => m[1]);
  const dup = names.filter((n, i) => names.indexOf(n) !== i);
  assert.deepStrictEqual(dup, []);
});
