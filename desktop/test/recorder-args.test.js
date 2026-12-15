"use strict";
const test = require("node:test");
const assert = require("node:assert");
const { buildRecordArgs, buildFinalizeArgs, concatList, camRect, videoEncoderArgs, micInputArgs } = require("../lib/ffargs");
const { parsePactlSources, matchSource, resolveCam, norm } = require("../lib/devices");

const after = (a, flag) => a[a.indexOf(flag) + 1];

test("stage + mic with NVENC: BGRA straight into the GPU encoder, no CPU filters", () => {
  const a = buildRecordArgs({ out: "/tmp/p.mkv", encoder: "h264_nvenc", fps: 30, mbps: 12, frame: { w: 1920, h: 1080 }, mic: "alsa_input.usb-mic" });
  assert.equal(after(a, "-pix_fmt"), "bgra");
  assert.equal(after(a, "-s"), "1920x1080");
  assert.ok(!a.includes("-filter_complex"), "no filter graph when the frame is already 1920x1080");
  assert.ok(!a.includes("-vf"));
  assert.equal(after(a, "-c:v"), "h264_nvenc");
  assert.equal(after(a, "-map"), "0:v");
  assert.ok(a.includes("1:a"));
  assert.ok(a.includes("alsa_input.usb-mic"));
  assert.equal(after(a, "-fps_mode"), "cfr");
  assert.equal(a.filter((x) => x === "-use_wallclock_as_timestamps").length, 1);
  assert.equal(a[a.length - 1], "/tmp/p.mkv");
  assert.equal(a[a.length - 2], "matroska");
});

test("mic is never processed: no highpass / denoise / compressor filters on the voice", () => {
  const a = buildRecordArgs({ out: "o.mkv", encoder: "libx264", frame: null, mic: "default" });
  const af = after(a, "-af");
  assert.match(af, /^aresample=async=1000:first_pts=0$/);
  assert.equal(a[a.lastIndexOf("-c:a") + 1], "flac", "voice stored lossless");
  assert.ok(!a.includes("-b:a"), "no lossy bitrate");
  assert.equal(after(a, "-ar"), "48000");
  assert.equal(after(a, "-ac"), "1");
  assert.ok(!a.includes("-c:v"), "voice-only has no video encoder");
});

test("HiDPI frame gets scaled, webcam is overlaid in the chosen corner", () => {
  const a = buildRecordArgs({ out: "o.mkv", encoder: "h264_nvenc", frame: { w: 3840, h: 2160 }, mic: "m", cam: { device: "/dev/video0", pos: "tl", size: 25 } });
  const fc = after(a, "-filter_complex");
  assert.match(fc, /\[0:v\]scale=1920:1080,setsar=1\[st\]/);
  assert.match(fc, /\[1:v\]scale=480:270/);
  assert.match(fc, /overlay=36:36/);
  assert.ok(a.includes("2:a"));
  assert.equal(after(a, "-input_format"), "mjpeg");
});

test("VAAPI fallback uploads to the GPU", () => {
  const a = buildRecordArgs({ out: "o.mkv", encoder: "h264_vaapi", frame: { w: 1920, h: 1080 }, mic: "m" });
  assert.match(after(a, "-filter_complex"), /format=nv12,hwupload\[vh\]/);
  assert.equal(after(a, "-vaapi_device"), "/dev/dri/renderD128");
});

test("unknown encoder falls back to libx264", () => {
  assert.equal(after(buildRecordArgs({ out: "o", encoder: "nope", frame: { w: 1920, h: 1080 } }), "-c:v"), "libx264");
  assert.equal(after(videoEncoderArgs("h264_nvenc", 999), "-b:v"), "80M");
});

test("finalize: one part is a remux, several are concatenated, both faststart MP4", () => {
  const one = buildFinalizeArgs(["/a/part-001.mkv"], "/a/list.txt", "/r/t.mp4");
  assert.equal(after(one, "-i"), "/a/part-001.mkv");
  assert.ok(one.includes("+faststart"));
  const many = buildFinalizeArgs(["a", "b"], "/a/list.txt", "/r/t.mp4");
  assert.equal(after(many, "-f"), "concat");
  assert.equal(after(many, "-i"), "/a/list.txt");
  assert.equal(concatList(["/x/it's.mkv"]), "file '/x/it'\\''s.mkv'\n");
});

