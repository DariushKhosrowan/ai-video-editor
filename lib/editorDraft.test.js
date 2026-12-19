// Editor autosave + crash recovery: the browser module (khordegir-studio/khordegir/editor/autosave.js), the server
// store (lib/editorDraft.js) and the HTTP endpoints of server.js (spawned on a free port with a temp videos folder).
import { describe, it } from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { spawn } from "node:child_process";
import { fileURLToPath } from "node:url";
import { createAutosave, hashText, recoveryQuestion, DRAFT_PREFIX } from "../khordegir-studio/khordegir/editor/autosave.js";
import { readDraft, writeDraft, clearDraft, draftPath } from "./editorDraft.js";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(__dirname, "..");

function memStorage() {
  const m = new Map();
  return { getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => m.set(k, String(v)), removeItem: (k) => m.delete(k), m };
}

function fakeClock() {
  let t = 1_700_000_000_000;
  const timers = [];
  return {
    now: () => t,
    setTimeout: (f, ms) => { const id = timers.length + 1; timers.push({ id, at: t + ms, f, done: false }); return id; },
    clearTimeout: (id) => { const x = timers.find((y) => y.id === id); if (x) x.done = true; },
    advance(ms) {
      t += ms;
      for (const x of timers) if (!x.done && x.at <= t) { x.done = true; x.f(); }
    },
  };
}

function fakeServer() {
  const store = new Map();
  const calls = [];
  const fetchImpl = async (url, opts = {}) => {
    const method = opts.method || "GET";
    calls.push(method + " " + url);
    if (method === "PUT") { store.set(url, JSON.parse(opts.body)); return { ok: true, json: async () => ({ ok: true }) }; }
    if (method === "DELETE") { store.delete(url); return { ok: true, json: async () => ({ ok: true }) }; }
    return { ok: true, json: async () => ({ draft: store.get(url) || null }) };
  };
  return { store, calls, fetchImpl };
}

describe("editor autosave (browser module)", () => {
  it("keeps every edit locally at once and on the server debounced (max wait in a burst)", async () => {
    const clk = fakeClock(), st = memStorage(), srv = fakeServer();
    const a = createAutosave({ fetch: srv.fetchImpl, storage: st, delay: 1000, maxWait: 3000, now: clk.now, setTimeout: clk.setTimeout, clearTimeout: clk.clearTimeout });
    a.start("my-video", "base1");
    for (let i = 0; i < 10; i++) { a.changed({ title: "t" + i, slides: [{ say: String(i) }] }, 0); clk.advance(400); }
    // local copy is always the latest
    assert.equal(JSON.parse(st.getItem(DRAFT_PREFIX + "my-video")).data.title, "t9");
    await new Promise((r) => setImmediate(r));
    const puts = srv.calls.filter((c) => c.startsWith("PUT"));
    assert.ok(puts.length >= 1 && puts.length <= 2, "a burst of edits is not one PUT per keystroke: " + puts.length);
    clk.advance(1000);
    await new Promise((r) => setImmediate(r));
    assert.equal(srv.store.get("/api/projects/my-video/draft").data.title, "t9");
  });

  it("offers the newest draft that differs from video.yaml, and nothing when identical", async () => {
    const clk = fakeClock(), st = memStorage(), srv = fakeServer();
    const a = createAutosave({ fetch: srv.fetchImpl, storage: st, now: clk.now, setTimeout: clk.setTimeout, clearTimeout: clk.clearTimeout });
    a.start("v", "b1");
    const saved = { title: "saved", slides: [{ say: "a" }] };
    a.changed({ title: "edited", slides: [{ say: "b" }] }, 0);
    await a.flush();
    clk.advance(5000);
    a.changed({ title: "edited later (server down)", slides: [{ say: "c" }] }, 0); // only the local copy got this one
    a.cancel();
    const b = createAutosave({ fetch: srv.fetchImpl, storage: st, now: clk.now });
    b.start("v", "b1");
    const d = await b.find(saved, "b1");
    assert.equal(d.data.title, "edited later (server down)");
    assert.equal(d.from, "browser");
    assert.equal(d.stale, false);
    assert.match(recoveryQuestion(d, "en", clk.now()), /^Restore unsaved changes from .+\?$/);
    const d2 = await b.find(saved, "b2-other-yaml");
    assert.equal(d2.stale, true);
    assert.match(recoveryQuestion(d2, "en"), /saved elsewhere since/);
    // identical to video.yaml: nothing to restore, both copies cleared
    const none = await b.find(d.data, "b1");
    assert.equal(none, null);
    assert.equal(st.getItem(DRAFT_PREFIX + "v"), null);
    assert.equal(srv.store.size, 0);
  });

  it("Save/Discard forgets both copies; a draft of another project is never offered", async () => {
    const st = memStorage(), srv = fakeServer();
    const a = createAutosave({ fetch: srv.fetchImpl, storage: st });
    a.start("one", "x");
    a.changed({ slides: [] }, 0);
    await a.flush();
    await a.clear();
    assert.equal(st.getItem(DRAFT_PREFIX + "one"), null);
    assert.equal(srv.store.size, 0);
    st.setItem(DRAFT_PREFIX + "two", JSON.stringify({ project: "other", savedAt: 9, data: { slides: [1] } }));
    a.start("two", "x");
    assert.equal(await a.find({ slides: [] }, "x"), null);
    assert.equal(hashText("abc"), hashText("abc"));
    assert.notEqual(hashText("abc"), hashText("abd"));
  });

  it("a closing tab hands the last unsent draft to sendBeacon", () => {
    const sent = [];
    const a = createAutosave({ fetch: async () => ({ ok: true }), storage: memStorage(), delay: 99999, maxWait: 99999 });
    a.start("v", "b");
    a.changed({ slides: [{ say: "late edit" }] }, 0);
    assert.equal(a.beacon((u, blob) => { sent.push([u, blob]); return true; }), true);
    assert.equal(sent[0][0], "/api/projects/v/draft");
    assert.equal(a.pending, null);
  });
});

