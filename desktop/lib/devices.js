"use strict";
/* Map the device the Studio page picked (a browser label) to what ffmpeg opens:
   microphone -> a PulseAudio / PipeWire source name, webcam -> /dev/videoN. */
const fs = require("fs");
const path = require("path");
const { execFile } = require("child_process");

const run = (cmd, args) => new Promise((resolve) => {
  execFile(cmd, args, { timeout: 4000, maxBuffer: 4 << 20, env: Object.assign({}, process.env, { LC_ALL: "C", LANG: "C" }) }, (err, stdout) => resolve(err ? "" : String(stdout)));
});

const norm = (s) => String(s || "").toLowerCase().replace(/\([0-9a-f]{4}:[0-9a-f]{4}\)/g, "")
  .replace(/^(default|communications)\s*-\s*/, "").replace(/[^a-z0-9\u0600-\u06ff]+/g, " ").trim();

/** Parse `pactl list sources` (plain text; works on PulseAudio and pipewire-pulse of any age). */
function parsePactlSources(text) {
  const out = [];
  let cur = null;
  for (const raw of String(text).split("\n")) {
    const line = raw.trim();
    if (/^Source #\d+/.test(line)) { cur = { name: "", description: "" }; out.push(cur); continue; }
    if (!cur) continue;
    let m = line.match(/^Name:\s*(.+)$/); if (m) { cur.name = m[1].trim(); continue; }
    m = line.match(/^Description:\s*(.+)$/); if (m) { cur.description = m[1].trim(); continue; }
    m = line.match(/^device\.class\s*=\s*"(.+)"$/); if (m) cur.deviceClass = m[1];
  }
  return out.filter((s) => s.name && !/\.monitor$/.test(s.name) && s.deviceClass !== "monitor");
}

function matchSource(sources, label) {
  const want = norm(label);
  if (!want) return null;
  return sources.find((s) => norm(s.description) === want)
    || sources.find((s) => norm(s.description).includes(want) || want.includes(norm(s.description)))
    || sources.find((s) => norm(s.name).includes(want.replace(/ /g, "_"))) || null;
}

async function listMics() {
  const sources = parsePactlSources(await run("pactl", ["list", "sources"]));
  const def = (await run("pactl", ["get-default-source"])).trim();
  return { sources, default: def };
}

async function resolveMic(label) {
  const { sources, default: def } = await listMics();
  const hit = matchSource(sources, label);
  return { source: hit ? hit.name : (def || "default"), description: hit ? hit.description : (sources.find((s) => s.name === def) || {}).description || "system default", matched: !!hit };
}

/** /sys/class/video4linux/videoN/name -> capture nodes, lowest index first per camera. */
function listCams(sysRoot = "/sys/class/video4linux") {
  let names = [];
  try { names = fs.readdirSync(sysRoot).filter((n) => /^video\d+$/.test(n)); } catch (_) { return []; }
  const cams = names.map((n) => {
    let label = "", index = 0;
    try { label = fs.readFileSync(path.join(sysRoot, n, "name"), "utf8").trim(); } catch (_) {}
    try { index = Number(fs.readFileSync(path.join(sysRoot, n, "index"), "utf8").trim()) || 0; } catch (_) {}
    return { device: "/dev/" + n, label, index, num: Number(n.slice(5)) };
  }).filter((c) => c.index === 0).sort((a, b) => a.num - b.num);
  return cams;
}

function resolveCam(label, cams = listCams()) {
  if (!cams.length) return null;
  const want = norm(label);
  const hit = want && (cams.find((c) => norm(c.label) === want) || cams.find((c) => want.includes(norm(c.label)) || norm(c.label).includes(want)));
  return (hit || cams[0]).device;
}

module.exports = { parsePactlSources, matchSource, listMics, resolveMic, listCams, resolveCam, norm };
