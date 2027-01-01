/**
 * Khordegir Studio — Zero-Dependency Headless Chromium CDP Stage Renderer
 * Renders real animated Khordegir slides (MP4) and YouTube Thumbnails (PNG/JPG)
 * directly inside Node using installed chrome-headless-shell + ws + FFmpeg.
 */
import { spawn } from "node:child_process";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import WebSocket from "ws";

const CANDIDATE_CHROMIUM_PATHS = [
  "/ms-playwright/chrome-headless-shell-linux64/chrome-headless-shell",
  "/ms-playwright/chromium_headless_shell-1247/chrome-headless-shell-linux64/chrome-headless-shell",
  "/usr/bin/chromium",
  "/usr/bin/chromium-browser",
  "/usr/bin/google-chrome",
];

function isFile(p) {
  try {
    return !!p && fs.existsSync(p) && fs.statSync(p).isFile();
  } catch {
    return false;
  }
}

// Where Playwright keeps its browsers (`npx playwright install chromium` / `python -m playwright install chromium`):
// PLAYWRIGHT_BROWSERS_PATH, else the per-user cache of each OS, and the /ms-playwright of the Playwright Docker images.
export function playwrightBrowserRoots(env = process.env, home = os.homedir()) {
  const roots = [];
  const pb = env.PLAYWRIGHT_BROWSERS_PATH;
  if (pb && pb !== "0") roots.push(pb);
  if (home) {
    roots.push(path.join(env.XDG_CACHE_HOME || path.join(home, ".cache"), "ms-playwright"));
    roots.push(path.join(home, "Library", "Caches", "ms-playwright"));
  }
  if (env.LOCALAPPDATA) roots.push(path.join(env.LOCALAPPDATA, "ms-playwright"));
  roots.push("/ms-playwright");
  return [...new Set(roots)];
}

// The headless shell (or full Chromium) inside one Playwright browsers folder, newest build first.
export function findPlaywrightChromium(root) {
  let names = [];
  try {
    names = fs.readdirSync(root);
  } catch {
    return null;
  }
  const builds = names
    .map((n) => /^(chromium_headless_shell|chromium)-(\d+)$/.exec(n))
    .filter(Boolean)
    .sort((a, b) => (a[1] === b[1] ? Number(b[2]) - Number(a[2]) : a[1] === "chromium_headless_shell" ? -1 : 1));
  for (const m of builds) {
    const dir = path.join(root, m[0]);
    let subs = [];
    try {
      subs = fs.readdirSync(dir);
    } catch {
      continue;
    }
    for (const sub of subs) {
      const base = path.join(dir, sub);
      for (const exe of [
        "chrome-headless-shell",
        "chrome-headless-shell.exe",
        "chrome",
        "chrome.exe",
        path.join("Chromium.app", "Contents", "MacOS", "Chromium"),
      ]) {
        const p = path.join(base, exe);
        if (isFile(p)) return p;
      }
    }
  }
  return null;
}

export function findChromiumBinary(env = process.env) {
  if (isFile(env.CHROMIUM_PATH)) return env.CHROMIUM_PATH;
  const pb = env.PLAYWRIGHT_BROWSERS_PATH;
  if (pb && pb !== "0") {
    const p = findPlaywrightChromium(pb);
    if (p) return p;
  }
  for (const p of CANDIDATE_CHROMIUM_PATHS) if (isFile(p)) return p;
  for (const root of playwrightBrowserRoots(env)) {
    const p = findPlaywrightChromium(root);
    if (p) return p;
  }
  return null;
}

export function resolveSlideAspectFormat(width, height) {
  const w = Number(width) || 1920;
  const h = Number(height) || 1080;
  if (h > w * 1.15) return "9:16";
  if (Math.abs(w - h) < 80) return "1:1";
  return "16:9";
}

function createCdpClient(wsUrl) {
  return new Promise((resolve, reject) => {
    const ws = new WebSocket(wsUrl, { perMessageDeflate: false });
    let nextId = 1;
    const pending = new Map();

    const failAll = (err) => {
      for (const [, p] of pending) {
        p.reject(err);
      }
      pending.clear();
    };

    ws.once("open", () => {
      resolve({
        send(method, params = {}, sessionId = undefined) {
          return new Promise((res, rej) => {
            if (ws.readyState !== WebSocket.OPEN) {
              rej(new Error("CDP WebSocket closed"));
              return;
            }
            const id = nextId++;
            const timer = setTimeout(() => {
              pending.delete(id);
              rej(new Error(`CDP timeout on ${method}`));
            }, 25000);
            pending.set(id, {
              resolve: (val) => { clearTimeout(timer); res(val); },
              reject: (err) => { clearTimeout(timer); rej(err); },
            });
            const payload = { id, method, params };
            if (sessionId) payload.sessionId = sessionId;
            ws.send(JSON.stringify(payload));
          });
        },
        close() {
          try { ws.close(); } catch {}
        },
      });
    });

    ws.on("message", (buf) => {
      let msg;
      try {
        msg = JSON.parse(String(buf));
      } catch {
        return;
      }
      if (msg.id && pending.has(msg.id)) {
        const p = pending.get(msg.id);
        pending.delete(msg.id);
        if (msg.error) p.reject(new Error(msg.error.message || "CDP error"));
        else p.resolve(msg.result);
      }
    });

    ws.on("error", (err) => failAll(err));
    ws.once("error", (err) => reject(err));
    ws.on("close", () => failAll(new Error("CDP connection closed")));
  });
}

