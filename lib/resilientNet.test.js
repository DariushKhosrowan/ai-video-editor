import test from "node:test";
import assert from "node:assert/strict";
import { backoffDelay, isTransient, withRetry, proxyFor, settings } from "./resilientNet.js";

test("backoff grows exponentially with jitter and a cap", () => {
  for (let n = 1; n <= 8; n += 1) {
    const full = Math.min(60, 2 * 2 ** (n - 1));
    const d = backoffDelay(n, { base: 2, cap: 60, rng: () => 0.5 });
    assert.ok(d >= full * 0.5 && d <= full, `attempt ${n}: ${d}`);
  }
  assert.equal(backoffDelay(3, { base: 0 }), 0);
});

test("transient errors: drops, 429/5xx; not 400/401 or a user abort", () => {
  assert.ok(isTransient(Object.assign(new Error("socket hang up"), { code: "ECONNRESET" })));
  assert.ok(isTransient({ status: 503, message: "x" }));
  assert.ok(isTransient(new Error("fetch failed")));
  assert.ok(!isTransient({ status: 400, message: "bad request" }));
  assert.ok(!isTransient(Object.assign(new Error("aborted"), { name: "AbortError", userAbort: true })));
});

test("withRetry retries transient failures, stops on fatal ones, and resets on progress", async () => {
  let n = 0; const waits = [];
  const v = await withRetry(async () => { n += 1; if (n < 4) throw Object.assign(new Error("ETIMEDOUT"), { code: "ETIMEDOUT" }); return "ok"; },
    { attempts: 6, base: 1, sleep: async (ms) => waits.push(ms), onRetry: () => {} });
  assert.equal(v, "ok"); assert.equal(n, 4); assert.equal(waits.length, 3);
  await assert.rejects(withRetry(async () => { throw Object.assign(new Error("nope"), { status: 401 }); }, { sleep: async () => {} }), /nope/);
  let m = 0;
  await assert.rejects(withRetry(async () => { m += 1; throw new Error("network down"); }, { attempts: 3, base: 0, sleep: async () => {} }));
  assert.equal(m, 3);
  let k = 0;
  assert.equal(await withRetry(async () => { k += 1; if (k < 8) throw new Error("network"); return k; }, { attempts: 2, base: 0, progressed: () => true, sleep: async () => {} }), 8);
});

test("proxies from the environment, never for loopback, NO_PROXY honoured", () => {
  const env = { HTTPS_PROXY: "http://10.0.0.1:8080", HTTP_PROXY: "http://10.0.0.2:80", NO_PROXY: "example.org,.internal" };
  assert.equal(proxyFor("https://generativelanguage.googleapis.com/x", env), "http://10.0.0.1:8080");
  assert.equal(proxyFor("http://a.b/x", env), "http://10.0.0.2:80");
  assert.equal(proxyFor("http://127.0.0.1:3000/x", env), "");
  assert.equal(proxyFor("https://example.org/x", env), "");
  assert.equal(proxyFor("https://api.internal/x", env), "");
  assert.equal(proxyFor("https://x.y/", { ALL_PROXY: "http://p:1" }), "http://p:1");
  assert.equal(settings({ KHORDEGIR_NET_ATTEMPTS: "3" }).attempts, 3);
});
