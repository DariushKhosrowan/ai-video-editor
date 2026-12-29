"use strict";
/* Starts and stops the two local servers the app wraps:
   - the Studio (`python3 -m khordegir live <project>`): stage, prompter, recorder endpoints
   - the slide Editor (`server.js`, run with Electron's own Node — no system Node needed) — started on demand */
const fs = require("fs");
const net = require("net");
const path = require("path");
const http = require("http");
const { spawn } = require("child_process");

function freePort(preferred = 0) {
  return new Promise((resolve) => {
    const s = net.createServer();
    s.once("error", () => { if (preferred) freePort(0).then(resolve); else resolve(0); });
    s.listen(preferred, "127.0.0.1", () => { const p = s.address().port; s.close(() => resolve(p)); });
  });
}

function httpOk(url) {
  return new Promise((resolve) => {
    const req = http.get(url, { timeout: 1500 }, (res) => { res.resume(); resolve(res.statusCode >= 200 && res.statusCode < 400); });
    req.on("error", () => resolve(false));
    req.on("timeout", () => { req.destroy(); resolve(false); });
  });
}

async function waitFor(url, proc, ms) {
  const until = Date.now() + ms;
  while (Date.now() < until) {
    if (proc.exitCode !== null) return false;
    if (await httpOk(url)) return true;
    await new Promise((r) => setTimeout(r, 250));
  }
  return false;
}

function findPython(roots) {
  if (process.env.KHORDEGIR_PYTHON) return process.env.KHORDEGIR_PYTHON;
  for (const r of roots) {
    for (const rel of [".venv/bin/python3", ".venv/bin/python", "venv/bin/python3"]) {
      const p = path.join(r, rel);
      if (fs.existsSync(p)) return p;
    }
  }
  return "python3";
}

// a packaged app does not copy the servers' output to the terminal (main.js log()), so their error lines are echoed here
const ECHO_ERRORS = (() => { try { return !!require("electron").app.isPackaged; } catch (_) { return false; } })();

class ManagedProcess {
  constructor(name, log, onError) { this.name = name; this.log = log; this.onError = onError || null; this.proc = null; this.tail = ""; this.port = 0; }
  spawn(cmd, args, opts) {
    this.tail = "";
    this.proc = spawn(cmd, args, Object.assign({ stdio: ["ignore", "pipe", "pipe"] }, opts));
    const sink = (d) => {
      const s = String(d); this.tail = (this.tail + s).slice(-6000); this.log(`[${this.name}] ${s.trimEnd()}`);
      // the Studio's error reports ("[studio error] …" lines) always reach the terminal, also in a packaged app
      const errs = s.split("\n").filter((l) => l.startsWith("[studio error]"));
      if (errs.length && ECHO_ERRORS) require("./safeio").err(errs.join("\n") + "\n");  // never crashes on a gone terminal
      // the servers' error reports also go to the automatic bug reports (main.js reportBug → GitHub Issues)
      if (errs.length && this.onError) { try { this.onError(this.name, errs.join("\n")); } catch (_) {} }
    };
    this.proc.stdout.on("data", sink); this.proc.stderr.on("data", sink);
    this.proc.on("error", (e) => sink(`spawn error: ${e.message}\n`));
    this.proc.on("exit", (code, sig) => this.log(`[${this.name}] exited ${code ?? sig}`));
    return this.proc;
  }
  alive() { return !!(this.proc && this.proc.exitCode === null && !this.proc.killed); }
  stop() {
    const p = this.proc; this.proc = null;
    if (!p || p.exitCode !== null) return Promise.resolve();
    return new Promise((resolve) => {
      const t = setTimeout(() => { try { p.kill("SIGKILL"); } catch (_) {} resolve(); }, 3000);
      p.once("exit", () => { clearTimeout(t); resolve(); });
      try { p.kill("SIGTERM"); } catch (_) { clearTimeout(t); resolve(); }
    });
  }
}

class Servers {
  constructor({ studioRoot, repoRoot, log, lan = true, onError }) {
    this.studioRoot = studioRoot; this.repoRoot = repoRoot; this.log = log; this.lan = lan;
    this.studio = new ManagedProcess("studio", log, onError);
    this.editor = new ManagedProcess("editor", log, onError);
    this.python = findPython([repoRoot, studioRoot]);
  }

  get studioUrl() { return `http://127.0.0.1:${this.studio.port}`; }
  get editorUrl() { return `http://127.0.0.1:${this.editor.port}`; }

  async startStudio(projectDir) {
    await this.studio.stop();
    const port = await freePort(8765);
    this.studio.port = port;
    const env = Object.assign({}, process.env, { PYTHONUNBUFFERED: "1", PYTHONIOENCODING: "utf-8" });
    const proc = this.studio.spawn(this.python, ["-u", "-m", "khordegir", "live", projectDir, "--host", this.lan ? "0.0.0.0" : "127.0.0.1", "--port", String(port)],
      { cwd: this.studioRoot, env });
    const ok = await waitFor(`${this.studioUrl}/live/meta`, proc, 30000);
    if (!ok) {
      const tail = this.studio.tail.trim().split("\n").slice(-12).join("\n");
      await this.studio.stop();
      throw new Error(`The Studio server did not start (python: ${this.python}).\n\n${tail || "no output"}`);
    }
    return this.studioUrl;
  }

  editorAvailable() {
    return fs.existsSync(path.join(this.repoRoot, "server.js")) && fs.existsSync(path.join(this.repoRoot, "node_modules", "express"));
  }

  async startEditor() {
    if (this.editor.alive()) return this.editorUrl;
    if (!this.editorAvailable()) throw new Error("The slide editor needs its packages: run `npm install` in the repository folder once.");
    const port = await freePort(3000);
    this.editor.port = port;
    const env = Object.assign({}, process.env, { ELECTRON_RUN_AS_NODE: "1", PORT: String(port), HOST: "127.0.0.1" });
    const proc = this.editor.spawn(process.execPath, [path.join(this.repoRoot, "server.js")], { cwd: this.repoRoot, env });
    const ok = await waitFor(`${this.editorUrl}/api/health`, proc, 30000);
    if (!ok) { const tail = this.editor.tail.slice(-1500); await this.editor.stop(); throw new Error(`The editor did not start.\n\n${tail}`); }
    return this.editorUrl;
  }

  async stopAll() { await Promise.all([this.studio.stop(), this.editor.stop()]); }
}

module.exports = { Servers, freePort, findPython };
