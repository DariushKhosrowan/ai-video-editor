"use strict";
/* Automatic bug reports → GitHub Issues.

   Every uncaught exception, unhandled rejection, crashed renderer and page error report in the desktop app becomes ONE
   GitHub issue per distinct bug (label "auto-crash"), deduplicated by a signature of the error's message + top stack
   frames. A repeat of a known bug adds a comment ("seen again", at most once per 6 h per machine) instead of a new
   issue. A bug that comes back after its issue was closed opens a new issue that links the old one ("regression").

   The repo's KNOWN-BUGS.md is regenerated from the open auto-crash issues by .github/workflows/known-bugs.yml, and
   AGENTS.md tells every developer and AI agent to read it before starting work.

   Reports are written to <userData>/crash-reports/pending/*.json first and sent when a token is available, so nothing
   is lost offline or without a token; they are retried on the next start.

   Token (needs "Issues: read and write" on this repo), first one found:
     1. env KHORDEGIR_GITHUB_TOKEN
     2. the file <userData>/github-token            (chmod 600; one line)
     3. `gh auth token`                              (GitHub CLI, if signed in)
   Turn reporting off: env KHORDEGIR_CRASH_REPORT=0, or "crashReport": false in config.json.
   Privacy: the home directory and user name are replaced by "~" / "<user>" in every report. */

const fs = require("fs");
const os = require("os");
const path = require("path");
const crypto = require("crypto");
const { execFile } = require("child_process");

const DEFAULT_REPO = "DariushKhosrowan/ai-video-editor";
const LABEL = "auto-crash";
const REPEAT_COMMENT_MS = 6 * 60 * 60 * 1000;
const MAX_PENDING = 50;

// ---------------------------------------------------------------- pure helpers (tested)
function scrub(text, home = os.homedir(), user = safeUser()) {
  let s = String(text == null ? "" : text);
  if (home && home.length > 1) s = s.split(home).join("~");
  if (user && user.length > 2) s = s.replace(new RegExp(`\\b${user.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")}\\b`, "g"), "<user>");
  return s.replace(/\b(gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})\b/g, "<token>");
}
function safeUser() { try { return os.userInfo().username; } catch (_) { return ""; } }