test("cam rectangle stays inside the frame", () => {
  const r = camRect("br", 22);
  assert.ok(r.x + r.w <= 1920 && r.y + r.h <= 1080 && r.w % 2 === 0 && r.h % 2 === 0);
});

const PACTL = `Source #55
	State: SUSPENDED
	Name: alsa_output.pci-0000_00_1f.3.analog-stereo.monitor
	Description: Monitor of Built-in Audio Analog Stereo
	Properties:
		device.class = "monitor"
Source #56
	State: RUNNING
	Name: alsa_input.usb-Blue_Microphones_Yeti_Stereo_Microphone-00.analog-stereo
	Description: Yeti Stereo Microphone Analog Stereo
	Properties:
		device.class = "sound"
Source #57
	Name: alsa_input.pci-0000_00_1f.3.analog-stereo
	Description: Built-in Audio Analog Stereo
`;

test("pactl sources: monitors dropped, browser label matched to the source", () => {
  const s = parsePactlSources(PACTL);
  assert.deepEqual(s.map((x) => x.name), ["alsa_input.usb-Blue_Microphones_Yeti_Stereo_Microphone-00.analog-stereo", "alsa_input.pci-0000_00_1f.3.analog-stereo"]);
  assert.equal(matchSource(s, "Yeti Stereo Microphone Analog Stereo").name, s[0].name);
  assert.equal(matchSource(s, "Default - Built-in Audio Analog Stereo").name, s[1].name);
  assert.equal(matchSource(s, ""), null);
  assert.equal(norm("HD Webcam (0c45:6366)"), "hd webcam");
});

test("webcam label -> /dev/videoN (first capture node; default when no match)", () => {
  const cams = [{ device: "/dev/video0", label: "Integrated Camera: Integrated C", num: 0 }, { device: "/dev/video2", label: "HD Pro Webcam C920", num: 2 }];
  assert.equal(resolveCam("HD Pro Webcam C920 (046d:082d)", cams), "/dev/video2");
  assert.equal(resolveCam("something else", cams), "/dev/video0");
  assert.equal(resolveCam("x", []), null);
});

test("raw takes stay clean: the logo watermark is burned in at Finish → MP4, never by the recorder", () => {
  const a = buildRecordArgs({ out: "o.mkv", encoder: "h264_nvenc", frame: { w: 3840, h: 2160 }, mic: "m", cam: { device: "/dev/video0", pos: "br", size: 22 } });
  assert.ok(!a.join(" ").includes("colorchannelmixer"));
  assert.ok(!a.some((x) => /\.png$/i.test(x)));
});

test("mic capture: 48 kHz 24-bit, 20 ms fragments, mono mix by default", () => {
  const a = buildRecordArgs({ out: "o.mkv", encoder: "libx264", frame: null, mic: "alsa_input.usb-BOYA" });
  const i = a.indexOf("pulse");
  assert.equal(a[i - 3], "-c:a"); assert.equal(a[i - 2], "pcm_s24le", "24-bit samples forced on the Pulse input");
  assert.equal(after(a, "-sample_rate"), "48000");
  assert.equal(after(a, "-channels"), "1");
  assert.equal(after(a, "-fragment_size"), String(960 * 3), "20 ms of 24-bit mono");
  assert.equal(after(a, "-bits_per_raw_sample"), "24");
  assert.equal(after(a, "-thread_queue_size"), "4096");
});

test("mic on one side of a stereo interface: read that side only (no -6 dB downmix)", () => {
  const l = buildRecordArgs({ out: "o.mkv", encoder: "libx264", frame: null, mic: "m", micChannel: "left" });
  assert.equal(after(l, "-channels"), "2");
  assert.equal(after(l, "-fragment_size"), String(960 * 3 * 2));
  assert.match(after(l, "-af"), /^pan=mono\|c0=c0,aresample=async=1000:first_pts=0$/);
  const r = buildRecordArgs({ out: "o.mkv", encoder: "h264_nvenc", frame: { w: 1920, h: 1080 }, mic: "m", micChannel: "right" });
  assert.match(after(r, "-af"), /^pan=mono\|c0=c1,/);
  assert.equal(after(r, "-ac"), "1");
  assert.equal(after(buildRecordArgs({ out: "o", frame: null, micChannel: "bogus" }), "-channels"), "1", "unknown → mono mix");
});

