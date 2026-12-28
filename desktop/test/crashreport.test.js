const test = require("node:test");
const assert = require("node:assert");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { CrashReporter, signature, scrub, normalise } = require("../lib/crashreport");

const stackA = "TypeError: x is undefined\n    at NativeRecorder.stop (/home/amir/p/desktop/lib/recorder.js:334:10)\n    at async foo (/home/amir/p/desktop/main.js:61:36)";
const stackB = stackA.replace(/:334:10/, ":340:2").replace("/home/amir/p", "/opt/app");

test("the same bug gets the same signature across lines, paths and machines", () => {
  assert.strictEqual(signature("main", "TypeError: x is undefined", stackA), signature("main", "TypeError: x is undefined", stackB));
  assert.notStrictEqual(signature("main", "TypeError: y is undefined", stackA), signature("main", "TypeError: x is undefined", stackA));
});

test("reports never carry the home folder, the user name or a token", () => {
  const s = scrub("at /home/amir/x.js amir ghp_abcdefghijklmnopqrstuvwxyz123456", "/home/amir", "amir");
  assert.ok(!/amir|ghp_/.test(s), s);
});

function fakeGitHub() {
  const calls = []; const issues = [];
  const fetchImpl = async (url, o) => {
    calls.push([o.method, url]);
    const u = new URL(url);
    const json = (b, status = 200) => ({ ok: status < 300, status, json: async () => b });
    if (u.pathname === "/search/issues") {
      const sig = /crash-sig: (\w+)/.exec(decodeURIComponent(u.search))[1];
      return json({ items: issues.filter((i) => i.body.includes(sig)) });
    }
    if (o.method === "POST" && /\/issues$/.test(u.pathname)) { const b = JSON.parse(o.body); const i = { number: issues.length + 1, state: "open", ...b }; issues.push(i); return json(i, 201); }
    if (o.method === "POST" && /\/comments$/.test(u.pathname)) return json({}, 201);
    return json({}, 404);
  };
  return { calls, issues, fetchImpl };
}

test("first report files an issue; a repeat comments instead of a duplicate; offline reports wait", async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "crash-"));
  const gh = fakeGitHub();
  const noToken = new CrashReporter({ dir, fetchImpl: gh.fetchImpl, tokenFile: path.join(dir, "none"), ghToken: async () => "", env: { version: "0.1.0" } });
  const err = Object.assign(new TypeError("x is undefined"), { stack: stackA });
  noToken.report("main-uncaught", err);
  await noToken.flush();
  assert.strictEqual(gh.issues.length, 0);
  assert.strictEqual(fs.readdirSync(path.join(dir, "pending")).length, 1);

  fs.writeFileSync(path.join(dir, "tok"), "t0ken\n");
  const r = new CrashReporter({ dir, fetchImpl: gh.fetchImpl, tokenFile: path.join(dir, "tok"), env: { version: "0.1.0" } });
  await r.flush();
  assert.strictEqual(gh.issues.length, 1);
  assert.ok(gh.issues[0].labels.includes("auto-crash"));
  assert.match(gh.issues[0].body, /crash-sig: [0-9a-f]{12}/);
  assert.strictEqual(fs.readdirSync(path.join(dir, "pending")).length, 0);

  r.seen.clear();
  r.report("main-uncaught", Object.assign(new TypeError("x is undefined"), { stack: stackB }));
  await r.flush();
  assert.strictEqual(gh.issues.length, 1, "a repeat must not open a second issue");
});

test("normalise accepts plain text (page error reports)", () => {
  const n = normalise("page-error", "Uncaught ReferenceError: foo is not defined\n  at bar (studio.js:1:2)");
  assert.match(n.message, /ReferenceError/);
});