const STDERR_TAIL = 16384;  // bytes of a child's stderr kept for error messages

function launchHeadlessBrowser() {
  const bin = findChromiumBinary();
  if (!bin) {
    return Promise.reject(new Error("Headless Chromium binary not found for stage rendering"));
  }
  const userDataDir = fs.mkdtempSync(path.join(os.tmpdir(), "khordegir-cdp-"));
  const proc = spawn(
    bin,
    [
      "--headless",
      "--no-sandbox",
      "--disable-setuid-sandbox",
      "--disable-dev-shm-usage",
      "--disable-gpu",
      "--mute-audio",
      "--hide-scrollbars",
      "--remote-debugging-port=0",
      `--user-data-dir=${userDataDir}`,
      "about:blank",
    ],
    { stdio: ["ignore", "ignore", "pipe"] },
  );

  return new Promise((resolve, reject) => {
    let stderrBuf = "";
    let settled = false;
    const timer = setTimeout(() => {
      if (settled) return;
      settled = true;
      try { proc.kill("SIGKILL"); } catch {}
      reject(new Error("Timed out launching headless Chromium"));
    }, 15000);

    const cleanupProfile = () => {
      try { fs.rmSync(userDataDir, { recursive: true, force: true }); } catch {}
    };

    proc.once("exit", (code) => {
      cleanupProfile();
      if (!settled) {
        settled = true;
        clearTimeout(timer);
        reject(new Error(`Chromium exited early (${code}): ${stderrBuf.slice(-300)}`));
      }
    });

    // Chromium logs to stderr for as long as it runs: keep reading it (a full pipe would block the browser) but keep
    // only a bounded tail, and stop scanning for the DevTools line once it was found
    proc.stderr.on("data", (chunk) => {
      stderrBuf = (stderrBuf + String(chunk)).slice(-STDERR_TAIL);
      if (settled) return;
      const m = stderrBuf.match(/DevTools listening on (ws:\/\/[^\s]+)/);
      if (m && !settled) {
        settled = true;
        clearTimeout(timer);
        resolve({
          wsUrl: m[1],
          async close() {
            try { proc.kill("SIGTERM"); } catch {}
            await new Promise((r) => setTimeout(r, 150));
            try { proc.kill("SIGKILL"); } catch {}
            cleanupProfile();
          },
        });
      }
    });
  });
}

function pipeFramesToFfmpeg({
  frames,
  captureFps,
  targetDurationSec,
  width,
  height,
  outputFile,
  fastStillZoom = false,
}) {
  return new Promise((resolve, reject) => {
    const fpsIn = Math.max(1, Number(captureFps) || 12);
    const dur = Math.max(0.2, Number(targetDurationSec) || 2);
    const totalOutFrames = Math.max(6, Math.round(dur * 30));

    let args;
    if (fastStillZoom && frames.length === 1) {
      args = [
        "-y",
        "-loop", "1",
        "-f", "image2pipe",
        "-vcodec", "png",
        "-i", "pipe:0",
        "-vf", `scale=${width}:${height},zoompan=z='min(zoom+0.0004,1.035)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=${totalOutFrames}:s=${width}x${height}:fps=30,format=yuv420p`,
        "-t", dur.toFixed(3),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        outputFile,
      ];
    } else {
      args = [
        "-y",
        "-f", "image2pipe",
        "-vcodec", "png",
        "-r", String(fpsIn),
        "-i", "pipe:0",
        "-vf", `scale=${width}:${height}:force_original_aspect_ratio=decrease,pad=${width}:${height}:(ow-iw)/2:(oh-ih)/2:color=#0B0E14,fps=30,format=yuv420p`,
        "-t", dur.toFixed(3),
        "-c:v", "libx264",
        "-preset", "veryfast",
        "-crf", "20",
        "-pix_fmt", "yuv420p",
        outputFile,
      ];
    }

    const ff = spawn("ffmpeg", ["-hide_banner", "-nostats", ...args], { stdio: ["pipe", "ignore", "pipe"] });
    let errText = "";
    let closed = false;
    // stderr is read as it comes (bounded tail, for the error message); an encoder that exits early makes stdin
    // writes fail with EPIPE, which must not become an uncaught 'error' event, and must not leave the writer below
    // waiting for a 'drain' that never comes
    ff.stderr.on("data", (d) => { errText = (errText + String(d)).slice(-STDERR_TAIL); });
    ff.stdin.on("error", () => {});
    const gone = new Promise((r) => ff.once("close", r));
    ff.on("error", (err) => { closed = true; reject(err); });
    ff.on("close", (code) => {
      closed = true;
      if (code === 0) resolve(outputFile);
      else reject(new Error(`ffmpeg stage encode failed (${code}): ${errText.slice(-300)}`));
    });

    (async () => {
      try {
        if (fastStillZoom && frames.length === 1) {
          ff.stdin.write(frames[0]);
        } else {
          const totalInFrames = Math.max(1, Math.ceil(dur * fpsIn));
          const lastFrame = frames[frames.length - 1];
          for (let i = 0; i < totalInFrames && !closed; i += 1) {
            const buf = i < frames.length ? frames[i] : lastFrame;
            if (!ff.stdin.write(buf)) {
              await Promise.race([new Promise((r) => ff.stdin.once("drain", r)), gone]);
            }
          }
        }
        if (!closed) ff.stdin.end();
      } catch {
        // close handler handles failure
      }
    })();
  });
}

