/**
 * Resilient networking for the Node side of Khordegir Studio — the JS twin of khordegir/net.py
 * (khordegir-studio/docs/weak-internet.md). For a weak, filtered line behind a VPN, often while the same line uploads
 * a video: slow is not dead, drops and stalls are retried with exponential backoff + jitter, only idempotent work is
 * retried, proxies come from the environment.
 *
 *   withRetry(fn, { attempts, base, cap, retryable, onRetry, signal })  → fn(attempt) until it succeeds
 *   backoffDelay(attempt, { base, cap, rng })                           → seconds to wait (equal jitter)
 *   isTransient(err)                                                     → worth trying again?
 *   proxyFor(url, env)                                                   → the proxy URL for a request ("" = direct)
 *   settings(env)                                                        → attempts / backoff / stall from the env
 */

const RETRY_STATUS = new Set([408, 425, 429, 500, 502, 503, 504, 520, 521, 522, 523, 524]);
const TRANSIENT_WORDS = ["timed out", "timeout", "etimedout", "econnaborted", "enotfound", "und_err", "temporarily", "econnreset", "econnrefused", "enetunreach", "ehostunreach",
  "epipe", "eai_again", "socket hang up", "network", "fetch failed", "connection", "unavailable", "deadline", "aborted",
  "502", "503", "504", "rate limit", "resource_exhausted", "overloaded", "proxy"];

export function settings(env = process.env) {
  const num = (k, d) => (env[k] !== undefined && env[k] !== "" && Number.isFinite(+env[k]) ? +env[k] : d);
  return {
    attempts: num("KHORDEGIR_NET_ATTEMPTS", 6),
    base: num("KHORDEGIR_NET_BACKOFF", 2),
    cap: num("KHORDEGIR_NET_BACKOFF_CAP", 60),
    stallSecs: num("KHORDEGIR_NET_STALL", 120),
  };
}

export function backoffDelay(attempt, { base = 2, cap = 60, rng = Math.random } = {}) {
  if (base <= 0) return 0;
  const full = Math.min(cap, base * 2 ** Math.max(0, attempt - 1));
  return Math.round(full * (0.5 + 0.5 * rng()) * 100) / 100;
}

export function isTransient(err) {
  if (!err) return false;
  if (err.name === "AbortError" && err.userAbort) return false;
  const status = err.status || err.code || (err.response && err.response.status);
  if (typeof status === "number") return RETRY_STATUS.has(status);
  const msg = `${err.code || ""} ${err.message || err}`.toLowerCase();
  return TRANSIENT_WORDS.some((w) => msg.includes(w));
}

const sleep = (ms, signal) => new Promise((resolve, reject) => {
  const t = setTimeout(resolve, ms);
  if (signal) signal.addEventListener("abort", () => { clearTimeout(t); const e = new Error("aborted"); e.name = "AbortError"; e.userAbort = true; reject(e); }, { once: true });
});

/** Run fn(attempt) until it succeeds; a transient failure waits (backoff + jitter) and tries again, up to `attempts`.
 *  `progressed()` returning true starts the count again (it moved forward). The last error is thrown. */
export async function withRetry(fn, opts = {}) {
  const s = settings();
  const attempts = opts.attempts ?? s.attempts;
  const base = opts.base ?? s.base, cap = opts.cap ?? s.cap;
  const retryable = opts.retryable || isTransient;
  let n = 0;
  for (;;) {
    n += 1;
    try {
      return await fn(n);
    } catch (e) {
      if ((opts.signal && opts.signal.aborted) || !retryable(e)) throw e;
      if (opts.progressed && opts.progressed()) n = 0;
      if (n >= attempts) throw e;
      const w = backoffDelay(Math.max(1, n), { base, cap, rng: opts.rng });
      if (opts.onRetry) opts.onRetry({ attempt: Math.max(1, n) + 1, attempts, wait: w, error: e });
      await (opts.sleep ? opts.sleep(w * 1000) : sleep(w * 1000, opts.signal));
    }
  }
}

function bypass(host, noProxy) {
  if (!noProxy) return false;
  return noProxy.split(",").map((x) => x.trim().toLowerCase()).filter(Boolean)
    .some((p) => p === "*" || host === p.replace(/^\./, "") || host.endsWith(p.startsWith(".") ? p : "." + p));
}

/** The proxy a request to `url` should use: HTTPS_PROXY / HTTP_PROXY / ALL_PROXY (NO_PROXY honoured), never for
 *  loopback; "" = go direct. */
export function proxyFor(url, env = process.env) {
  let u;
  try { u = new URL(url); } catch (_) { return ""; }
  const host = u.hostname.toLowerCase();
  if (host === "localhost" || host === "::1" || host === "[::1]" || host.startsWith("127.")) return "";
  if (bypass(host, env.NO_PROXY || env.no_proxy)) return "";
  const pick = u.protocol === "https:" ? (env.HTTPS_PROXY || env.https_proxy) : (env.HTTP_PROXY || env.http_proxy);
  return pick || env.ALL_PROXY || env.all_proxy || "";
}

export default { settings, backoffDelay, isTransient, withRetry, proxyFor };