/** Stable id of a bug: error name + message without volatile parts + the top 5 frames' function + file basename. */
function signature(kind, message, stack) {
  const msg = String(message || "").split("\n")[0]
    .replace(/0x[0-9a-f]+/gi, "<hex>").replace(/\d+/g, "<n>").replace(/(["'`]).*?\1/g, "<s>").slice(0, 200);
  const frames = String(stack || "").split("\n").filter((l) => /^\s*at /.test(l)).slice(0, 5).map((l) => {
    const m = l.match(/at (?:(.+?) \()?(.*?)(?::\d+)?(?::\d+)?\)?\s*$/);
    return m ? `${(m[1] || "").trim()}@${path.basename(m[2] || "")}` : l.trim();
  });
  return crypto.createHash("sha1").update([kind, msg, ...frames].join("|")).digest("hex").slice(0, 12);
}

function normalise(kind, error, extra = {}) {
  let message, stack;
  if (error instanceof Error || (error && typeof error === "object" && "message" in error)) {
    message = `${error.name || "Error"}: ${error.message}`; stack = String(error.stack || message);
  } else {
    const t = String(error == null ? "(no details)" : error);
    message = t.split("\n").find((l) => l.trim()) || t; stack = t;
  }
  message = scrub(message).slice(0, 500); stack = scrub(stack).slice(0, 12000);
  return { kind, message, stack, sig: signature(kind, message, stack), extra };
}

function issueTitle(r) { return `[auto-crash] ${r.kind}: ${r.message.replace(/\s+/g, " ").slice(0, 150)}`; }

function issueBody(r, env, regressionOf) {
  return [
    `<!-- crash-sig: ${r.sig} -->`,
    "Filed automatically by the desktop app's crash reporter (`desktop/lib/crashreport.js`).",
    regressionOf ? `\n**Regression:** the same signature was reported in #${regressionOf}, which is closed — the fix did not hold.\n` : "",
    `**Kind:** \`${r.kind}\`  `,
    `**Signature:** \`crash-sig: ${r.sig}\`  `,
    `**First seen:** ${r.time}  `,
    `**App:** v${env.version} · ${env.commit ? "commit `" + env.commit + "` · " : ""}${env.packaged ? "packaged" : "dev checkout"}  `,
    `**System:** ${env.platform} ${env.arch} · Electron ${env.electron || "?"} · Node ${env.node}`,
    "",
    "```",
    r.stack,
    "```",
    r.extra && Object.keys(r.extra).length ? "\n<details><summary>Context</summary>\n\n```json\n" + scrub(JSON.stringify(r.extra, null, 1)).slice(0, 4000) + "\n```\n</details>" : "",
    "",
    "---",
    "**To fix:** reproduce, fix, add a test that fails without the fix, and reference this issue in the commit (`Fixes #<n>`). ",
    "Remove the `auto-crash` label only if it is not a bug in this repo (then close as not planned).",
  ].join("\n");
}

// ---------------------------------------------------------------- reporter
class CrashReporter {
  constructor({ dir, repo = DEFAULT_REPO, log = () => {}, env = {}, enabled = true, tokenFile, fetchImpl, ghToken } = {}) {
    this.dir = dir; this.repo = repo; this.log = log; this.env = env; this.enabled = enabled;
    this.tokenFile = tokenFile; this.fetch = fetchImpl || (typeof fetch === "function" ? fetch : null);
    this.ghToken = ghToken || ghCliToken;
    this.flushing = null; this.seen = new Map();
  }
  get pendingDir() { return path.join(this.dir, "pending"); }
  get sentFile() { return path.join(this.dir, "sent.json"); }

  /** Record a bug. Never throws. Returns the signature (or "" when skipped). */
  report(kind, error, extra) {
    try {
      if (!this.enabled) return "";
      const r = normalise(kind, error, extra);
      r.time = new Date().toISOString();
      // the same bug firing in a loop: write it once per minute per run
      const last = this.seen.get(r.sig) || 0;
      if (Date.now() - last < 60000) return r.sig;
      this.seen.set(r.sig, Date.now());
      fs.mkdirSync(this.pendingDir, { recursive: true });
      fs.writeFileSync(path.join(this.pendingDir, `${Date.now()}-${r.sig}.json`), JSON.stringify(r));
      fs.appendFileSync(path.join(this.dir, "crashes.log"), `${r.time} ${r.sig} ${r.kind} ${r.message}\n`);
      this._trim();
      this.flush().catch(() => {});
      return r.sig;
    } catch (e) { try { this.log(`crash report: could not record (${e.message})`); } catch (_) {} return ""; }
  }

  _trim() {
    const files = fs.readdirSync(this.pendingDir).filter((f) => f.endsWith(".json")).sort();
    for (const f of files.slice(0, Math.max(0, files.length - MAX_PENDING))) { try { fs.unlinkSync(path.join(this.pendingDir, f)); } catch (_) {} }
  }

  async token() {
    if (process.env.KHORDEGIR_GITHUB_TOKEN) return process.env.KHORDEGIR_GITHUB_TOKEN.trim();
    try { const t = fs.readFileSync(this.tokenFile || path.join(this.dir, "..", "github-token"), "utf8").trim(); if (t) return t; } catch (_) {}
    try { return (await this.ghToken()) || ""; } catch (_) { return ""; }
  }

  /** Send every pending report. Safe to call any time; concurrent calls share one run. */
  flush() {
    if (!this.flushing) this.flushing = this._flush().finally(() => { this.flushing = null; });
    return this.flushing;
  }

  async _flush() {
    if (!this.enabled || !this.fetch) return { sent: 0 };
    let files = [];
    try { files = fs.readdirSync(this.pendingDir).filter((f) => f.endsWith(".json")).sort(); } catch (_) { return { sent: 0 }; }
    if (!files.length) return { sent: 0 };
    const token = await this.token();
    if (!token) { this.log(`crash report: ${files.length} report(s) kept in ${this.pendingDir} — no GitHub token (see desktop/lib/crashreport.js)`); return { sent: 0, waiting: files.length }; }
    const sent = this._readSent();
    let n = 0;
    for (const f of files) {
      const file = path.join(this.pendingDir, f);
      let r; try { r = JSON.parse(fs.readFileSync(file, "utf8")); } catch (_) { try { fs.unlinkSync(file); } catch (_) {} continue; }
      try {
        await this._send(r, token, sent);
        fs.unlinkSync(file); n += 1;
      } catch (e) {
        this.log(`crash report: send failed (${e.message}) — will retry`);
        if (e.status === 401 || e.status === 403 || e.status === 404) break;
      }
    }
    this._writeSent(sent);
    return { sent: n };
  }

  async _api(token, method, url, body) {
    const res = await this.fetch(`https://api.github.com${url}`, {
      method, headers: { Authorization: `Bearer ${token}`, Accept: "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28", "User-Agent": "khordegir-studio-crash-reporter", ...(body ? { "Content-Type": "application/json" } : {}) },
      body: body ? JSON.stringify(body) : undefined,
    });
    if (!res.ok) { const e = new Error(`GitHub ${method} ${url.split("?")[0]} → ${res.status}`); e.status = res.status; throw e; }
    return res.status === 204 ? null : res.json();
  }

  async _find(token, sig) {
    const q = encodeURIComponent(`repo:${this.repo} is:issue label:${LABEL} "crash-sig: ${sig}" in:body`);
    const r = await this._api(token, "GET", `/search/issues?q=${q}&sort=created&order=desc&per_page=10`);
    const items = (r && r.items) || [];
    return { open: items.find((i) => i.state === "open"), closed: items.find((i) => i.state === "closed") };
  }

  async _send(r, token, sent) {
    let { open, closed } = await this._find(token, r.sig);
    const mine = sent[r.sig] || {};
    // GitHub's search index lags ~1 min: an issue this machine just filed counts as open
    if (!open && mine.issue && Date.now() - (mine.filed || 0) < 15 * 60 * 1000) open = { number: mine.issue };
    if (open) {
      const last = mine.at || 0;
      if (Date.now() - last > REPEAT_COMMENT_MS) {
        await this._api(token, "POST", `/repos/${this.repo}/issues/${open.number}/comments`, { body: `Seen again ${r.time} on v${this.env.version}${this.env.commit ? " (`" + this.env.commit + "`)" : ""} · ${this.env.platform}.\n\n<details><summary>Stack</summary>\n\n\`\`\`\n${r.stack.slice(0, 4000)}\n\`\`\`\n</details>` });
        sent[r.sig] = Object.assign({}, mine, { at: Date.now(), issue: open.number });
      }
      return open.number;
    }
    const issue = await this._api(token, "POST", `/repos/${this.repo}/issues`, { title: issueTitle(r), body: issueBody(r, this.env, closed && closed.number), labels: [LABEL, "bug"] });
    sent[r.sig] = { at: Date.now(), filed: Date.now(), issue: issue.number };
    this.log(`crash report: filed ${this.repo}#${issue.number} (${r.sig})`);
    return issue.number;
  }

  _readSent() { try { return JSON.parse(fs.readFileSync(this.sentFile, "utf8")); } catch (_) { return {}; } }
  _writeSent(s) { try { fs.mkdirSync(this.dir, { recursive: true }); fs.writeFileSync(this.sentFile, JSON.stringify(s)); } catch (_) {} }
}

function ghCliToken() {
  return new Promise((resolve) => execFile("gh", ["auth", "token"], { timeout: 5000 }, (e, out) => resolve(e ? "" : String(out).trim())));
}

function gitCommit(root) {
  try {
    const head = fs.readFileSync(path.join(root, ".git", "HEAD"), "utf8").trim();
    if (!head.startsWith("ref:")) return head.slice(0, 10);
    return fs.readFileSync(path.join(root, ".git", head.slice(5).trim()), "utf8").trim().slice(0, 10);
  } catch (_) { return ""; }
}

module.exports = { CrashReporter, signature, normalise, scrub, issueTitle, issueBody, gitCommit, LABEL, DEFAULT_REPO };