describe("editor draft store (server)", () => {
  it("writes atomically, keeps a .bak, never lets an older draft overwrite a newer one, clears", () => {
    const dir = fs.mkdtempSync(path.join(os.tmpdir(), "kh-draft-"));
    assert.equal(readDraft(dir), null);
    writeDraft(dir, { savedAt: 10, data: { slides: [{ say: "a" }] } });
    writeDraft(dir, { savedAt: 20, data: { slides: [{ say: "b" }] } });
    assert.equal(readDraft(dir).data.slides[0].say, "b");
    writeDraft(dir, { savedAt: 15, data: { slides: [{ say: "late beacon" }] } });
    assert.equal(readDraft(dir).data.slides[0].say, "b");
    fs.writeFileSync(draftPath(dir), "{ half-writ"); // a torn file (old file system, power cut): the .bak answers
    assert.equal(readDraft(dir).data.slides[0].say, "a");
    assert.throws(() => writeDraft(dir, { data: { nope: 1 } }));
    assert.deepEqual(fs.readdirSync(path.dirname(draftPath(dir))).filter((f) => f.endsWith(".tmp")), []);
    clearDraft(dir);
    assert.equal(readDraft(dir), null);
  });
});

let haveExpress = true;
try { await import("express"); } catch { haveExpress = false; }

describe("server.js draft endpoints", { skip: !haveExpress && "express not installed" }, () => {
  it("GET/PUT/POST(beacon)/DELETE, and saving video.yaml clears the draft", async () => {
    const videos = fs.mkdtempSync(path.join(os.tmpdir(), "kh-videos-"));
    const proj = path.join(videos, "demo");
    fs.mkdirSync(proj);
    const yamlText = "title: Demo\nslides:\n  - template: title\n    say: hello\n";
    fs.writeFileSync(path.join(proj, "video.yaml"), yamlText);
    const port = 20000 + Math.floor(Math.random() * 20000);
    const child = spawn(process.execPath, [path.join(ROOT, "server.js")], {
      env: Object.assign({}, process.env, { PORT: String(port), HOST: "127.0.0.1", VIDEOS_ROOT: videos }), stdio: ["ignore", "pipe", "pipe"],
    });
    try {
      const base = `http://127.0.0.1:${port}`;
      for (let i = 0; i < 100; i++) {
        try { if ((await fetch(base + "/api/health")).ok) break; } catch { /* starting */ }
        await new Promise((r) => setTimeout(r, 100));
      }
      const p = await (await fetch(base + "/api/projects/demo")).json();
      assert.equal(p.base, hashText(yamlText));
      let g = await (await fetch(base + "/api/projects/demo/draft")).json();
      assert.equal(g.draft, null);
      const draft = { v: 1, project: "demo", base: p.base, savedAt: 100, activeIndex: 0, data: { title: "Demo", slides: [{ template: "title", say: "edited" }] } };
      assert.ok((await fetch(base + "/api/projects/demo/draft", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(draft) })).ok);
      g = await (await fetch(base + "/api/projects/demo/draft")).json();
      assert.equal(g.draft.data.slides[0].say, "edited");
      // the beacon form (text/plain POST)
      const later = Object.assign({}, draft, { savedAt: 200, data: { title: "Demo", slides: [{ template: "title", say: "closing tab" }] } });
      assert.ok((await fetch(base + "/api/projects/demo/draft", { method: "POST", headers: { "Content-Type": "text/plain" }, body: JSON.stringify(later) })).ok);
      g = await (await fetch(base + "/api/projects/demo/draft")).json();
      assert.equal(g.draft.data.slides[0].say, "closing tab");
      assert.equal((await fetch(base + "/api/projects/demo/draft", { method: "PUT", headers: { "Content-Type": "application/json" }, body: "{\"data\":{}}" })).status, 400);
      // Save → draft gone
      const sv = await fetch(base + "/api/projects/demo", { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify(later.data) });
      assert.ok(sv.ok);
      g = await (await fetch(base + "/api/projects/demo/draft")).json();
      assert.equal(g.draft, null);
      assert.ok((await fetch(base + "/api/projects/demo/draft", { method: "DELETE" })).ok);
      assert.equal((await fetch(base + "/api/projects/..%2Fx/draft")).status >= 400, true);
    } finally {
      const gone = new Promise((r) => child.once("exit", r));
      child.kill();
      await gone;
    }
  });
});
