// The "write EIO" crash (NativeRecorder.stop → log → process.stdout.write on a terminal that was gone): a broken
// stdout/stderr must turn echo off, never throw, never reach uncaughtException.
const test = require("node:test");
const assert = require("node:assert");
const { Writable } = require("node:stream");
const safeio = require("../lib/safeio");

function brokenStream(code = "EIO") {
  return new Writable({ write(_c, _e, cb) { const e = new Error(`write ${code}`); e.code = code; e.syscall = "write"; cb(e); } });
}

test("a terminal that fails with EIO does not throw and turns echo off", async () => {
  safeio._reset();
  const told = [];
  const stdout = brokenStream("EIO"), stderr = brokenStream("EPIPE");
  safeio.install({ streams: { stdout, stderr }, onBroken: (n, e) => told.push([n, e.code]) });
  let uncaught = null;
  const h = (e) => { uncaught = e; };
  process.once("uncaughtException", h);
  assert.doesNotThrow(() => { safeio.out("a\n"); safeio.err("b\n"); });
  await new Promise((r) => setTimeout(r, 30));
  process.removeListener("uncaughtException", h);
  assert.strictEqual(uncaught, null);
  assert.deepStrictEqual(told.sort(), [["stderr", "EPIPE"], ["stdout", "EIO"]]);
  assert.strictEqual(safeio.out("again\n"), false);  // echo stays off; the log file keeps everything
});

test("a destroyed stream is skipped, not written", () => {
  safeio._reset();
  const s = new Writable({ write(_c, _e, cb) { cb(); } }); s.destroy();
  safeio.install({ streams: { stdout: s, stderr: s } });
  assert.strictEqual(safeio.out("x"), false);
});

test("isBrokenPipe recognises EIO / EPIPE / EBADF and nothing else", () => {
  for (const c of ["EIO", "EPIPE", "EBADF"]) assert.ok(safeio.isBrokenPipe(Object.assign(new Error("write " + c), { code: c })));
  assert.ok(!safeio.isBrokenPipe(new TypeError("x is undefined")));
});