test("16-bit fallback capture keeps FLAC and the right fragment size", () => {
  const m = micInputArgs({ mic: "m", micFormat: "s16" });
  assert.equal(m.input[m.input.indexOf("pulse") - 2], "pcm_s16le");
  assert.equal(m.input[m.input.indexOf("-fragment_size") + 1], String(960 * 2));
  const a = buildRecordArgs({ out: "o", frame: null, mic: "m", micFormat: "s16" });
  assert.equal(after(a, "-sample_fmt"), "s16");
});

test("finalize copies FLAC into MP4 (experimental flag for ffmpeg < 6)", () => {
  const one = buildFinalizeArgs(["/a/part-001.mkv"], "/a/list.txt", "/r/t.mp4");
  assert.equal(after(one, "-strict"), "experimental");
  assert.equal(after(one, "-c"), "copy");
});

// The real ffmpeg pipeline with the Pulse input swapped for a raw 24-bit stereo stream (same demuxer options):
// mic on the left only → FLAC 24-bit mono segment → MP4 remux; the voice starts at 0 and keeps its level and length.
const { execFileSync } = require("child_process");
const fs = require("fs"), os = require("os"), path = require("path");
let haveFf = true;
try { execFileSync("ffmpeg", ["-hide_banner", "-version"], { stdio: "ignore" }); } catch (_) { haveFf = false; }
test("ffmpeg: left-side mic → lossless 24-bit FLAC segment → MP4, no offset, no level loss", { skip: !haveFf && "ffmpeg not installed" }, () => {
  const d = fs.mkdtempSync(path.join(os.tmpdir(), "kd-rec-"));
  const raw = path.join(d, "mic.s24"), seg = path.join(d, "part-001.mkv"), out = path.join(d, "t.mp4");
  execFileSync("ffmpeg", ["-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=440:r=48000:d=3,volume=4", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=3",
    "-filter_complex", "[0][1]amerge=inputs=2", "-c:a", "pcm_s24le", "-f", "s24le", raw]);
  const a = buildRecordArgs({ out: seg, encoder: "libx264", frame: null, mic: raw, micChannel: "left" })
    .map((x) => (x === "pulse" ? "s24le" : x === "-sample_rate" ? "-ar" : x === "-channels" ? "-ac" : x));
  a.splice(a.indexOf("-fragment_size"), 2);
  execFileSync("ffmpeg", a.filter((x) => x !== "-stats"), { stdio: "ignore" });
  execFileSync("ffmpeg", buildFinalizeArgs([seg], path.join(d, "l.txt"), out));
  const pr = JSON.parse(execFileSync("ffprobe", ["-v", "error", "-show_entries", "stream=codec_name,channels,sample_rate,bits_per_raw_sample,start_time:format=duration", "-of", "json", out]));
  const st = pr.streams[0];
  assert.equal(st.codec_name, "flac"); assert.equal(st.channels, 1); assert.equal(st.sample_rate, "48000"); assert.equal(st.bits_per_raw_sample, "24");
  assert.ok(Math.abs(Number(st.start_time)) < 0.001, `audio starts at ${st.start_time}`);
  assert.ok(Math.abs(Number(pr.format.duration) - 3) < 0.03, `duration ${pr.format.duration}`);
  const err = require("child_process").spawnSync("ffmpeg", ["-hide_banner", "-i", out, "-af", "astats=measure_perchannel=none:measure_overall=RMS_level", "-f", "null", "-"], { encoding: "utf8" }).stderr;
  const rms = Number((err.match(/RMS level dB:\s*(-?[\d.]+)/) || [])[1]);
  assert.ok(Math.abs(rms - (20 * Math.log10(0.5 / Math.SQRT2))) < 0.2, `left side kept at full level (RMS ${rms} dBFS)`);
  fs.rmSync(d, { recursive: true, force: true });
});