export async function createStageRenderSession({ baseUrl }) {
  const browser = await launchHeadlessBrowser();
  const cdp = await createCdpClient(browser.wsUrl);
  const { targetId } = await cdp.send("Target.createTarget", { url: "about:blank" });
  const { sessionId } = await cdp.send("Target.attachToTarget", { targetId, flatten: true });
  await cdp.send("Page.enable", {}, sessionId);
  await cdp.send("Runtime.enable", {}, sessionId);

  let currentMetrics = "";
  let pageLoadedUrl = "";

  async function ensureStagePage(width, height, format, theme) {
    const metricsKey = `${width}x${height}`;
    if (currentMetrics !== metricsKey) {
      await cdp.send("Emulation.setDeviceMetricsOverride", {
        width,
        height,
        deviceScaleFactor: 1,
        mobile: false,
      }, sessionId);
      currentMetrics = metricsKey;
    }

    const targetUrl = `${baseUrl.replace(/\/$/, "")}/stage/stage.html?theme=${encodeURIComponent(theme || "khordegir-dark")}&format=${encodeURIComponent(format || "16:9")}`;
    if (!pageLoadedUrl) {
      await cdp.send("Page.navigate", { url: targetUrl }, sessionId);
      pageLoadedUrl = targetUrl;
      for (let i = 0; i < 60; i += 1) {
        const res = await cdp.send("Runtime.evaluate", {
          expression: "Boolean(window.Stage && window.Stage.load && document.title === 'ready')",
          returnByValue: true,
        }, sessionId);
        if (res?.result?.value) break;
        await new Promise((r) => setTimeout(r, 80));
      }
      await cdp.send("Runtime.evaluate", {
        expression: "document.fonts && document.fonts.ready ? document.fonts.ready.then(() => true) : true",
        awaitPromise: true,
        returnByValue: true,
      }, sessionId);
    }
  }

  async function loadSlideInPage(slide, { theme, format, width, height, livingStage, projectSlug }) {
    const cleanSlide = JSON.parse(JSON.stringify(slide || {}));
    const fixImageUrl = (val) => {
      if (!projectSlug || typeof val !== "string") return val;
      const trimmed = val.trim();
      if (!trimmed || /^(https?:|file:|data:|blob:|\/)/.test(trimmed)) return trimmed;
      if (/^assets\//.test(trimmed)) return "/" + trimmed;
      const cleanName = trimmed.replace(/^img\//, "");
      return `/projects/${encodeURIComponent(projectSlug)}/img/${encodeURIComponent(cleanName)}`;
    };
    if (projectSlug) {
      for (const ik of [
        "image", "src", "bg_image", "before_image", "after_image", "avatar",
        "cutaway_image", "evidence_photo", "secondary_photo",
        "a_image", "b_image",
        "photo1", "photo2", "photo3", "photo4", "photo5", "photo6",
      ]) {
        if (cleanSlide[ik]) cleanSlide[ik] = fixImageUrl(cleanSlide[ik]);
      }
      if (Array.isArray(cleanSlide.broll_images)) {
        cleanSlide.broll_images = cleanSlide.broll_images.map((item) => (
          typeof item === "string" ? fixImageUrl(item) : (item && item.src ? { ...item, src: fixImageUrl(item.src) } : item)
        ));
      }
      if (Array.isArray(cleanSlide.events)) {
        cleanSlide.events = cleanSlide.events.map((ev) => (
          ev && typeof ev === "object"
            ? {
                ...ev,
                ...(ev.image ? { image: fixImageUrl(ev.image) } : {}),
                ...(ev.photo ? { photo: fixImageUrl(ev.photo) } : {}),
              }
            : ev
        ));
      }
      if (Array.isArray(cleanSlide.cards)) {
        cleanSlide.cards = cleanSlide.cards.map((c) => (
          c && typeof c === "object" && c.image ? { ...c, image: fixImageUrl(c.image) } : c
        ));
      }
    }
    const fmt = format || resolveSlideAspectFormat(width, height);
    await ensureStagePage(width, height, fmt, theme);

    const payloadJson = JSON.stringify({
      slide: cleanSlide,
      theme: theme || "khordegir-dark",
      format: fmt,
      livingStage: livingStage || null,
    });

    const evalRes = await cdp.send("Runtime.evaluate", {
      expression: `(async () => {
        const cfg = ${payloadJson};
        if (window.Stage.useTheme) Stage.useTheme(cfg.theme);
        if (window.Stage.setFormat) Stage.setFormat(cfg.format);
        const s = Object.assign({}, cfg.slide);
        if (cfg.livingStage && !s.living_stage) s.living_stage = cfg.livingStage;
        await Stage.load(s, { camGuide: false, format: cfg.format, theme: cfg.theme });
        const dur = (Stage.tl && typeof Stage.tl.duration === 'function') ? Stage.tl.duration() : 6;
        return { dur: Number(dur) || 6 };
      })()`,
      awaitPromise: true,
      returnByValue: true,
    }, sessionId);

    return evalRes?.result?.value || { dur: 6 };
  }

  async function seekAndCapture(timeSec, imgFmt = "png") {
    await cdp.send("Runtime.evaluate", {
      expression: `(() => {
        if (window.Stage && Stage.seek) Stage.seek(${Number(timeSec || 0).toFixed(3)});
        return new Promise((r) => requestAnimationFrame(() => r(true)));
      })()`,
      awaitPromise: true,
      returnByValue: true,
    }, sessionId);

    const shot = await cdp.send("Page.captureScreenshot", {
      format: imgFmt === "jpeg" ? "jpeg" : "png",
      ...(imgFmt === "jpeg" ? { quality: 92 } : {}),
    }, sessionId);
    return Buffer.from(shot.data, "base64");
  }

  return {
    async renderSlideThumbnail({ slide, theme, format = "16:9", livingStage, projectSlug, width = 1280, height = 720, timeSec = null, outputPath, formatExt = "png" }) {
      const { dur } = await loadSlideInPage(slide, { theme, format, width, height, livingStage, projectSlug });
      const t = timeSec != null ? Number(timeSec) : Math.min(dur * 0.78, 3.8);
      const buf = await seekAndCapture(t, formatExt === "jpg" || formatExt === "jpeg" ? "jpeg" : "png");
      if (outputPath) {
        fs.mkdirSync(path.dirname(outputPath), { recursive: true });
        fs.writeFileSync(outputPath, buf);
      }
      return buf;
    },

    async renderSlideVideo({ slide, theme, format, livingStage, projectSlug, width = 1920, height = 1080, durationSec = 4, outputPath, fastMode = false, captureFps = 12 }) {
      const { dur: stageDur } = await loadSlideInPage(slide, { theme, format, width, height, livingStage, projectSlug });
      const targetDur = Math.max(0.2, Number(durationSec) || 2);

      if (fastMode) {
        const t = Math.min(stageDur * 0.8, 3.8);
        const heroBuf = await seekAndCapture(t, "png");
        await pipeFramesToFfmpeg({
          frames: [heroBuf],
          captureFps: 1,
          targetDurationSec: targetDur,
          width,
          height,
          outputFile: outputPath,
          fastStillZoom: true,
        });
        return outputPath;
      }

      const fps = Math.max(6, Math.min(20, Number(captureFps) || 12));
      const activeMotionEnd = Math.min(targetDur, Math.max(2.2, Math.min(stageDur + 0.4, 8.0)));
      const numActiveFrames = Math.max(1, Math.ceil(activeMotionEnd * fps));
      const frames = [];
      for (let f = 0; f < numActiveFrames; f += 1) {
        const t = +(f / fps).toFixed(3);
        const buf = await seekAndCapture(t, "png");
        frames.push(buf);
      }
      await pipeFramesToFfmpeg({
        frames,
        captureFps: fps,
        targetDurationSec: targetDur,
        width,
        height,
        outputFile: outputPath,
        fastStillZoom: false,
      });
      return outputPath;
    },

    async close() {
      try { cdp.close(); } catch {}
      await browser.close();
    },
  };
}
